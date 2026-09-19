"""V18独立机械复核：逐行重算V、P、H和冻结V10收益。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / 'V10动量排名路径复算研究_V18'
阶段_明细 = 阶段_输出 / '全部买点联合区域明细_V18.csv.gz'
阶段_前缀 = '行业排名路径窗口'
阶段_分位 = [45, 50, 55, 65, 70, 75, 80, 85, 90, 95, 100]


def 阶段_速度矩阵(排名, n):
    out = np.full_like(排名, np.nan, dtype=float)
    for i in range(排名.shape[0]):
        for t in range(n, 排名.shape[1]):
            x = 排名[i, t - n:t + 1]
            if np.isfinite(x).all():
                out[i, t] = (x[0] - x[-1]) / n
    return out


def 阶段_运行():
    表 = pd.read_csv(阶段_明细)
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz') as f:
        排名 = f['既有/官方行业六十日对数价格回归动量行业排名']
    评价 = pd.read_csv(阶段_目录 / '入场验证结果_V10/全部入场事件与评价_V10.csv.gz')
    评价 = 评价[np.isclose(评价['每边费用'], .001)]
    冻结 = pd.read_csv(阶段_目录 / '入场验证结果_V10/冻结入场清单_V10.csv')
    评价 = 评价.merge(冻结[['行业代码', '信号日期']], on=['行业代码', '信号日期'], how='inner')
    收益 = 评价.pivot(index=['行业代码', '信号日期'], columns='观察期', values='行业入场研究观察期扣费收益率')
    速度 = {n: 阶段_速度矩阵(排名, n) for n in [3, 4, 5, 6]}
    公式数 = H数 = 收益数 = 0
    for r in 表.itertuples(index=False):
        i, t, n = int(r.行业索引), int(r.日期索引), int(r.窗口)
        x = 排名[i, t - n:t + 1]
        d = x[:-1] - x[1:]
        D, A, Q = d.sum(), np.abs(d).sum(), (d * d).sum()
        V = D / n
        P = 100 * D * A / (n * Q) if Q else 0.0
        np.testing.assert_allclose(getattr(r, 阶段_前缀 + '日均改善速度'), V, atol=1e-12)
        np.testing.assert_allclose(getattr(r, 阶段_前缀 + '持续性分数'), P, atol=1e-12)
        公式数 += 1
        历 = np.abs(速度[n][i, max(0, t - 252):t])
        历 = 历[np.isfinite(历)]
        for q in 阶段_分位:
            期望 = np.quantile(历, q / 100) if len(历) >= 200 else np.nan
            np.testing.assert_allclose(getattr(r, f'H{q}'), 期望, atol=1e-12, equal_nan=True)
            H数 += 1
        key = (r.行业代码, r.信号日期)
        for h in [1, 3, 5, 10, 20]:
            np.testing.assert_allclose(getattr(r, f'收益{h}'), 收益.loc[key, h], atol=1e-14)
            收益数 += 1
    assert len(表) == 364
    assert len(表[['行业代码', '信号日期']].drop_duplicates()) == 91
    assert set(表.groupby(['行业代码', '信号日期']).size()) == {4}
    assert len(表[表.H90.notna()][['行业代码', '信号日期']].drop_duplicates()) == 89

    工具 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_41_V18.py'))
    比较 = pd.read_csv(阶段_输出 / '有限候选与时间分段_V18.csv')
    重算 = []
    for 段 in 工具['阶段_区间']:
        基 = 工具['阶段_范围'](表, 段)
        重算.append({'区间': 段, '窗口': 0, '候选': '冻结V10', '机制': '冻结V10', **工具['阶段_统计'](基[基['窗口'] == 3])})
        for x in 工具['阶段_候选比较'](基).to_dict('records'):
            重算.append({'区间': 段, **x})
    重算 = pd.DataFrame(重算)
    原 = 比较[比较['区间'].isin(工具['阶段_区间'])].reset_index(drop=True)
    重算 = 重算[原.columns].reset_index(drop=True)
    for c in 原.columns:
        if pd.api.types.is_numeric_dtype(原[c]):
            np.testing.assert_allclose(原[c], 重算[c], atol=1e-14, equal_nan=True)
        else:
            assert 原[c].fillna('').equals(重算[c].fillna('')), c

    v10 = 工具['阶段_核验V10冻结']()
    v1617 = 工具['阶段_核验V16V17冻结']()
    结果 = {
        '通过': True,
        '明细行': len(表),
        '独立重算V与P行数': 公式数,
        '独立重算历史分位数值数': H数,
        '逐项核对扣费收益数': 收益数,
        '候选时间分段全表重算一致': True,
        'V10冻结资产未变': v10,
        'V16V17冻结资产未变': v1617,
        '数据库连接次数': 0,
        '明细SHA256': hashlib.sha256(阶段_明细.read_bytes()).hexdigest(),
    }
    (阶段_输出 / '独立复核_V18.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False))


if __name__ == '__main__':
    阶段_运行()
