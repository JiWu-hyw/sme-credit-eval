# -*- coding: utf-8 -*-
"""v3.0 窗口技术特征整合：IPC 5 列 + 发明人数 + 窗口专利 5 列 + 人员稳定性/流失率。

数据源（三份，12-13 ~ 12-17 用户产出，与库内 3000 家名称 100% 直匹）：
  _data_collect/out/3000家_IPC特征_窗口版_含发明占比授权率.csv
      3000 行 × 13 特征列（IPC 小类数/小类熵/部数/大组数/查询专利数 +
      窗口内发明占比/授权率/发明数/授权数/企查查专利数）——时点口径 = cohort（认定时点）
  _data_collect/out/3000家_技术特征.csv
      2878 行（n_inventor / n_grant_window / tech_conversion /
      core_staff_stability / 人员流失率_近3年均值）
  _data_collect/out/3000家_窗口内专利特征.csv
      3000 行（窗口内专利数/发明数/发明占比/授权数/授权率，与含占比文件同口径）

落库目标
--------
1. ods 层新表 `ods_window_tech_feature_3000`：三源并排一行一企业（13+7 列），
   保留 as_of_year（cohort 口径）与来源列，供追溯。
2. `ads_model_dataset` 加 8 列（窗口口径特征）：n_ipc_subclass_w / tech_breadth_entropy_w /
   n_ipc_section_w / n_ipc_maingroup_w / n_inventor_w / core_staff_stability_w /
   staff_churn_3y_avg / patent_window_count。全期口径的原 8 特征列（17% 覆盖）不动。
3. `ads_feature_asof` 长表**不增行**（2026-12-17 修订）：窗口特征只落 ods 贴源表 +
   宽表 8 列。初版曾以 as_of_policy='cohort' 写入 7 个窗口特征，会把 cohort 锚点
   从 1675 家扩到 3000 家、破坏 v3.0 定稿的 as-of 契约；本脚本对该历史误写做幂等清理。

口径要点
--------
* 时点 = cohort（认定年）。新表 as_of_year 与库内 cohort 视图 1675/1675 吻合（已验证）。
* 窗口值与库内 due_minus_1 口径数值不同属设计差异（窗口锚认定年，天然更小），不回写原列。
* CSV NAN 占位 → NULL；数值列转 REAL/INTEGER。
* 幂等：列/表已存在则跳过；asof 长表窗口行只做 DELETE 清理，不再 INSERT。

用法
----
  python -m src.data.apply_v3_0_window_tech --check
  python -m src.data.apply_v3_0_window_tech
"""
import argparse
import csv
import io
import os
import sqlite3
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(BACKEND)
DB_PATH = os.path.join(BACKEND, "data", "db", "zjtech_credit.db")
OUT = os.path.join(ROOT, "_data_collect", "out")

CSV_IPC = os.path.join(OUT, "3000家_IPC特征_窗口版_含发明占比授权率.csv")
CSV_TECH = os.path.join(OUT, "3000家_技术特征.csv")
CSV_PAT = os.path.join(OUT, "3000家_窗口内专利特征.csv")

SOURCE_ID = "v3_window_tech"

NULL_TOKENS = {"", "nan", "nan%", "none", "null", "-", "n/a", "na"}

# ads_model_dataset 新增 8 列（列名 → (类型, 源字段, 源文件)）
WIDE_COLS = {
    "n_ipc_subclass_w":       ("INTEGER", "IPC小类数",   "ipc"),
    "tech_breadth_entropy_w": ("REAL",    "IPC小类熵",   "ipc"),
    "n_ipc_section_w":        ("INTEGER", "IPC部数",     "ipc"),
    "n_ipc_maingroup_w":      ("INTEGER", "IPC大组数",   "ipc"),
    "n_inventor_w":           ("INTEGER", "n_inventor",  "tech"),
    "core_staff_stability_w": ("REAL",    "core_staff_stability", "tech"),
    "staff_churn_3y_avg":     ("REAL",    "人员流失率_近3年均值", "tech"),
    "patent_window_count":    ("INTEGER", "窗口内专利数", "pat"),
}

# ads_feature_asof 长表窗口特征（feature_name → (类型, 源字段)）
ASOF_FEATS = {
    "n_ipc_subclass_w":       ("ipc", "IPC小类数"),
    "tech_breadth_entropy_w": ("ipc", "IPC小类熵"),
    "n_ipc_section_w":        ("ipc", "IPC部数"),
    "n_ipc_maingroup_w":      ("ipc", "IPC大组数"),
    "n_inventor_w":           ("tech", "n_inventor"),
    "core_staff_stability_w": ("tech", "core_staff_stability"),
    "patent_window_count":    ("pat", "窗口内专利数"),
}


def norm(s):
    return "".join(str(s or "").split()).replace("（", "(").replace("）", ")")


def _open(check):
    if check:
        return sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True)
    return sqlite3.connect(DB_PATH)


def clean(v, typ):
    if v is None:
        return None
    s = str(v).strip()
    if s.lower() in NULL_TOKENS:
        return None
    try:
        return float(s) if typ == "REAL" else int(float(s))
    except ValueError:
        return None


def load_csv(path):
    raw = open(path, "rb").read()
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def check(con):
    c = con.cursor()
    rows_ipc = load_csv(CSV_IPC)
    rows_tech = load_csv(CSV_TECH)
    rows_pat = load_csv(CSV_PAT)
    print("=== v3.0 窗口技术特征体检（只读） ===")
    print("  IPC 源: %d 行 | 技术源: %d 行 | 专利窗口源: %d 行" %
          (len(rows_ipc), len(rows_tech), len(rows_pat)))

    n2id = {norm(n): e for e, n in c.execute(
        "SELECT enterprise_id,name_display FROM dim_enterprise") if n}
    for tag, rows in (("ipc", rows_ipc), ("tech", rows_tech), ("pat", rows_pat)):
        m = sum(1 for r in rows if norm(r.get("企业名称")) in n2id)
        print("  [%s] 名称匹配 %d/%d" % (tag, m, len(rows)))

    cols = {r[1] for r in c.execute("PRAGMA table_info('ads_model_dataset')")}
    missing = [k for k in WIDE_COLS if k not in cols]
    print("  宽表待加列 %d: %s" % (len(missing), missing))
    has_ods = c.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='ods_window_tech_feature_3000'").fetchone()[0]
    print("  ods_window_tech_feature_3000 存在: %s" % bool(has_ods))
    if has_ods:
        n = c.execute("SELECT COUNT(*) FROM ods_window_tech_feature_3000").fetchone()[0]
        print("  ods 表行数: %d" % n)
        for k in WIDE_COLS:
            n = c.execute('SELECT COUNT("%s") FROM ods_window_tech_feature_3000' % k).fetchone()[0]
            print("    ods %s: %d" % (k, n))
    # 长表窗口行
    n_asof = c.execute(
        "SELECT COUNT(*) FROM ads_feature_asof WHERE feature_name LIKE '%\\_w' ESCAPE '\\'"
        " OR feature_name='staff_churn_3y_avg' OR feature_name='patent_window_count'").fetchone()[0]
    print("  asof 长表窗口特征行: %d（v3.1 起应为 0）" % n_asof)
    return {"missing": missing, "ipc": len(rows_ipc), "tech": len(rows_tech), "pat": len(rows_pat)}


def build(con):
    c = con.cursor()
    now0 = datetime.now().isoformat(timespec="seconds")

    c.execute("""INSERT OR IGNORE INTO meta_data_source
        (source_id,source_name,source_type,url,license,fetch_mode,cost_cny,
         quota_note,owner,coverage,first_fetch,last_fetch,is_active)
        VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'),1)""",
        (SOURCE_ID, "v3.0窗口技术特征整合（IPC/发明人/人员稳定性）", "internal", "", "",
         "manual", 0, "cohort 窗口口径三源 CSV", "项目组", "3000家"))

    rows_ipc = {r["企业名称"]: r for r in load_csv(CSV_IPC)}
    rows_tech = {r["企业名称"]: r for r in load_csv(CSV_TECH)}
    rows_pat = {r["企业名称"]: r for r in load_csv(CSV_PAT)}
    n2id = {norm(n): e for e, n in c.execute(
        "SELECT enterprise_id,name_display FROM dim_enterprise") if n}

    # ---- 1) ods 层 ----
    c.execute("""CREATE TABLE IF NOT EXISTS ods_window_tech_feature_3000 (
        enterprise_id TEXT NOT NULL,
        name_display  TEXT,
        as_of_year    INTEGER,
        n_ipc_subclass_w INTEGER,
        tech_breadth_entropy_w REAL,
        n_ipc_section_w INTEGER,
        n_ipc_maingroup_w INTEGER,
        ipc_query_patent_count INTEGER,
        n_inventor_w INTEGER,
        n_grant_window INTEGER,
        tech_conversion_w REAL,
        core_staff_stability_w REAL,
        staff_churn_3y_avg REAL,
        churn_years INTEGER,
        patent_window_count INTEGER,
        patent_window_invention INTEGER,
        patent_window_invention_ratio REAL,
        patent_window_grant INTEGER,
        patent_window_grant_rate REAL,
        qcc_patent_count INTEGER,
        src_ipc TEXT, src_tech TEXT, src_pat TEXT
    )""")
    ods_rows = []
    for name, r in rows_ipc.items():
        eid = n2id.get(norm(name))
        if not eid:
            continue
        t = rows_tech.get(name, {})
        p = rows_pat.get(name, {})
        def g(src, key):
            return src.get(key)
        ods_rows.append((
            eid, name,
            clean(g(r, "as_of_year"), "INTEGER"),
            clean(g(r, "IPC小类数"), "INTEGER"),
            clean(g(r, "IPC小类熵"), "REAL"),
            clean(g(r, "IPC部数"), "INTEGER"),
            clean(g(r, "IPC大组数"), "INTEGER"),
            clean(g(r, "IPC查询专利数"), "INTEGER"),
            clean(g(t, "n_inventor"), "INTEGER"),
            clean(g(t, "n_grant_window"), "INTEGER"),
            clean(g(t, "tech_conversion"), "REAL"),
            clean(g(t, "core_staff_stability"), "REAL"),
            clean(g(t, "人员流失率_近3年均值"), "REAL"),
            clean(g(t, "流失率计算年数"), "INTEGER"),
            clean(g(p, "窗口内专利数"), "INTEGER"),
            clean(g(p, "窗口内发明数"), "INTEGER"),
            clean(g(p, "窗口内发明占比"), "REAL"),
            clean(g(p, "窗口内授权数"), "INTEGER"),
            clean(g(p, "窗口内授权率"), "REAL"),
            clean(g(r, "窗口内专利数_企查查"), "INTEGER"),
            "ipc" if name in rows_ipc else "",
            "tech" if name in rows_tech else "",
            "pat" if name in rows_pat else "",
        ))
    c.execute("DELETE FROM ods_window_tech_feature_3000")
    c.executemany(
        "INSERT INTO ods_window_tech_feature_3000 VALUES (" +
        ",".join("?" * 23) + ")", ods_rows)
    print("ods_window_tech_feature_3000: %d 行" % len(ods_rows))

    # ---- 2) ads_model_dataset 加 8 列 ----
    cols = {r[1] for r in c.execute("PRAGMA table_info('ads_model_dataset')")}
    added = []
    for name, (typ, _, _) in WIDE_COLS.items():
        if name not in cols:
            c.execute('ALTER TABLE ads_model_dataset ADD COLUMN "%s" %s' % (name, typ))
            added.append(name)
    print("宽表加列: %s" % added)

    # 数据回填：以 ods 表为源
    set_clause = ",".join('"%s"=(SELECT o."%s" FROM ods_window_tech_feature_3000 o'
                          ' WHERE o.enterprise_id=ads_model_dataset.enterprise_id)' % (k, k)
                          for k in WIDE_COLS)
    c.execute("UPDATE ads_model_dataset SET %s" % set_clause)

    # ---- 3) ads_feature_asof 长表窗口行：清理，不再写入 ----
    # 2026-12-17 修订：初版曾把这 7 个窗口特征以 as_of_policy='cohort' 写进 asof 长表
    # （7×3000=21000 行），使 cohort 锚点从 1675 家扩到 3000 家，破坏 v3.0 定稿的
    # 「3350 锚点 / 29 特征 / 独立重算 233-284」as-of 契约（4 个守卫拦截）。
    # 窗口特征只保留在 ods 贴源表 + 宽表 8 列；asof 长表严格不增行，
    # 本 DELETE 仅作幂等清理（若历史误写入过窗口行则删除）。
    c.execute("DELETE FROM ads_feature_asof WHERE feature_name IN (%s)" %
              ",".join("?" * len(ASOF_FEATS)), tuple(ASOF_FEATS))
    print("ads_feature_asof 窗口行: 0（v3.1 起不写入，仅幂等清理历史误写）")

    c.execute(
        "DELETE FROM meta_ingest_log WHERE source_id=? AND stage='build'", (SOURCE_ID,))
    c.execute(
        """INSERT INTO meta_ingest_log
           (source_id,stage,target_table,file_path,file_sha256,rows_in,rows_ok,
            rows_bad,started_at,finished_at,status,message)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (SOURCE_ID, "build", "ods_window_tech_feature_3000 + ads_model_dataset",
         CSV_IPC, "", len(rows_ipc), len(ods_rows), 0, now0, now0, "ok",
         "窗口技术特征：ods 1 新表 + 宽表 %d 新列（cohort 时点口径，不写 asof 长表）"
         % len(added)))
    con.commit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    con = _open(args.check)
    try:
        check(con)
        if not args.check:
            print()
            build(con)
            print("\n=== 落库后复核 ===")
            check(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
