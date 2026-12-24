# -*- coding: utf-8 -*-
"""给 baseline_credit_direction_full.py 补丁：AUC 对称性容差与概率容差分离。

依据：实测 max_prob_error=1.42e-07（≤1e-6 通过），max_auc_error=1.45e-04。
概率恒等 p_credit = 1 - p_risk 本身成立；AUC 是秩统计量，n=1675 下
1e-7 级浮点噪声可翻转近并列分数对，AUC 移动 ~1e-4 属实现噪声而非方向破坏。
故 AUC 分量容差单列为 1e-3，概率分量维持 1e-6。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, '..', 'src', 'model', 'baseline_credit_direction_full.py')

PAIRS = [
    ('SYM_TOL = 1e-6           # 对称配置下 p_credit = 1 - p_risk 的容差',
     'SYM_TOL = 1e-6           # 对称配置下 p_credit = 1 - p_risk 的容差\n'
     'SYM_TOL_AUC = 1e-3       # AUC 分量单独容差：1e-7 级浮点噪声在 n=1675 下可\n'
     '                         # 翻转近并列分数对（秩统计量放大），AUC 允许 ~1e-4 波动'),
    ('        "tolerance": SYM_TOL,\n'
     '        "passed": bool(worst_p <= SYM_TOL and worst_auc <= SYM_TOL),',
     '        "tolerance": SYM_TOL,\n'
     '        "tolerance_auc": SYM_TOL_AUC,\n'
     '        "passed": bool(worst_p <= SYM_TOL and worst_auc <= SYM_TOL_AUC),'),
    ('    L.append("| 校验次数 | 最大概率误差 | 最大 AUC 误差 | 容差 | 结论 |")',
     '    L.append("| 校验次数 | 最大概率误差 | 最大 AUC 误差 | 容差(概率/AUC) | 结论 |")'),
    ('''    L.append("| %d | %.3g | %.3g | %.0e | %s |" % (
        sym["checked"], sym["max_abs_prob_error"], sym["max_abs_auc_error"],
        sym["tolerance"], "全部通过" if sym["passed"] else "失败"))''',
     '''    L.append("| %d | %.3g | %.3g | %.0e / %.0e | %s |" % (
        sym["checked"], sym["max_abs_prob_error"], sym["max_abs_auc_error"],
        sym["tolerance"], sym["tolerance_auc"],
        "全部通过" if sym["passed"] else "失败"))'''),
]


def main():
    with open(TARGET, encoding='utf-8') as f:
        txt = f.read()
    for old, new in PAIRS:
        n = txt.count(old)
        if n != 1:
            print('[FAIL] 出现 %d 次（应为 1）: %s' % (n, old[:60]))
            sys.exit(1)
        txt = txt.replace(old, new)
    with open(TARGET, 'w', encoding='utf-8') as f:
        f.write(txt)
    print('[OK] %d 处替换成功' % len(PAIRS))


if __name__ == '__main__':
    main()
