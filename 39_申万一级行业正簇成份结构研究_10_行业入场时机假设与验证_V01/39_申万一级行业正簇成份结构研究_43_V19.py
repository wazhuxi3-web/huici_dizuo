"""冻结V09仅删除连续三日收盘不低于价格EMA60条件的反事实对照。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / 'V09删除连续三日站线对照_V19'
阶段_输出.mkdir(exist_ok=True)
阶段_协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V09删除连续三日站线对照协议_V19.md'
阶段_前缀 = '行业入场研究'


def 阶段_摘要(路径):
    return hashlib.sha256(路径.read_bytes()).hexdigest()


def 阶段_V09指纹():
    文件 = [
        阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V09b.py',
        阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V09b.py',
        阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V09买入规则公式与验证协议.md',
    ]
    文件 += sorted((阶段_目录 / '入场验证结果_V09b').glob('*'))
    return {str(p.relative_to(阶段_目录)).replace('\\', '/'): 阶段_摘要(p) for p in 文件 if p.is_file()}


def 阶段_汇总(信号, 收益, 日期掩码):
    有效 = 信号 & 日期掩码[None, :] & np.isfinite(收益)
    值 = 收益[有效]
    行, 日 = np.where(有效)
    return {
        '事件数': len(值),
        '行业数': len(np.unique(行)),
        '信号日期数': len(np.unique(日)),
        '正收益比例': float((值 > 0).mean()) if len(值) else np.nan,
        '平均扣费收益率': float(值.mean()) if len(值) else np.nan,
        '扣费收益率中位数': float(np.median(值)) if len(值) else np.nan,
        '日期等权平均扣费收益率': float(pd.Series(值, index=日).groupby(level=0).mean().mean()) if len(值) else np.nan,
        '收益第五百分位': float(np.quantile(值, .05)) if len(值) else np.nan,
    }


def 阶段_区块重抽(日期, 区间掩码, 收益, 基线, 候选, 块长):
    日序 = np.flatnonzero(区间掩码)
    汇总 = []
    for 信号 in [基线, 候选]:
        有效 = 信号 & np.isfinite(收益)
        汇总.append((有效.sum(axis=0), np.where(有效, 收益, 0).sum(axis=0), (有效 & (收益 > 0)).sum(axis=0)))
    rng = np.random.default_rng(39)
    抽样 = []
    年份 = np.asarray([d[:4] for d in 日期])
    for 年 in np.unique(年份[日序]):
        ix = 日序[年份[日序] == 年]
        b = min(块长, len(ix))
        起 = rng.integers(0, len(ix) - b + 1, size=(2000, int(np.ceil(len(ix) / b))))
        抽样.append(ix[(起[..., None] + np.arange(b)).reshape(2000, -1)[:, :len(ix)]])
    抽样 = np.concatenate(抽样, axis=1)
    指标 = []
    for 数, 合, 赢 in 汇总:
        den = 数[抽样].sum(axis=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            指标.append((合[抽样].sum(axis=1) / den, 赢[抽样].sum(axis=1) / den))
    结果 = []
    for 名, 差 in [('平均扣费收益率差', 指标[1][0] - 指标[0][0]), ('胜率差', 指标[1][1] - 指标[0][1])]:
        差 = 差[np.isfinite(差)]
        下, 上 = np.quantile(差, [.025, .975])
        结果.append({'指标': 名, '块长': 块长, '点估计': np.nan, '下界95%': 下, '上界95%': 上,
                     '差值为正比例': float((差 > 0).mean()), '有效重抽数': len(差)})
    return 结果


def 阶段_运行():
    冻结前 = 阶段_V09指纹()
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    行业 = 元['行业']
    with np.load(阶段_目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        x = {k: f[k] for k in f.files}
    with np.load(阶段_目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        OHLC = f['OHLC']
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))

    排名进入 = x['行业入场研究六十日累计涨幅排名进入较强区域条件'].astype(bool)
    排名斜率 = x['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率']
    动量变化 = x['行业入场研究二十五日回归动量原始日变化']
    质量 = x['官方行业六十交易日风险调整趋势质量分数']
    质量P90 = x['行业入场研究六十日质量分历史第九十百分位值']
    质量关系 = x['行业入场研究六十日质量最近历史高质量价格正向关系条件'].astype(bool)
    价格EMA变化 = x['官方行业价格六十日指数移动平均值日变化']
    连续三日 = x['行业入场研究连续三日不低于价格六十日指数均线条件'].astype(bool)
    原V09原始 = x['规格/六十日排名与六十日质量V09入场规则/原始'].astype(bool)
    原V09保留 = x['规格/六十日排名与六十日质量V09入场规则/保留'].astype(bool)

    候选原始 = (
        排名进入
        & np.isfinite(排名斜率) & (排名斜率 > 0)
        & np.isfinite(动量变化) & (动量变化 >= 0) & (动量变化 <= 3)
        & np.isfinite(质量) & np.isfinite(质量P90) & (质量 <= 质量P90)
        & 质量关系
        & np.isfinite(价格EMA变化) & (价格EMA变化 > 0)
    )
    np.testing.assert_array_equal(原V09原始, 候选原始 & 连续三日)
    候选保留 = 准备['阶段_去重'](候选原始)
    for i in range(len(行业)):
        assert np.all(np.diff(np.flatnonzero(候选保留[i])) > 20)

    标签函数 = 评价['阶段_标签']
    标签函数.__globals__['阶段_费用'] = [.001]
    标签 = 标签函数(OHLC)
    # 与冻结V09正式比较完全一致：所有期限统一限定为20日标签完整，避免各期限换样本。
    二十日完整 = np.arange(len(日期)) + 20 < len(日期)
    区间 = {
        '全期2014—2022': (日期 >= '2014-01-01') & (日期 < '2023-01-01'),
        '主评价2018—2022': (日期 >= '2018-01-01') & (日期 < '2023-01-01'),
        '最近2021—2022': (日期 >= '2021-01-01') & (日期 < '2023-01-01'),
    }
    统计 = []
    for 名, 信号 in [('冻结V09', 原V09保留), ('删除连续三日站线', 候选保留)]:
        for h in [1, 3, 5, 10, 20]:
            收益 = 标签[h, .001][阶段_前缀 + '观察期扣费收益率']
            for 段, 掩码 in 区间.items():
                统计.append({'策略': 名, '区间': 段, '观察期': h, '每边费用': .001,
                             **阶段_汇总(信号, 收益, 掩码 & 二十日完整)})
    统计表 = pd.DataFrame(统计)
    统计表.to_csv(阶段_输出 / '同口径收益比较_V19.csv', index=False, encoding='utf-8-sig')

    集合 = []
    集合收益 = []
    for 段, 掩码 in 区间.items():
        掩码 = 掩码 & 二十日完整
        分类信号 = [('共同', 原V09保留 & 候选保留), ('候选新增', 候选保留 & ~原V09保留),
                    ('原V09被去重替换', 原V09保留 & ~候选保留)]
        for 类, 信号 in 分类信号:
            行, 日 = np.where(信号 & 掩码[None, :])
            集合.append({'区间': 段, '类别': 类, '事件数': len(日), '行业数': len(np.unique(行)), '日期数': len(np.unique(日))})
            for h in [5, 10, 20]:
                收益 = 标签[h, .001][阶段_前缀 + '观察期扣费收益率']
                集合收益.append({'区间': 段, '类别': 类, '观察期': h, **阶段_汇总(信号, 收益, 掩码)})
    pd.DataFrame(集合).to_csv(阶段_输出 / '去重事件集合变化_V19.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(集合收益).to_csv(阶段_输出 / '集合收益比较_V19.csv', index=False, encoding='utf-8-sig')

    年表 = []
    for 年 in range(2014, 2023):
        掩码 = (日期 >= f'{年}-01-01') & (日期 < f'{年+1}-01-01') & 二十日完整
        for 名, 信号 in [('冻结V09', 原V09保留), ('删除连续三日站线', 候选保留)]:
            for h in [5, 10, 20]:
                收益 = 标签[h, .001][阶段_前缀 + '观察期扣费收益率']
                年表.append({'年份': 年, '策略': 名, '观察期': h, **阶段_汇总(信号, 收益, 掩码)})
    pd.DataFrame(年表).to_csv(阶段_输出 / '逐年比较_V19.csv', index=False, encoding='utf-8-sig')

    区块 = []
    for 段, 掩码0 in 区间.items():
        for h in [5, 10, 20]:
            掩码 = 掩码0 & 二十日完整
            收益 = 标签[h, .001][阶段_前缀 + '观察期扣费收益率']
            b = 阶段_汇总(原V09保留, 收益, 掩码)
            c = 阶段_汇总(候选保留, 收益, 掩码)
            for 块长 in [20, 40]:
                for r in 阶段_区块重抽(日期, 掩码, 收益, 原V09保留, 候选保留, 块长):
                    r['点估计'] = (c['平均扣费收益率'] - b['平均扣费收益率']) if r['指标'] == '平均扣费收益率差' else (c['正收益比例'] - b['正收益比例'])
                    区块.append({'区间': 段, '观察期': h, **r})
    pd.DataFrame(区块).to_csv(阶段_输出 / '日期区块不确定性_V19.csv', index=False, encoding='utf-8-sig')

    信号明细 = []
    for 名, 信号 in [('冻结V09', 原V09保留), ('删除连续三日站线', 候选保留)]:
        for i, t in zip(*np.where(信号)):
            信号明细.append({'策略': 名, '行业代码': 行业[i]['行业代码'], '行业名称': 行业[i]['行业名称'],
                             '行业索引': i, '日期索引': t, '信号日期': 日期[t],
                             '模拟入场日期': 日期[t+1] if t + 1 < len(日期) else '',
                             '原V09连续三日站线条件': bool(连续三日[i, t]),
                             '原V09保留点': bool(原V09保留[i, t]), '候选保留点': bool(候选保留[i, t])})
    pd.DataFrame(信号明细).to_csv(阶段_输出 / '入场清单与集合身份_V19.csv', index=False, encoding='utf-8-sig')

    冻结后 = 阶段_V09指纹()
    assert 冻结前 == 冻结后
    验收 = {
        '通过': True,
        '冻结V09原始信号数': int(原V09原始.sum()),
        '候选原始信号数': int(候选原始.sum()),
        '删除条件新增原始信号数': int((候选原始 & ~原V09原始).sum()),
        '冻结V09去重信号数': int(原V09保留.sum()),
        '候选去重信号数': int(候选保留.sum()),
        '候选仅删除连续三日站线条件': True,
        'V09冻结资产运行前后未变': True,
        'V09冻结资产数': len(冻结前),
        '数据库连接次数': 0,
        '协议SHA256': 阶段_摘要(阶段_协议),
    }
    (阶段_输出 / '研究验收_V19.json').write_text(json.dumps(验收, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(验收, ensure_ascii=False))
    print(统计表[(统计表['区间'].isin(['全期2014—2022', '主评价2018—2022'])) & (统计表['观察期'].isin([5, 10, 20]))][
        ['策略', '区间', '观察期', '事件数', '行业数', '正收益比例', '平均扣费收益率', '扣费收益率中位数']].to_string(index=False))
    print(pd.DataFrame(集合).to_string(index=False))


if __name__ == '__main__':
    阶段_运行()
