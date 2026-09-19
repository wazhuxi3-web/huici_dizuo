"""V15a：固定V09买点，对高速阈值H做P95—P70参数敏感性统计。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
原输出 = 目录 / '买点路径收益联合研究_V15'
输出 = 目录 / '买点路径收益联合研究_V15a'
前缀 = '行业排名路径窗口'
收益名 = '行业入场研究观察期扣费收益率'
分位列表 = [95, 90, 85, 80, 75, 70]
分类列表 = ['持续·非高速', '持续·高速', '低持续·非高速', '低持续·高速', '净退步或持平', '历史阈值缺失']


def 分类(速度, 持续性, 阈值):
    if not np.isfinite(阈值):
        return '历史阈值缺失'
    if 速度 <= 0:
        return '净退步或持平'
    if 持续性 >= 50:
        return '持续·高速' if 速度 > 阈值 else '持续·非高速'
    return '低持续·高速' if 速度 > 阈值 else '低持续·非高速'


def 统计(表):
    收益 = 表[收益名].dropna()
    return {
        '事件数': int(len(收益)),
        '行业数': int(表['行业代码'].nunique()),
        '胜率': float((收益 > 0).mean()) if len(收益) else np.nan,
        '平均扣费收益': float(收益.mean()) if len(收益) else np.nan,
        '中位扣费收益': float(收益.median()) if len(收益) else np.nan,
    }


def 样本区间(表, 区间):
    有效 = 表['二十日观察完整'].astype(bool)
    if 区间 == '主区间2018—2022':
        有效 &= 表['信号日期'].ge('2018-01-01')
    return 表[有效].copy()


def 运行():
    输出.mkdir(exist_ok=True)
    基表 = pd.read_csv(原输出 / 'V09全部买点指标与收益_V15.csv.gz')
    原交互 = json.loads((原输出 / '交互数据_V15.json').read_text(encoding='utf-8'))
    with np.load(目录 / '排名持续性研究结果_V14/持续性特征与事件_V14.npz') as 文件:
        速度矩阵 = {n: 文件[f'{n}/{前缀}日均改善速度'] for n in [3, 4, 5, 6]}

    唯一事件 = 基表[['行业代码', '信号日期', '行业索引', '日期索引', '窗口', 前缀+'持续性分数', 前缀+'日均改善速度']].drop_duplicates()
    阈值记录 = []
    for 行 in 唯一事件.itertuples(index=False):
        i, t, n = int(行.行业索引), int(行.日期索引), int(行.窗口)
        历史 = np.abs(速度矩阵[n][i, max(0, t-252):t])
        历史 = 历史[np.isfinite(历史)]
        for 分位 in 分位列表:
            阈值记录.append({
                '行业代码': 行.行业代码, '信号日期': 行.信号日期, '窗口': n, 'H分位': 分位,
                '历史速度阈值H': float(np.quantile(历史, 分位/100)) if len(历史) >= 200 else np.nan,
            })
    阈值表 = pd.DataFrame(阈值记录)
    扩展 = 基表.drop(columns=['联合分组'], errors='ignore').merge(阈值表, on=['行业代码', '信号日期', '窗口'], how='left')
    扩展['联合分组'] = [分类(v, p, q) for v, p, q in zip(扩展[前缀+'日均改善速度'], 扩展[前缀+'持续性分数'], 扩展['历史速度阈值H'])]
    扩展.to_csv(输出 / 'V09买点H分位敏感性明细_V15a.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')

    汇总 = []
    for 区间 in ['全期', '主区间2018—2022']:
        for 分位 in 分位列表:
            分位表 = 样本区间(扩展[扩展['H分位'] == 分位], 区间)
            for (窗口, 观察期), 子表 in 分位表.groupby(['窗口', '观察期']):
                for 组别 in ['全部买点', *分类列表]:
                    组表 = 子表 if 组别 == '全部买点' else 子表[子表['联合分组'] == 组别]
                    汇总.append({'区间': 区间, 'H分位': 分位, '窗口': int(窗口), '观察期': int(观察期), '联合分组': 组别, **统计(组表)})
    汇总表 = pd.DataFrame(汇总)
    汇总表.to_csv(输出 / 'H分位联合分组收益_V15a.csv', index=False, encoding='utf-8-sig')

    # P90必须完整复现V15原统计，证明本轮只扩展H参数。
    原汇总 = pd.read_csv(原输出 / '联合分组收益_V15.csv')
    原汇总 = 原汇总[原汇总['区间'].isin(['全期', '主区间2018—2022'])]
    新90 = 汇总表[汇总表['H分位'] == 90]
    键 = ['区间', '窗口', '观察期', '联合分组']
    对账 = 原汇总.merge(新90, on=键, suffixes=('_原', '_新'))
    assert len(对账) == len(原汇总)
    for 列 in ['事件数', '行业数', '胜率', '平均扣费收益', '中位扣费收益']:
        np.testing.assert_allclose(对账[列+'_原'], 对账[列+'_新'], equal_nan=True, atol=1e-12)

    # 给每个买点补齐六种H，明细区随选择同步解释分类。
    映射 = {(r.行业代码, r.信号日期, int(r.窗口), int(r.H分位)): r.历史速度阈值H for r in 阈值表.itertuples(index=False)}
    for 事件 in 原交互['events']:
        事件['qs'] = {}
        for 分位 in 分位列表:
            事件['qs'][str(分位)] = [
                (None if pd.isna(值 := 映射[(事件['code'], 事件['date'], n, 分位)]) else round(float(值), 5))
                for n in [3, 4, 5, 6]
            ]
        事件.pop('q', None)
        事件.pop('group', None)
    原交互['h_quantiles'] = 分位列表
    原交互['stats'] = [
        {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in 行.items()}
        for 行 in 汇总
    ]
    原交互['groups'] = 分类列表
    (输出 / '交互数据_V15a.json').write_text(json.dumps(原交互, ensure_ascii=False, separators=(',', ':'), allow_nan=False), encoding='utf-8')

    验收 = {
        '通过': True, '固定V09买点': len(原交互['events']), 'H分位': 分位列表,
        '历史窗口': 252, '最少有效值': 200, '持续性分界': 50,
        'P90与V15逐格一致': True, '数据库连接': 0,
    }
    (输出 / '研究验收_V15a.json').write_text(json.dumps(验收, ensure_ascii=False, indent=2), encoding='utf-8')
    print(汇总表[(汇总表['区间'] == '全期') & (汇总表['观察期'] == 10) & (汇总表['联合分组'] != '全部买点')].to_string(index=False))


if __name__ == '__main__':
    运行()
