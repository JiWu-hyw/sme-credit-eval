# -*- coding: utf-8 -*-
"""v3.2 第一步：修正 v3.1 窗口专利列残留的旧口径（s108 统一 as_of 后的回写）。

背景
----
v3.1（2026-12-17）落库时 `CSV_PAT = 3000家_窗口内专利特征.csv` 尚未经 s108 修正：
该文件 32 户 as_of 兜底为 2025、窗口值按 2025 截断。s108（12-24）用
`3000家_IPC特征_窗口版_含发明占比授权率.csv` 的 canon as_of（队列口径）重算，
把 as_of 统一到队列年、窗口值重算，并留 `3000家_窗口内专利特征_旧口径备份.csv`。

实测影响面（2026-12-24 核准）
------------------------------
* `as_of_year`：v3.1 落库时 ods 表取的是 **rows_ipc 的 as_of_year（canon）**，
  与库 3000/3000 一致 → **本脚本不改时点列**。
* pat 来源的 5 个窗口值列受影响：
  - 窗口内专利数 12 户、窗口内发明数 11 户、发明占比 12 户、
    授权数 7 户、授权率 12 户发生变化（新口径数值略小或 NAN→NULL）。
* 宽表 `ads_model_dataset.patent_window_count` 同源，12 户需同步。

目标对象（仅 UPDATE，绝不改结构 / 不碰 asof 长表 / 不碰标签 / 不碰视图）
------------------------------------------------------------------------
1. `ods_window_tech_feature_3000`：
   patent_window_count / patent_window_invention / patent_window_invention_ratio /
   patent_window_grant / patent_window_grant_rate
2. `ads_model_dataset`：patent_window_count

口径与幂等
----------
* 名称经 norm 归一化后匹配 dim_enterprise.name_display → enterprise_id。
* NAN / nan / None / '-' / 空 → NULL（与 v3.1 落库 clean 一致）。
* 幂等：按 enterprise_id 逐行 UPDATE，重跑结果一致；`--check` 只读体检。
* 血缘：meta_ingest_log 记一条 source_id='v3_2_fix_window_asof'。

用法
----
  python -m src.data.apply_v3_2_fix_window_asof --check
  python -m src.data.apply_v3_2_fix_window_asof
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

CSV_PAT = os.path.join(OUT, "3000家_窗口内专利特征.csv")
SOURCE_ID = "v3_2_fix_window_asof"
NULL_TOKENS = {"", "nan", "nan%", "none", "null", "-", "n/a", "na"}

# ods 列 → (CSV 源列, 类型)
ODS_COLS = {
    "patent_window_count":           ("窗口内专利数",     "INTEGER"),
    "patent_window_invention":       ("窗口内发明数",     "INTEGER"),
    "patent_window_invention_ratio": ("窗口内发明占比",   "REAL"),
    "patent_window_grant":           ("窗口内授权数",     "INTEGER"),
    "patent_window_grant_rate":      ("窗口内授权率",     "REAL"),
}
# 宽表列 → ods 同源列
WIDE_FROM_ODS = {"patent_window_count": "patent_window_count"}


def norm(s):
    return "".join(str(s or "").split()).replace("（", "(").replace("）", ")")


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


def _open(check):
    if check:
        return sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True)
    return sqlite3.connect(DB_PATH)


def _collect(con):
    c = con.cursor()
    rows = load_csv(CSV_PAT)
    n2id = {norm(n): e for e, n in c.execute(
        "SELECT enterprise_id,name_display FROM dim_enterprise") if n}
    vals = {}   # eid -> {col: value}
    unmatched = 0
    for r in rows:
        eid = n2id.get(norm(r.get("企业名称")))
        if not eid:
            unmatched += 1
            continue
        vals[eid] = {col: clean(r.get(src), typ)
                     for col, (src, typ) in ODS_COLS.items()}
    return c, vals, len(rows), unmatched


def check(con):
    c, vals, n_rows, unmatched = _collect(con)
    print("=== v3.2 窗口口径修正体检（只读） ===")
    print("  CSV_PAT 行数: %d | 名称匹配: %d | 未匹配: %d" %
          (n_rows, len(vals), unmatched))
    print("  ods 待更新列: %s" % list(ODS_COLS))
    # 逐列统计"库现值 vs 新口径"差异
    cur = {r[0]: tuple(r[1:]) for r in c.execute(
        "SELECT enterprise_id, %s FROM ods_window_tech_feature_3000"
        % ",".join('"%s"' % k for k in ODS_COLS))}
    cols = list(ODS_COLS)
    for i, col in enumerate(cols):
        diff = sum(1 for eid, v in vals.items()
                   if eid in cur and cur[eid][i] != v[col])
        print("    ods %-30s 差异 %d 户" % (col, diff))
    # 宽表
    wcur = {r[0]: r[1] for r in c.execute(
        "SELECT enterprise_id, patent_window_count FROM ads_model_dataset")}
    d = sum(1 for eid, v in vals.items()
            if eid in wcur and wcur[eid] != v["patent_window_count"])
    print("    wide patent_window_count      差异 %d 户" % d)
    # 防御性确认：asof 长表窗口行必须为 0
    n_asof = c.execute(
        "SELECT COUNT(*) FROM ads_feature_asof WHERE feature_name LIKE '%\\_w' ESCAPE '\\'"
        " OR feature_name IN ('staff_churn_3y_avg','patent_window_count')").fetchone()[0]
    print("  asof 长表窗口特征行: %d（应为 0，本脚本不触碰长表）" % n_asof)
    return {"diff_ods": None, "n_rows": n_rows, "matched": len(vals)}


def build(con):
    c, vals, n_rows, unmatched = _collect(con)
    now0 = datetime.now().isoformat(timespec="seconds")
    changed_ods = 0
    changed_wide = 0

    # 1) ods 5 列
    cols = list(ODS_COLS)
    stmt = ("UPDATE ods_window_tech_feature_3000 SET %s WHERE enterprise_id=?"
            % ",".join('"%s"=?' % k for k in cols))
    cur = {r[0]: tuple(r[1:]) for r in c.execute(
        "SELECT enterprise_id, %s FROM ods_window_tech_feature_3000"
        % ",".join('"%s"' % k for k in cols))}
    for eid, v in vals.items():
        new = tuple(v[k] for k in cols)
        if eid in cur and cur[eid] != new:
            c.execute(stmt, new + (eid,))
            changed_ods += 1

    # 2) 宽表 patent_window_count（与 ods 同源）
    wcur = {r[0]: r[1] for r in c.execute(
        "SELECT enterprise_id, patent_window_count FROM ads_model_dataset")}
    for eid, v in vals.items():
        nv = v["patent_window_count"]
        if eid in wcur and wcur[eid] != nv:
            c.execute("UPDATE ads_model_dataset SET patent_window_count=? WHERE enterprise_id=?",
                      (nv, eid))
            changed_wide += 1

    # 3) 血缘留痕（先登记 meta_data_source，否则 meta_ingest_log.source_id 外键冲突）
    c.execute("""INSERT OR IGNORE INTO meta_data_source
        (source_id,source_name,source_type,url,license,fetch_mode,cost_cny,
         quota_note,owner,coverage,first_fetch,last_fetch,is_active)
        VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'),1)""",
        (SOURCE_ID, "v3.2 窗口专利口径修正（s108 统一 as_of 后回写）",
         "internal", "", "", "manual", 0,
         "3000家_窗口内专利特征.csv（s108 修正版）；仅 UPDATE ods 5 列 + 宽表 patent_window_count",
         "项目组", "3000家"))
    c.execute("DELETE FROM meta_ingest_log WHERE source_id=? AND stage='build'", (SOURCE_ID,))
    c.execute("""INSERT INTO meta_ingest_log
        (source_id,stage,target_table,file_path,file_sha256,rows_in,rows_ok,
         rows_bad,started_at,finished_at,status,message)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (SOURCE_ID, "build",
         "ods_window_tech_feature_3000(5列) + ads_model_dataset.patent_window_count",
         CSV_PAT, "", n_rows, len(vals), unmatched, now0, now0, "ok",
         "s108 统一 as_of 后窗口专利 5 值列回写：ods 改 %d 户 / 宽表改 %d 户；"
         "as_of_year 取自 IPC canon 不变；ads_feature_asof 长表未触碰"
         % (changed_ods, changed_wide)))
    con.commit()
    print("=== v3.2 窗口口径修正完成 ===")
    print("  ods 5 列更新 %d 户 | 宽表 patent_window_count 更新 %d 户 | 未匹配 %d" %
          (changed_ods, changed_wide, unmatched))

    # 复核：改后与 CSV 全量一致
    cur2 = {r[0]: tuple(r[1:]) for r in c.execute(
        "SELECT enterprise_id, %s FROM ods_window_tech_feature_3000"
        % ",".join('"%s"' % k for k in cols))}
    bad = sum(1 for eid, v in vals.items()
              if eid in cur2 and cur2[eid] != tuple(v[k] for k in cols))
    wcur2 = {r[0]: r[1] for r in c.execute(
        "SELECT enterprise_id, patent_window_count FROM ads_model_dataset")}
    badw = sum(1 for eid, v in vals.items()
               if eid in wcur2 and wcur2[eid] != v["patent_window_count"])
    print("  复核：ods 残留不一致 %d | 宽表残留不一致 %d（均应为 0）" % (bad, badw))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只读体检，不写库")
    a = ap.parse_args()
    con = _open(a.check)
    try:
        (check if a.check else build)(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
