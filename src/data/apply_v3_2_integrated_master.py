# -*- coding: utf-8 -*-
"""v3.2 第二步：把 s109 数据侧整合成果落为 ods 贴源整合表（纯新增，零破坏）。

数据源
------
`_data_collect/out/3000家_整合总表_20261224.csv`（214 列 × 3000 行）
—— 用户 12-23~12-24 用 s93~s110 采集/解析/整合，s109 由 11 个来源文件
按企业名称拼成，带「字段说明」「数据来源」sheet，`_check_merged.json` verdict=pass。

为什么落 ods 贴源表而不是扩训练宽表
------------------------------------
* 库内 653 个列名全为英文规范命名；整合总表 214 列为中文数据侧列名，
  二者定位不同（规范建模库 vs 数据侧贴源整合成果），强行映射进 ads_model_dataset
  会触碰 v3.0 定稿的 3350 锚点 / 29 列 / 训练视图契约（v3.1 曾因 asof 污染清理过）。
* 遵循 add-new-no-overwrite：新增 `ods_integrated_master_20261224` 一张贴源表，
  原样保留全部 214 列 + 来源信息，不修改任何既有表/视图/标签/长表。
* 建模需要新特征时，从本贴源表按英文规范派生，作为独立步骤。

落库目标
--------
1. 新表 `ods_integrated_master_20261224`：
   enterprise_id（关联键，取自 dim_enterprise 名称直匹）+ 214 个原样中文列。
   全部 TEXT 贴源保真（不做类型转换，避免信息损失）。
2. meta_data_source / meta_ingest_log 血缘留痕。

口径与幂等
----------
* 名称经 norm 归一化后匹配 dim_enterprise.name_display → enterprise_id（实测 3000/3000）。
* 幂等：表已存在则 DELETE 全表再 INSERT；`--check` 只读体检。
* 严格不触碰 ads_feature_asof / ads_label / 任何视图 / ads_model_dataset。

用法
----
  python -m src.data.apply_v3_2_integrated_master --check
  python -m src.data.apply_v3_2_integrated_master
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

CSV_MASTER = os.path.join(OUT, "3000家_整合总表_20261224.csv")
TABLE = "ods_integrated_master_20261224"
SOURCE_ID = "v3_2_integrated_master"


def norm(s):
    return "".join(str(s or "").split()).replace("（", "(").replace("）", ")")


def load_csv(path):
    raw = open(path, "rb").read()
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def _open(check):
    if check:
        return sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True)
    return sqlite3.connect(DB_PATH)


def check(con):
    c = con.cursor()
    rows = load_csv(CSV_MASTER)
    hdr = list(rows[0].keys())
    n2id = {norm(n): e for e, n in c.execute(
        "SELECT enterprise_id,name_display FROM dim_enterprise") if n}
    m = sum(1 for r in rows if norm(r.get("企业名称")) in n2id)
    print("=== v3.2 贴源整合表体检（只读） ===")
    print("  CSV: %d 行 × %d 列" % (len(rows), len(hdr)))
    print("  名称直匹 dim_enterprise: %d/%d" % (m, len(rows)))
    print("  表 %s 已存在: %s" % (TABLE, bool(c.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?", (TABLE,)).fetchone()[0])))
    # 防御性确认：这些对象本脚本绝不触碰
    print("  ads_feature_asof 行数: %d（本脚本不改动）" %
          c.execute("SELECT COUNT(*) FROM ads_feature_asof").fetchone()[0])
    print("  ads_label 行数: %d（本脚本不改动）" %
          c.execute("SELECT COUNT(*) FROM ads_label").fetchone()[0])
    return {"rows": len(rows), "cols": len(hdr), "matched": m}


def build(con):
    c = con.cursor()
    now0 = datetime.now().isoformat(timespec="seconds")
    rows = load_csv(CSV_MASTER)
    hdr = list(rows[0].keys())
    n2id = {norm(n): e for e, n in c.execute(
        "SELECT enterprise_id,name_display FROM dim_enterprise") if n}

    # 1) meta_data_source
    c.execute("""INSERT OR IGNORE INTO meta_data_source
        (source_id,source_name,source_type,url,license,fetch_mode,cost_cny,
         quota_note,owner,coverage,first_fetch,last_fetch,is_active)
        VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'),1)""",
        (SOURCE_ID, "v3.2 数据侧整合总表（12-23~12-24 s93~s110，214列）",
         "internal", "", "", "manual", 0,
         "11 个来源文件按企业名称拼成，_check_merged.json verdict=pass",
         "项目组", "3000家"))

    # 2) 建表：enterprise_id + 214 原样列（引号包裹中文列名）
    coldefs = ['"enterprise_id" TEXT'] + ['"%s" TEXT' % h.replace('"', '""') for h in hdr]
    c.execute("CREATE TABLE IF NOT EXISTS %s (%s)" % (TABLE, ",".join(coldefs)))
    # 幂等：若历史遗留缺列则补齐
    exist = {r[1] for r in c.execute('PRAGMA table_info("%s")' % TABLE)}
    for h in hdr:
        if h not in exist:
            c.execute('ALTER TABLE "%s" ADD COLUMN "%s" TEXT' % (TABLE, h.replace('"', '""')))
    c.execute('DELETE FROM "%s"' % TABLE)

    # 3) INSERT
    cols = ["enterprise_id"] + hdr
    stmt = 'INSERT INTO "%s" (%s) VALUES (%s)' % (
        TABLE, ",".join('"%s"' % x.replace('"', '""') for x in cols),
        ",".join("?" * len(cols)))
    data, unmatched = [], 0
    for r in rows:
        eid = n2id.get(norm(r.get("企业名称")))
        if not eid:
            unmatched += 1
        data.append([eid] + [r.get(h) for h in hdr])
    c.executemany(stmt, data)

    # 4) 血缘
    c.execute("DELETE FROM meta_ingest_log WHERE source_id=? AND stage='build'", (SOURCE_ID,))
    c.execute("""INSERT INTO meta_ingest_log
        (source_id,stage,target_table,file_path,file_sha256,rows_in,rows_ok,
         rows_bad,started_at,finished_at,status,message)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (SOURCE_ID, "build", TABLE, CSV_MASTER, "", len(rows), len(rows) - unmatched,
         unmatched, now0, now0, "ok",
         "s109 整合总表贴源落库：214 中文列原样保留 + enterprise_id 关联键；"
         "纯新增表，未改任何既有表/视图/标签/asof 长表"))
    con.commit()

    print("=== v3.2 贴源整合表落库完成 ===")
    print("  %s: %d 行 × %d 列（enterprise_id + 214 原样列）" %
          (TABLE, c.execute('SELECT COUNT(*) FROM "%s"' % TABLE).fetchone()[0],
           len(c.execute('PRAGMA table_info("%s")' % TABLE).fetchall())))
    print("  名称未匹配: %d" % unmatched)
    print("  eid 非空: %d" % c.execute(
        'SELECT COUNT("enterprise_id") FROM "%s"' % TABLE).fetchone()[0])
    # 复核：抽 3 列与 CSV 全量一致性
    for h in ["企业名称", "label", "窗口内专利数", "CC条数"]:
        if h not in hdr:
            continue
        db = {r[0]: r[1] for r in c.execute(
            'SELECT "enterprise_id", "%s" FROM "%s"' % (h, TABLE))}
        bad = sum(1 for eid, r in zip(
            [n2id.get(norm(x.get("企业名称"))) for x in rows], rows)
            if eid and db.get(eid) != r.get(h))
        print("  复核 %-12s 与 CSV 不一致: %d（应为 0）" % (h, bad))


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
