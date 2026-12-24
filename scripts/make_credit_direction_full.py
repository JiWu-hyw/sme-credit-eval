# -*- coding: utf-8 -*-
"""从 baseline_credit_direction.py 生成 v3.1 全量版（1675 家）副本。

只替换写死的旧口径数字（307/286/21/614/8-13）与输出文件名（加 _full 后缀），
协议、超参、验证逻辑一行不动。每个替换串必须恰好出现 1 次，否则报错退出。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'model', 'baseline_credit_direction.py')
DST = os.path.join(HERE, '..', 'src', 'model', 'baseline_credit_direction_full.py')

PAIRS = [
    # --- 输出文件名（保留历史产物） ---
    ('OUT_JSON = os.path.join(OUT_DIR, "credit_direction_asof.json")',
     'OUT_JSON = os.path.join(OUT_DIR, "credit_direction_asof_full.json")'),
    ('OUT_MD = os.path.join(OUT_DIR, "credit_direction_asof_report.md")',
     'OUT_MD = os.path.join(OUT_DIR, "credit_direction_asof_full_report.md")'),
    ('SHAP_JSON = os.path.join(OUT_DIR, "shap_credit_direction.json")',
     'SHAP_JSON = os.path.join(OUT_DIR, "shap_credit_direction_full.json")'),
    ('SHAP_CSV = os.path.join(OUT_DIR, "shap_credit_direction.csv")',
     'SHAP_CSV = os.path.join(OUT_DIR, "shap_credit_direction_full.csv")'),
    ('SHAP_PNG = os.path.join(OUT_DIR, "shap_credit_direction.png")',
     'SHAP_PNG = os.path.join(OUT_DIR, "shap_credit_direction_full.png")'),
    # --- 数据量断言：307→1675 / 286→1568 / 614→3350 ---
    ('assert len(df) == 307, "训练视图应为 307 家"',
     'assert len(df) == 1675, "训练视图应为 1675 家（v3.1 全量）"'),
    ('assert int(df["label"].sum()) == 286, "正例（好企业）应为 286 家"',
     'assert int(df["label"].sum()) == 1568, "正例（好企业）应为 1568 家（v3.1 全量）"'),
    ('assert len(df) == 614, "as-of 视图应为 307×2=614 行"',
     'assert len(df) == 3350, "as-of 视图应为 1675×2=3350 行（v3.1 全量）"'),
    ('"对齐行数异常（应为 307）"', '"对齐行数异常（应为 1675）"'),
    # --- 结果元数据 ---
    ('"generated_by": "src/model/baseline_credit_direction.py"',
     '"generated_by": "src/model/baseline_credit_direction_full.py"'),
    ('"schema_version": "v1.9"', '"schema_version": "v3.1-full"'),
    ('"label_source": "v_model_train_ready_credit（1=好企业/资质存续 286，0=坏企业/断档 21）"',
     '"label_source": "v_model_train_ready_credit（1=好企业/资质存续 1568，0=坏企业/断档 107）"'),
    ('"positive_class": "好企业·资质存续（286）"',
     '"positive_class": "好企业·资质存续（1568）"'),
    ('"negative_class": "坏企业·资质断档（21）"',
     '"negative_class": "坏企业·资质断档（107）"'),
    ('"方向翻转后 scale_pos_weight 从 286/21 变为 21/286≈0.073，"',
     '"方向翻转后 scale_pos_weight 从 1568/107 变为 107/1568≈0.068，"'),
    # --- 报告头 ---
    ('''L.append("> 生成：`src/model/baseline_credit_direction.py`｜库 schema **v1.9**｜"
             "样本 307 家（**正例 286 好企业 / 负例 21 断档**）\\n")''',
     '''L.append("> 生成：`src/model/baseline_credit_direction_full.py`｜库 schema **v3.1**｜"
             "样本 1675 家（**正例 1568 好企业 / 负例 107 断档**）\\n")'''),
    ('"旧版把 21 家资质断档当「正例」是错的，**旧底表不动**，训练改用 "',
     '"旧版把资质断档当「正例」是错的，**旧底表不动**，训练改用 "'),
    # --- §4 结论 ---
    ('''"**仍在噪声附近**。\\n" % (''',
     '''"（若模型 AUC 未明显高于地板，则仍在噪声附近）。\\n" % ('''),
    ('"标签单一、负例仅 21 家、缺少独立结果标签 —— 这正是 P1 多标签测评要解决的，"',
     '"标签单一、负例仅 107 家、缺少独立结果标签 —— 这正是 P1 多标签测评要解决的，"'),
    # --- §6 分队列（负例 8/13 → 46/61，其余表述改条件式） ---
    ('''L.append("\\n> 队列分组负例仅 8 / 13 家，沿用主协议的 `min_child_weight=5 / gamma=0.5` "''',
     '''L.append("\\n> 队列分组负例 46 / 61 家（旧 500 家库仅 8/13），沿用主协议的 `min_child_weight=5 / gamma=0.5` "'''),
    ('''L.append("\\n> ⚠️ 每个队列的负例只有约 10 家，`RepeatedStratifiedKFold(3, %d)` "
             "每折仅 2–3 个负例，**AUC 点估计不可信**，只用于确认"''',
     '''L.append("\\n> ⚠️ 队列负例 46/61 家，`RepeatedStratifiedKFold(3, %d)` "
             "每折约 15–20 个负例，AUC 点估计仍需对照置换地板解读，只用于确认"'''),
    ('''    L.append("\\n> 特别提示：2021 队列 LR AUC=%.4f **低于其置换地板 %.4f**，"
             "说明该分组在 8 个负例下没有可辨识信号；两个队列的置换地板本身也远高于 0.5，"
             "印证极小样本下 AUC 方差极大，表内数值不得当作分队列结论。\\n" % (
                 by_cohort["2021"]["logistic_regression"]["auc_mean"],
                 by_cohort["2021"]["permutation"]["logistic_regression"]["auc_mean"]))''',
     '''    _lr21 = by_cohort["2021"]["logistic_regression"]["auc_mean"]
    _pm21 = by_cohort["2021"]["permutation"]["logistic_regression"]["auc_mean"]
    _cmp = "**低于**" if _lr21 < _pm21 else "**不低于**"
    L.append("\\n> 特别提示：2021 队列 LR AUC=%.4f %s其置换地板 %.4f；"
             "若低于地板则该分组无可辨识信号。表内数值须对照置换地板解读，"
             "不得单独当作分队列结论。\\n" % (_lr21, _cmp, _pm21))'''),
    ('''    L.append("- 运行期 XGB 曾提示 `Dataset ... only positive or negative samples`："
             "队列负例 8/13 家，折内验证集偶发单类，只影响该折早停用的 AUC 计算，"''',
     '''    L.append("- 运行期 XGB 如提示 `Dataset ... only positive or negative samples`："
             "队列负例较少时折内验证集偶发单类，只影响该折早停用的 AUC 计算，"'''),
    # --- make_sym_xgb 注释 ---
    ('    # 队列分组负例仅 8/13 家，主协议的 min_child_weight=5 / gamma=0.5',
     '    # 队列分组负例较少时（旧库 8/13、全量 46/61），主协议的 min_child_weight=5 / gamma=0.5'),
    # --- §8 口径边界 ---
    ('"2. 负例 21 家、置换地板约 0.5，任何准确率/AUC 点估计都不成立；"',
     '"2. 负例 107 家、置换地板以本轮实测为准，任何准确率/AUC 点估计都不成立；"'),
    ('"4. 本轮新增 `src/model/baseline_credit_direction.py`、守卫测试与 `outputs/` 产物，"',
     '"4. 本轮新增 `src/model/baseline_credit_direction_full.py`（v3.1 全量 1675 家），"'),
    # --- 模块 docstring 关键行 ---
    ('`v_model_train_ready_credit`（307 家，正确方向）',
     '`v_model_train_ready_credit`（1675 家，正确方向）'),
]


def main():
    with open(SRC, encoding='utf-8') as f:
        txt = f.read()
    for old, new in PAIRS:
        n = txt.count(old)
        if n != 1:
            print('[FAIL] 出现 %d 次（应为 1）: %s' % (n, old[:60]))
            sys.exit(1)
        txt = txt.replace(old, new)
    with open(DST, 'w', encoding='utf-8') as f:
        f.write(txt)
    print('[OK] 写出', os.path.normpath(DST))
    print('[OK] %d 处替换全部成功' % len(PAIRS))


if __name__ == '__main__':
    main()
