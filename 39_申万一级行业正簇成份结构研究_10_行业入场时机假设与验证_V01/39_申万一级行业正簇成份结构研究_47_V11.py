"""策略V11：冻结V09原始信号增加V16的3日高速持续改善，再重新去重。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / '入场验证结果_策略V11三日高速持续改善'
输出.mkdir(exist_ok=True)
协议 = 目录 / '39_申万一级行业正簇成份结构研究_10_策略V11三日高速持续改善买入规则与验证协议.md'
前缀 = '行业入场研究'
路径前缀 = '行业排名路径窗口'


def 摘要(路径):
    return hashlib.sha256(路径.read_bytes()).hexdigest()


def V09指纹():
    文件 = [目录 / '39_申万一级行业正簇成份结构研究_03_V09b.py',
            目录 / '39_申万一级行业正簇成份结构研究_04_V09b.py',
            目录 / '39_申万一级行业正簇成份结构研究_10_V09买入规则公式与验证协议.md']
    文件 += sorted((目录 / '入场验证结果_V09b').glob('*'))
    return {str(p.relative_to(目录)).replace('\\', '/'): 摘要(p) for p in 文件 if p.is_file()}


def 汇总(信号, 收益, 日期掩码):
    有效 = 信号 & 日期掩码[None, :] & np.isfinite(收益)
    值 = 收益[有效]
    行, 日 = np.where(有效)
    return {
        '事件数': len(值), '行业数': len(np.unique(行)), '信号日期数': len(np.unique(日)),
        '正收益比例': float((值 > 0).mean()) if len(值) else np.nan,
        '平均扣费收益率': float(值.mean()) if len(值) else np.nan,
        '扣费收益率中位数': float(np.median(值)) if len(值) else np.nan,
        '日期等权平均扣费收益率': float(pd.Series(值, index=日).groupby(level=0).mean().mean()) if len(值) else np.nan,
        '收益第五百分位': float(np.quantile(值, .05)) if len(值) else np.nan,
    }


def 区块重抽(日期, 日期掩码, 收益, 基线, 候选, 块长):
    日序 = np.flatnonzero(日期掩码)
    年份 = np.asarray([d[:4] for d in 日期])
    rng = np.random.default_rng(47)
    抽样 = []
    for 年 in np.unique(年份[日序]):
        ix = 日序[年份[日序] == 年]
        b = min(块长, len(ix))
        起点 = rng.integers(0, len(ix) - b + 1, size=(2000, int(np.ceil(len(ix) / b))))
        抽样.append(ix[(起点[..., None] + np.arange(b)).reshape(2000, -1)[:, :len(ix)]])
    抽样 = np.concatenate(抽样, axis=1)
    指标 = []
    for 信号 in [基线, 候选]:
        有效 = 信号 & np.isfinite(收益)
        数 = 有效.sum(axis=0)
        合 = np.where(有效, 收益, 0).sum(axis=0)
        赢 = (有效 & (收益 > 0)).sum(axis=0)
        den = 数[抽样].sum(axis=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            指标.append((合[抽样].sum(axis=1) / den, 赢[抽样].sum(axis=1) / den))
    结果 = []
    for 名, 差 in [('平均扣费收益率差', 指标[1][0] - 指标[0][0]), ('胜率差', 指标[1][1] - 指标[0][1])]:
        差 = 差[np.isfinite(差)]
        结果.append({'指标': 名, '块长': 块长, '下界95%': float(np.quantile(差, .025)),
                     '上界95%': float(np.quantile(差, .975)), '差值为正比例': float((差 > 0).mean()),
                     '有效重抽数': len(差)})
    return 结果


def 运行():
    V09前 = V09指纹()
    冻结工具 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_40_V17.py'))
    V16前 = 冻结工具['阶段_核验']()
    assert V16前['冻结总指纹SHA256'] == '4d3588ab460fadc6c8e48f25ef6aaa874b9cd873657485e353f890baf7eff89d'
    元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    行业 = 元['行业']
    with np.load(目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        v09 = {k: f[k] for k in f.files}
    with np.load(目录 / '排名持续性研究结果_V14/持续性特征与事件_V14.npz') as f:
        路径 = {k: f[k] for k in f.files}
    with np.load(目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        排名, OHLC = f['排名'], f['OHLC']
    准备 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))

    V = 路径[f'3/{路径前缀}日均改善速度']
    P = 路径[f'3/{路径前缀}持续性分数']
    H90 = 路径[f'3/{路径前缀}历史速度第九十百分位']
    路径条件 = np.isfinite(V) & np.isfinite(P) & np.isfinite(H90) & (V > 0) & (P >= 50) & (V > H90)
    V09原始 = v09['规格/六十日排名与六十日质量V09入场规则/原始'].astype(bool)
    V09保留 = v09['规格/六十日排名与六十日质量V09入场规则/保留'].astype(bool)
    V11原始 = V09原始 & 路径条件
    V11保留 = 准备['阶段_去重'](V11原始)
    V16旧口径 = V09保留 & 路径条件
    for i in range(len(行业)):
        assert np.all(np.diff(np.flatnonzero(V11保留[i])) > 20)

    # 独立用排名路径重算信号日公式，并与冻结V14矩阵逐点相等。
    日变化 = np.full_like(排名, np.nan, dtype=float)
    日变化[:, 1:] = 排名[:, :-1] - 排名[:, 1:]
    d = np.full((*排名.shape, 3), np.nan)
    d[:, 3:, 0] = 日变化[:, 1:-2]
    d[:, 3:, 1] = 日变化[:, 2:-1]
    d[:, 3:, 2] = 日变化[:, 3:]
    完整 = np.isfinite(d).all(axis=-1)
    D, A, Q = d.sum(axis=-1), abs(d).sum(axis=-1), (d * d).sum(axis=-1)
    with np.errstate(divide='ignore', invalid='ignore'):
        V重算 = D / 3
        P重算 = np.where(Q > 0, 100 * D * A / (3 * Q), 0.)
    V重算[~完整] = np.nan
    P重算[~完整] = np.nan
    np.testing.assert_allclose(V重算, V, equal_nan=True, atol=1e-12)
    np.testing.assert_allclose(P重算, P, equal_nan=True, atol=1e-12)
    H重算 = pd.DataFrame(abs(V重算).T).shift(1).rolling(252, min_periods=200).quantile(.9).to_numpy().T
    np.testing.assert_allclose(H重算, H90, equal_nan=True, atol=1e-12)

    标签函数 = 评价['阶段_标签']
    标签函数.__globals__['阶段_费用'] = [.001]
    标签 = 标签函数(OHLC)
    二十日完整 = np.arange(len(日期)) + 20 < len(日期)
    区间 = {
        '全期2014—2022': (日期 >= '2014-01-01') & (日期 < '2023-01-01'),
        '历史主评价2018—2022': (日期 >= '2018-01-01') & (日期 < '2023-01-01'),
        '近期2021—2022': (日期 >= '2021-01-01') & (日期 < '2023-01-01'),
        '发现2014—2017': (日期 >= '2014-01-01') & (日期 < '2018-01-01'),
        '验证2018—2020': (日期 >= '2018-01-01') & (日期 < '2021-01-01'),
    }
    规格 = {'冻结V09': V09保留, '策略V11重新去重': V11保留, 'V16旧研究口径': V16旧口径}
    数量 = []
    for 名, 原始, 保留 in [('冻结V09', V09原始, V09保留), ('策略V11重新去重', V11原始, V11保留),
                         ('V16旧研究口径', V09原始 & 路径条件, V16旧口径)]:
        数量.append({'规格': 名, '原始信号数': int(原始.sum()), '去重信号数': int(保留.sum()),
                     '20日完整信号数': int((保留 & 二十日完整[None, :]).sum())})
    pd.DataFrame(数量).to_csv(输出 / '信号数量_V11.csv', index=False, encoding='utf-8-sig')

    统计 = []
    for 名, 信号 in 规格.items():
        for h in [1, 3, 5, 10, 20]:
            收益 = 标签[h, .001][前缀 + '观察期扣费收益率']
            for 段, 掩码 in 区间.items():
                统计.append({'策略': 名, '区间': 段, '观察期': h, '每边费用': .001,
                             **汇总(信号, 收益, 掩码 & 二十日完整)})
    统计表 = pd.DataFrame(统计)
    统计表.to_csv(输出 / '同口径收益比较_V11.csv', index=False, encoding='utf-8-sig')

    年表 = []
    for 年 in range(2014, 2023):
        掩码 = (日期 >= f'{年}-01-01') & (日期 < f'{年 + 1}-01-01') & 二十日完整
        for 名, 信号 in 规格.items():
            for h in [5, 10, 20]:
                收益 = 标签[h, .001][前缀 + '观察期扣费收益率']
                年表.append({'年份': 年, '策略': 名, '观察期': h, **汇总(信号, 收益, 掩码)})
    pd.DataFrame(年表).to_csv(输出 / '逐年比较_V11.csv', index=False, encoding='utf-8-sig')

    集合 = []
    for 类别, 信号 in [('共同', V11保留 & V16旧口径), ('V11重新去重新增', V11保留 & ~V16旧口径),
                       ('V16旧口径独有', V16旧口径 & ~V11保留)]:
        行号, 日号 = np.where(信号)
        集合.append({'类别': 类别, '事件数': len(日号), '行业数': len(np.unique(行号)), '日期数': len(np.unique(日号))})
    pd.DataFrame(集合).to_csv(输出 / '重新去重与V16旧口径集合差异_V11.csv', index=False, encoding='utf-8-sig')

    区块 = []
    主 = 区间['历史主评价2018—2022'] & 二十日完整
    for h in [5, 10, 20]:
        收益 = 标签[h, .001][前缀 + '观察期扣费收益率']
        b, c = 汇总(V09保留, 收益, 主), 汇总(V11保留, 收益, 主)
        for 块长 in [20, 40]:
            for r in 区块重抽(日期, 主, 收益, V09保留, V11保留, 块长):
                r['点估计'] = c['平均扣费收益率'] - b['平均扣费收益率'] if r['指标'] == '平均扣费收益率差' else c['正收益比例'] - b['正收益比例']
                区块.append({'区间': '历史主评价2018—2022', '观察期': h, **r})
    pd.DataFrame(区块).to_csv(输出 / '日期区块不确定性_V11.csv', index=False, encoding='utf-8-sig')

    明细 = []
    for 名, 信号 in 规格.items():
        for i, t in zip(*np.where(信号)):
            明细.append({'策略': 名, '行业代码': 行业[i]['行业代码'], '行业名称': 行业[i]['行业名称'],
                         '行业索引': i, '日期索引': t, '信号日期': 日期[t],
                         '模拟入场日期': 日期[t + 1] if t + 1 < len(日期) else '',
                         '3日日均改善速度V': V[i, t], '3日持续性分数P': P[i, t], '历史速度H90': H90[i, t],
                         'V大于H90': bool(V[i, t] > H90[i, t]), 'P不低于50': bool(P[i, t] >= 50)})
    pd.DataFrame(明细).to_csv(输出 / '入场清单与路径读数_V11.csv', index=False, encoding='utf-8-sig')
    np.savez_compressed(输出 / '策略V11原始与去重_V11.npz', V11原始=V11原始, V11保留=V11保留,
                        三日高速持续改善条件=路径条件, 三日日均改善速度V=V, 三日持续性分数P=P, 历史速度H90=H90)

    V09后 = V09指纹()
    V16后 = 冻结工具['阶段_核验']()
    assert V09前 == V09后 and V16前 == V16后
    验收 = {
        '通过': True, '版本': '策略V11', '基线': '冻结V09', '新增条件': 'V16三日高速持续改善',
        '公式': 'V>0且P>=50且V>H90', '公式逐点重算通过': True,
        'V09冻结资产运行前后未变': True, 'V09冻结资产数': len(V09前),
        'V16V17冻结总指纹': V16后['冻结总指纹SHA256'], '数据库连接次数': 0,
        '协议SHA256': 摘要(协议), '信号数量': 数量, '集合差异': 集合,
    }
    (输出 / '研究验收_V11.json').write_text(json.dumps(验收, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(验收, ensure_ascii=False))
    print(统计表[(统计表['区间'].isin(['全期2014—2022', '历史主评价2018—2022', '近期2021—2022'])) &
               (统计表['观察期'].isin([5, 10, 20]))][['策略', '区间', '观察期', '事件数', '正收益比例', '平均扣费收益率', '扣费收益率中位数']].to_string(index=False))


if __name__ == '__main__':
    运行()
