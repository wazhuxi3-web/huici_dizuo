"""按冻结V16/V17算法复算冻结V10的60日回归动量排名路径。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / 'V10动量排名路径复算研究_V18'
阶段_协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V10动量排名路径复算协议_V18.md'
阶段_前缀 = '行业排名路径窗口'
阶段_收益 = '行业入场研究观察期扣费收益率'
阶段_窗口 = [3, 4, 5, 6]
阶段_分位 = [45, 50, 55, 65, 70, 75, 80, 85, 90, 95, 100]
阶段_模式 = ['持续改善', '中段持续改善', '宽段持续改善', '高速持续改善', '高持续改善']
阶段_区间 = {
    '全期': ('2014-01-01', '2023-01-01'),
    '发现2014—2017': ('2014-01-01', '2018-01-01'),
    '验证2018—2020': ('2018-01-01', '2021-01-01'),
    '复核2021—2022': ('2021-01-01', '2023-01-01'),
    '历史主评价2018—2022': ('2018-01-01', '2023-01-01'),
}


def 阶段_转换(x):
    if isinstance(x, dict):
        return {str(k): 阶段_转换(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [阶段_转换(v) for v in x]
    if isinstance(x, np.ndarray):
        return 阶段_转换(x.tolist())
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else None
    return x


def 阶段_保存(名, 对象):
    (阶段_输出 / 名).write_text(
        json.dumps(阶段_转换(对象), ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8'
    )


def 阶段_文件摘要(路径):
    return hashlib.sha256(路径.read_bytes()).hexdigest()


def 阶段_核验V10冻结():
    清单 = json.loads((阶段_目录 / '入场验证结果_V10/V10冻结资产清单.json').read_text(encoding='utf-8'))
    for 相对, 期望 in 清单['资产SHA256'].items():
        路径 = 阶段_目录 / 相对
        assert 路径.is_file(), 相对
        assert 阶段_文件摘要(路径) == 期望, f'V10冻结资产发生变化：{相对}'
    return {'通过': True, '资产数': len(清单['资产SHA256']), '冻结入场点数': 清单['冻结入场点数']}


def 阶段_核验V16V17冻结():
    工具 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_40_V17.py'))
    结果 = 工具['阶段_核验']()
    assert 结果['冻结总指纹SHA256'] == '4d3588ab460fadc6c8e48f25ef6aaa874b9cd873657485e353f890baf7eff89d'
    return 结果


def 阶段_统计(表):
    结果 = {
        '事件数': len(表),
        '行业数': 表['行业代码'].nunique(),
        '年份数': 表['信号日期'].str[:4].nunique(),
        '日期数': 表['信号日期'].nunique(),
    }
    for h in [5, 10, 20]:
        收 = 表[f'收益{h}']
        结果.update({
            f'胜率{h}': (收 > 0).mean() if len(收) else np.nan,
            f'均值{h}': 收.mean(),
            f'中位数{h}': 收.median(),
            f'日期等权均值{h}': 表.groupby('信号日期')[f'收益{h}'].mean().mean(),
            f'下尾5%{h}': 收.quantile(.05),
        })
    结果['目标达标'] = bool(
        len(表)
        and max(结果[f'胜率{h}'] for h in [5, 10, 20]) > .60
        and 结果['均值10'] > .01
        and 结果['均值20'] > .01
    )
    结果['达标胜率期限'] = '/'.join(str(h) for h in [5, 10, 20] if 结果[f'胜率{h}'] > .60)
    return 结果


def 阶段_范围(表, 名):
    起, 止 = 阶段_区间[名] if 名 in 阶段_区间 else (str(名) + '-01-01', str(int(名) + 1) + '-01-01')
    return 表[
        表['信号日期'].ge(起)
        & 表['信号日期'].lt(止)
        & 表['评价终点20'].lt(止)
        & 表['二十日观察完整']
    ].copy()


def 阶段_筛选(表, 模式, P=50, 下=50, 上=None):
    速度 = 表[阶段_前缀 + '日均改善速度']
    持续 = 表[阶段_前缀 + '持续性分数']
    if 模式 == '高持续改善':
        P = 75 if P == 50 else P
    合格 = (速度 > 0) & (持续 >= P)
    if 模式 in ['中段持续改善', '宽段持续改善']:
        上 = 上 if 上 is not None else (90 if 模式 == '中段持续改善' else 95)
        合格 &= (速度 > 表[f'H{下}']) & (速度 <= 表[f'H{上}'])
    elif 模式 == '高速持续改善':
        合格 &= 速度 > 表[f'H{上 or 90}']
    return 合格


def 阶段_候选比较(表):
    行 = []
    for n in 阶段_窗口:
        子 = 表[表['窗口'] == n]
        for 模式 in 阶段_模式:
            行.append({'窗口': n, '候选': f'{n}日{模式}', '机制': 模式, **阶段_统计(子[阶段_筛选(子, 模式)])})
    return pd.DataFrame(行)


def 阶段_选择(表):
    统计 = 阶段_候选比较(表)
    合格 = 统计[(统计['事件数'] >= 15) & (统计['行业数'] >= 8) & (统计['年份数'] >= 3) & 统计['目标达标']]
    if 合格.empty:
        return None, 统计
    合格 = 合格.assign(复杂度=合格['机制'].map({m: i for i, m in enumerate(阶段_模式)})).sort_values(
        ['均值10', '均值20', '胜率10', '复杂度', '窗口'], ascending=[False, False, False, True, True]
    )
    return 合格.iloc[0].to_dict(), 统计


def 阶段_构造速度矩阵(排名, n):
    行数, 列数 = 排名.shape
    速度 = np.full((行数, 列数), np.nan)
    持续 = np.full((行数, 列数), np.nan)
    for t in range(n, 列数):
        路径 = 排名[:, t - n:t + 1]
        有效 = np.isfinite(路径).all(axis=1)
        d = -np.diff(路径, axis=1)
        D = d.sum(axis=1)
        A = np.abs(d).sum(axis=1)
        Q = (d * d).sum(axis=1)
        速度[有效, t] = D[有效] / n
        p = np.zeros(行数)
        nz = Q > 0
        p[nz] = 100 * D[nz] * A[nz] / (n * Q[nz])
        持续[有效, t] = p[有效]
    return 速度, 持续


def 阶段_构造事件表():
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz') as f:
        排名 = f['既有/官方行业六十日对数价格回归动量行业排名']
    冻结 = pd.read_csv(阶段_目录 / '入场验证结果_V10/冻结入场清单_V10.csv')
    assert len(冻结) == 91 and len(冻结[['行业代码', '信号日期']].drop_duplicates()) == 91
    评价 = pd.read_csv(阶段_目录 / '入场验证结果_V10/全部入场事件与评价_V10.csv.gz')
    评价 = 评价[np.isclose(评价['每边费用'], .001)].copy()
    评价 = 评价.merge(冻结[['行业代码', '信号日期']], on=['行业代码', '信号日期'], how='inner')
    收宽 = 评价.pivot(index=['行业代码', '信号日期'], columns='观察期', values=阶段_收益)
    终点 = 评价[评价['观察期'] == 20].set_index(['行业代码', '信号日期'])['评价终点日期']
    完整 = 评价[评价['观察期'] == 20].set_index(['行业代码', '信号日期'])['二十日观察完整']
    assert len(收宽) == 91 and set([1, 3, 5, 10, 20]).issubset(收宽.columns)

    速度矩阵 = {}
    持续矩阵 = {}
    for n in 阶段_窗口:
        速度矩阵[n], 持续矩阵[n] = 阶段_构造速度矩阵(排名, n)

    行 = []
    for r in 冻结.itertuples(index=False):
        i, t = int(r.行业索引), int(r.日期索引)
        assert 日期[t] == r.信号日期
        key = (r.行业代码, r.信号日期)
        for n in 阶段_窗口:
            路径 = 排名[i, t - n:t + 1]
            assert np.isfinite(路径).all()
            d = -np.diff(路径)
            D, A, Q = d.sum(), np.abs(d).sum(), (d * d).sum()
            V = D / n
            P = 100 * D * A / (n * Q) if Q else 0.0
            np.testing.assert_allclose([V, P], [速度矩阵[n][i, t], 持续矩阵[n][i, t]], atol=1e-12)
            历 = np.abs(速度矩阵[n][i, max(0, t - 252):t])
            历 = 历[np.isfinite(历)]
            q值 = {f'H{q}': np.quantile(历, q / 100) if len(历) >= 200 else np.nan for q in 阶段_分位}
            记录 = {
                '行业代码': r.行业代码,
                '行业名称': r.行业名称,
                '行业索引': i,
                '日期索引': t,
                '信号日期': r.信号日期,
                '模拟入场日期': r.模拟入场日期,
                '评价终点20': str(终点.loc[key]),
                '二十日观察完整': bool(完整.loc[key]),
                '窗口': n,
                '排名路径': '→'.join(str(int(x)) if float(x).is_integer() else str(float(x)) for x in 路径),
                阶段_前缀 + '日均改善速度': V,
                阶段_前缀 + '持续性分数': P,
                **q值,
            }
            for h in [1, 3, 5, 10, 20]:
                记录[f'收益{h}'] = float(收宽.loc[key, h])
            行.append(记录)
    表 = pd.DataFrame(行)
    assert len(表) == 364 and 表[['行业代码', '信号日期']].drop_duplicates().shape[0] == 91
    表['持续性区间'] = np.select(
        [表[阶段_前缀 + '持续性分数'] <= 0, 表[阶段_前缀 + '持续性分数'] < 25,
         表[阶段_前缀 + '持续性分数'] < 50, 表[阶段_前缀 + '持续性分数'] < 75],
        [0, 1, 2, 3], default=4,
    )
    表['历史速度区间'] = -1
    表['绝对速度区间'] = -1
    for k, r in 表.iterrows():
        v = r[阶段_前缀 + '日均改善速度']
        if v <= 0:
            continue
        表.at[k, '绝对速度区间'] = np.searchsorted([1, 2, 3, 4], v, side='left')
        if pd.notna(r.H50):
            表.at[k, '历史速度区间'] = np.searchsorted([r.H50, r.H70, r.H80, r.H90, r.H95], v, side='left')
    return 表, 日期


def 阶段_运行V16(表):
    选, 发现表 = 阶段_选择(阶段_范围(表, '发现2014—2017'))
    阶段_保存('发现期候选锁定_V18.json', {
        '选择': 选,
        '仅使用20日终点早于': '2018-01-01',
        '用户目标': 'max(5/10/20日胜率)>60%，10/20日均值均>1%',
        '候选总数': 20,
        '状态': '发现达标候选已锁定' if 选 else '发现期无合格候选',
        '发现期比较': 发现表.to_dict('records'),
    })
    比较, 格子, 单维 = [], [], []
    for 段 in [*阶段_区间, *map(str, range(2015, 2023))]:
        基 = 阶段_范围(表, 段)
        比较.append({'区间': 段, '窗口': 0, '候选': '冻结V10', '机制': '冻结V10', **阶段_统计(基[基['窗口'] == 3])})
        for r in 阶段_候选比较(基).to_dict('records'):
            比较.append({'区间': 段, **r})
        if 段 not in 阶段_区间:
            continue
        for n in 阶段_窗口:
            子 = 基[基['窗口'] == n]
            for 轴, 列, 数 in [('历史速度分带', '历史速度区间', 6), ('绝对速度分带', '绝对速度区间', 5)]:
                for p in range(1, 5):
                    for v in range(数):
                        分 = 子[(子['持续性区间'] == p) & (子[列] == v)]
                        格子.append({'区间': 段, '窗口': n, '坐标': 轴, '持续性区间': p, '速度区间': v,
                                     'V最小': 分[阶段_前缀 + '日均改善速度'].min(),
                                     'V最大': 分[阶段_前缀 + '日均改善速度'].max(), **阶段_统计(分)})
            for 列 in ['持续性区间', '历史速度区间', '绝对速度区间']:
                for 值, 分 in 子.groupby(列):
                    单维.append({'区间': 段, '窗口': n, '分类': 列, '组': int(值), **阶段_统计(分)})
    比较表 = pd.DataFrame(比较)
    比较表.to_csv(阶段_输出 / '有限候选与时间分段_V18.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(格子).to_csv(阶段_输出 / '联合范围统计_V18.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(单维).to_csv(阶段_输出 / '单维范围统计_V18.csv', index=False, encoding='utf-8-sig')
    表.to_csv(阶段_输出 / '全部买点联合区域明细_V18.csv.gz', index=False, compression='gzip', encoding='utf-8-sig')

    通过, 审核 = [], []
    for 名 in 比较表['候选'].unique():
        if 名 == '冻结V10':
            continue
        s = 比较表[比较表['候选'] == 名].set_index('区间')
        检查 = {
            '全期40笔15行业': bool(s.loc['全期', '事件数'] >= 40 and s.loc['全期', '行业数'] >= 15),
            '发现15笔': bool(s.loc['发现2014—2017', '事件数'] >= 15),
            **{段 + '达标': bool(s.loc[段, '目标达标']) for 段 in ['发现2014—2017', '验证2018—2020', '复核2021—2022']},
        }
        审核.append({'候选': 名, '通过': all(检查.values()), **检查})
        if all(检查.values()):
            通过.append(名)
    通过 = sorted(通过, key=lambda m: (0 if m.endswith('日持续改善') else 1,
                                      -int(比较表[(比较表['候选'] == m) & (比较表['区间'] == '全期')]['事件数'].iloc[0])))
    阶段_保存('研究后综合观察候选_V18.json', {
        '性质': '冻结V10上的全历史探索诊断，不修改V10',
        '综合观察候选': 通过[0] if 通过 else None,
        '全部通过候选': 通过,
        '审核': 审核,
    })
    return 选, 比较表, 格子, 通过


def 阶段_秩相关(a, b):
    z = pd.concat([a, b], axis=1).dropna()
    return z.iloc[:, 0].rank().corr(z.iloc[:, 1].rank())


def 阶段_V17筛选(z, 层, 速度):
    p = z[阶段_前缀 + '持续性分数']
    v = z[阶段_前缀 + '日均改善速度']
    m = (v > 0) & z.H90.notna()
    if 层 == 'P25—50':
        m &= (p >= 25) & (p < 50)
    elif 层 == 'P50—75':
        m &= (p >= 50) & (p < 75)
    elif 层 == 'P≥50':
        m &= p >= 50
    if 速度 == '中段':
        m &= (v > z.H50) & (v <= z.H90)
    elif 速度 == '高速':
        m &= v > z.H90
    elif 速度 == '非常高速':
        m &= v > z.H95
    return m.to_numpy()


def 阶段_共同(z):
    ok = z.groupby('事件').H90.apply(lambda s: len(s) == 4 and s.notna().all())
    return z[z['事件'].isin(ok.index[ok])].copy()


def 阶段_区间记录(差, 点, 信息):
    a = 差[np.isfinite(差)]
    qs = np.quantile(a, [.025, .975]) if len(a) else [np.nan, np.nan]
    return {**信息, '点估计差': 点, '下界95%': qs[0], '上界95%': qs[1],
            '重抽为负比例': np.mean(a < 0) if len(a) else np.nan, '有效次数': len(a)}


def 阶段_运行V17(表, 日期):
    表 = 表.copy()
    表['事件'] = 表['行业代码'] + '|' + 表['信号日期']
    层列表 = ['全部正改善', 'P25—50', 'P50—75', 'P≥50']
    统计, 分布, 相关, 迁移, 分段差, 区间, 交互, 稳定, 年等权 = [], [], [], [], [], [], [], [], []
    权重缓存 = {}

    def 权重(z, 段, 长):
        if (段, 长) in 权重缓存:
            return 权重缓存[(段, 长)]
        lo, hi = 阶段_区间[段]
        dates = 日期[(日期 >= lo) & (日期 < hi)]
        rng = np.random.default_rng(39)
        years = np.asarray([d[:4] for d in dates])
        parts = []
        for y in np.unique(years):
            ix = np.flatnonzero(years == y)
            block = min(长, len(ix))
            start = rng.integers(0, len(ix) - block + 1, size=(2000, int(np.ceil(len(ix) / block))))
            parts.append(ix[(start[..., None] + np.arange(block)).reshape(2000, -1)[:, :len(ix)]])
        draws = np.concatenate(parts, axis=1)
        weights = np.zeros((2000, len(dates)), dtype=np.int16)
        np.add.at(weights, (np.arange(2000)[:, None], draws), 1)
        权重缓存[(段, 长)] = weights[:, pd.Index(dates).get_indexer(z['信号日期'])]
        return 权重缓存[(段, 长)]

    for 段 in 阶段_区间:
        原 = 阶段_范围(表, 段)
        共同 = 阶段_共同(原)
        for 口径, z in [('各窗有效', 原), ('四窗共同', 共同)]:
            for n, 子 in z.groupby('窗口'):
                p = 子[阶段_前缀 + '持续性分数']
                v = 子[阶段_前缀 + '日均改善速度']
                分布.append({'区间': 段, '口径': 口径, '窗口': n, '总笔数': len(子), 'H缺失': 子.H90.isna().sum(),
                             'P中位': p.median(), 'V中位': v.median(), 'H90中位': 子.H90.median(),
                             'P≥50': (p >= 50).sum(), 'V大于H90': ((v > 0) & (v > 子.H90)).sum(),
                             'P与V相关': 阶段_秩相关(p, v), 'P与H90相关': 阶段_秩相关(p, 子.H90)})
                for 层 in 层列表:
                    for 速度 in ['中段', '高速', '非常高速']:
                        组 = 子[阶段_V17筛选(子, 层, 速度)]
                        统计.append({'区间': 段, '口径': 口径, '窗口': n, 'P分层': 层, '速度': 速度, **阶段_统计(组)})
        z3 = 共同[共同['窗口'] == 3].sort_values('事件').reset_index(drop=True)
        for n in [4, 5, 6]:
            zn = 共同[共同['窗口'] == n].sort_values('事件').reset_index(drop=True)
            assert z3['事件'].equals(zn['事件'])
            for col in [阶段_前缀 + '持续性分数', 阶段_前缀 + '日均改善速度', 'H90']:
                相关.append({'区间': 段, '窗口': n, '变量': col, '相对3日秩相关': 阶段_秩相关(z3[col], zn[col]),
                             '上升比例': (zn[col] > z3[col]).mean(), '下降比例': (zn[col] < z3[col]).mean()})
            for i, r in z3.iterrows():
                rr = zn.iloc[i]
                迁移.append({'区间': 段, '事件': r['事件'], '行业名称': r['行业名称'], '窗口': n,
                             '三日P': r[阶段_前缀 + '持续性分数'], '长窗P': rr[阶段_前缀 + '持续性分数'],
                             '三日V': r[阶段_前缀 + '日均改善速度'], '长窗V': rr[阶段_前缀 + '日均改善速度'],
                             '三日H90': r.H90, '长窗H90': rr.H90,
                             '三日组': str(r['持续性区间']) + '/' + str(r['历史速度区间']),
                             '长窗组': str(rr['持续性区间']) + '/' + str(rr['历史速度区间']),
                             '三日路径': r['排名路径'], '长窗路径': rr['排名路径'],
                             '收益10': r['收益10'], '收益20': r['收益20']})
        组表 = {n: 共同[共同['窗口'] == n].sort_values('事件').reset_index(drop=True) for n in [3, 4, 5, 6]}
        for 层 in 层列表:
            for 快 in ['高速', '非常高速']:
                for n, z in 组表.items():
                    a = z[阶段_V17筛选(z, 层, 快)]
                    b = z[阶段_V17筛选(z, 层, '中段')]
                    for h in [5, 10, 20]:
                        分段差.append({'区间': 段, '窗口': n, 'P分层': 层, '高速定义': 快, '期限': h,
                                     '高速笔数': len(a), '中段笔数': len(b),
                                     '均收差': a[f'收益{h}'].mean() - b[f'收益{h}'].mean(),
                                     '胜率差': (a[f'收益{h}'] > 0).mean() - (b[f'收益{h}'] > 0).mean()})
                if 段 not in ['全期', '历史主评价2018—2022']:
                    continue
                for 长 in [20, 40]:
                    w = 权重(z3, 段, 长)
                    dif, point, sizes = {}, {}, {}
                    for n, z in 组表.items():
                        masks = [阶段_V17筛选(z, 层, x) for x in [快, '中段']]
                        sizes[n] = [int(m.sum()) for m in masks]
                        for h in [5, 10, 20]:
                            for metric in ['均收', '胜率']:
                                val = z[f'收益{h}'].to_numpy()
                                val = (val > 0).astype(float) if metric == '胜率' else val
                                arr, pt = [], []
                                for m in masks:
                                    den = w @ m.astype(float)
                                    with np.errstate(invalid='ignore', divide='ignore'):
                                        arr.append((w @ (val * m)) / den)
                                    pt.append(val[m].mean() if m.any() else np.nan)
                                key = (n, h, metric)
                                dif[key], point[key] = arr[0] - arr[1], pt[0] - pt[1]
                                区间.append(阶段_区间记录(dif[key], point[key], {
                                    '区间': 段, '窗口': n, 'P分层': 层, '高速定义': 快, '区块': 长,
                                    '期限': h, '指标': metric, '高速笔数': sizes[n][0], '中段笔数': sizes[n][1]}))
                    for n in [4, 5, 6]:
                        for h in [5, 10, 20]:
                            for metric in ['均收', '胜率']:
                                key, base = (n, h, metric), (3, h, metric)
                                交互.append(阶段_区间记录(dif[key] - dif[base], point[key] - point[base], {
                                    '区间': 段, '长窗': n, '短窗': 3, 'P分层': 层, '高速定义': 快,
                                    '区块': 长, '期限': h, '指标': metric, '最小单元笔数': min(sizes[n] + sizes[3])}))
        if 段 not in ['全期', '历史主评价2018—2022']:
            continue
        for 层 in ['P25—50', 'P50—75']:
            for n in [5, 6]:
                for h in [10, 20]:
                    for 列 in ['年份', '行业代码']:
                        删除值 = sorted(z3['信号日期'].str[:4].unique() if 列 == '年份' else z3['行业代码'].unique())
                        for drop in 删除值:
                            vals, ns = [], []
                            for nn in [3, n]:
                                z = 组表[nn]
                                keep = z['信号日期'].str[:4] != drop if 列 == '年份' else z['行业代码'] != drop
                                z = z[keep]
                                for speed in ['高速', '中段']:
                                    a = z[阶段_V17筛选(z, 层, speed)]
                                    vals.append(a[f'收益{h}'].mean())
                                    ns.append(len(a))
                            稳定.append({'区间': 段, '长窗': n, 'P分层': 层, '期限': h, '删除类别': 列, '删除': drop,
                                         '交互差': (vals[2] - vals[3]) - (vals[0] - vals[1]), '最小单元笔数': min(ns)})
                    arrays = []
                    for nn in [3, n]:
                        z = 组表[nn]
                        for speed in ['高速', '中段']:
                            a = z[阶段_V17筛选(z, 层, speed)].copy()
                            a['年份'] = a['信号日期'].str[:4]
                            arrays.append(a.groupby('年份')[f'收益{h}'].mean())
                    joined = pd.concat(arrays, axis=1).dropna()
                    年等权.append({'区间': 段, '长窗': n, 'P分层': 层, '期限': h, '共同年份数': len(joined),
                                   '共同年份': ','.join(joined.index),
                                   '年份等权交互差': ((joined.iloc[:, 2] - joined.iloc[:, 3]) - (joined.iloc[:, 0] - joined.iloc[:, 1])).mean()})
    for name, rows in [('窗口分布', 分布), ('分层速度收益', 统计), ('跨窗口相关', 相关), ('同买点迁移', 迁移),
                       ('高速相对中段分段差', 分段差), ('分组差不确定性', 区间), ('窗口交互不确定性', 交互),
                       ('删除年份行业交互', 稳定), ('共同年份等权交互', 年等权)]:
        pd.DataFrame(rows).to_csv(阶段_输出 / (name + '_V18.csv'), index=False, encoding='utf-8-sig')
    return pd.DataFrame(分布), pd.DataFrame(统计), pd.DataFrame(交互)


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    冻结前 = {'V10': 阶段_核验V10冻结(), 'V16V17': 阶段_核验V16V17冻结()}
    表, 日期 = 阶段_构造事件表()
    assert len(阶段_范围(表, '全期')) == 364
    选, 比较, _, 通过 = 阶段_运行V16(表)
    分布, 分层, 交互 = 阶段_运行V17(表, 日期)
    冻结后 = {'V10': 阶段_核验V10冻结(), 'V16V17': 阶段_核验V16V17冻结()}
    assert 冻结前 == 冻结后
    验收 = {
        '通过': True,
        '冻结V10买点': 91,
        '四窗口明细行': len(表),
        '四窗共同全期买点': len(阶段_共同(表.assign(事件=表['行业代码'] + '|' + 表['信号日期']))) // 4,
        'V16候选数': 20,
        'V17重抽次数': 2000,
        '同次重抽跨窗口日期权重相同': True,
        '数据库连接次数': 0,
        '发现期选择': 选,
        '全历史综合观察通过候选': 通过,
        '冻结前后核验相同': True,
        'V10冻结核验': 冻结后['V10'],
        'V16V17冻结核验': 冻结后['V16V17'],
        '协议SHA256': 阶段_文件摘要(阶段_协议),
        'V10冻结入场清单SHA256': 阶段_文件摘要(阶段_目录 / '入场验证结果_V10/冻结入场清单_V10.csv'),
    }
    阶段_保存('研究验收_V18.json', 验收)
    print(json.dumps(阶段_转换(验收), ensure_ascii=False))
    关键 = 比较[(比较['区间'].isin(['全期', '发现2014—2017', '验证2018—2020', '复核2021—2022', '历史主评价2018—2022']))
              & 比较['候选'].isin(['冻结V10', '3日持续改善', '3日高速持续改善'])]
    print(关键[['区间', '候选', '事件数', '行业数', '胜率5', '胜率10', '胜率20', '均值10', '均值20', '目标达标']].to_string(index=False))
    z = 分层[(分层['区间'] == '全期') & (分层['口径'] == '四窗共同')
           & (分层['P分层'].isin(['P25—50', 'P50—75', 'P≥50'])) & (分层['速度'].isin(['中段', '高速']))]
    print(z[['窗口', 'P分层', '速度', '事件数', '胜率10', '胜率20', '均值10', '均值20']].to_string(index=False))
    z = 交互[(交互['区间'] == '全期') & (交互['高速定义'] == '高速') & (交互['指标'] == '均收')
           & (交互['期限'].isin([10, 20])) & (交互['区块'] == 20)]
    print(z[['长窗', 'P分层', '期限', '最小单元笔数', '点估计差', '下界95%', '上界95%']].to_string(index=False))


if __name__ == '__main__':
    阶段_运行()
