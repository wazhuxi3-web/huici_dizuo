"""把策略V11正式事件集整理为图形底座通用入场事件格式。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / '入场验证结果_策略V11三日高速持续改善'
V09目录 = 目录 / '入场验证结果_V09b'
规格 = '六十日涨幅排名三日高速持续改善V11入场规则'
前缀 = '行业入场研究'


def 汇总(表, 版本, 期限):
    收 = 表[前缀 + '观察期扣费收益率'].dropna()
    def 均(名):
        值 = 表[前缀 + 名]
        return float(值.mean()) if 值.notna().any() else np.nan
    return {
        '版本': 版本, '观察期': 期限, '每边费用': .001, '时间区间': '2018—2022',
        前缀 + '有效事件数': len(收), '覆盖行业数': int(表.loc[收.index, '行业代码'].nunique()),
        '覆盖年份数': int(表.loc[收.index, '信号日期'].str[:4].nunique()),
        '有效匹配事件数': int(表[前缀 + '相对匹配对照收益差'].notna().sum()),
        '不同信号日期数': int(表.loc[收.index, '信号日期'].nunique()),
        前缀 + '正收益事件比例': float((收 > 0).mean()),
        前缀 + '平均扣费收益率': float(收.mean()),
        前缀 + '扣费收益率中位数': float(收.median()),
        前缀 + '扣费收益率下尾分位': float(收.quantile(.05)),
        前缀 + '平均盈利幅度': float(收[收 > 0].mean()) if (收 > 0).any() else np.nan,
        前缀 + '平均亏损幅度': float(-收[收 < 0].mean()) if (收 < 0).any() else np.nan,
        前缀 + '平均不利幅度': 均('观察期最大不利幅度'),
        前缀 + '平均有利幅度': 均('观察期最大有利幅度'),
        前缀 + '平均相对同日行业收益差': 均('相对同日行业收益差'),
        前缀 + '平均相对匹配对照收益差': 均('相对匹配对照收益差'),
        前缀 + '日期等权平均扣费收益率': float(表.groupby('信号日期')[前缀 + '观察期扣费收益率'].mean().mean()),
    }


def 运行():
    元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    代码 = [x['行业代码'] for x in 元['行业']]
    with np.load(输出 / '策略V11原始与去重_V11.npz') as f:
        保留, V, P, H = f['V11保留'], f['三日日均改善速度V'], f['三日持续性分数P'], f['历史速度H90']
    身份 = {(代码[i], 日期[t]) for i, t in zip(*np.where(保留))}
    assert len(身份) == 61

    V09事件 = pd.read_csv(V09目录 / '全部入场事件与评价_V09.csv.gz')
    键 = pd.MultiIndex.from_frame(V09事件[['行业代码', '信号日期']])
    事件 = V09事件.loc[键.isin(身份)].copy()
    assert len(事件[['行业代码', '信号日期']].drop_duplicates()) == 61 and len(事件) == 610
    事件['规格'] = 规格
    事件['主评价保留'] = True
    事件.to_csv(输出 / '全部入场事件与评价_V11.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')

    条件 = pd.read_csv(V09目录 / '入场信号当时条件_V09.csv')
    键 = pd.MultiIndex.from_frame(条件[['行业代码', '信号日期']])
    条件 = 条件.loc[键.isin(身份)].copy()
    assert len(条件) == 61
    条件['规格'] = 规格
    条件['主评价保留'] = True
    索引 = {(代码[i], 日期[t]): (i, t) for i, t in zip(*np.where(保留))}
    条件['行业排名路径窗口三日日均改善速度'] = [V[索引[c, d]] for c, d in zip(条件['行业代码'], 条件['信号日期'])]
    条件['行业排名路径窗口三日持续性分数'] = [P[索引[c, d]] for c, d in zip(条件['行业代码'], 条件['信号日期'])]
    条件['行业排名路径窗口三日历史速度第九十百分位'] = [H[索引[c, d]] for c, d in zip(条件['行业代码'], 条件['信号日期'])]
    条件['行业排名路径窗口三日高速持续改善条件'] = True
    条件.to_csv(输出 / '入场信号当时条件_V11.csv', index=False, encoding='utf-8-sig')

    比较 = []
    for h in [1, 3, 5, 10, 20]:
        子 = 事件[(事件['观察期'] == h) & np.isclose(事件['每边费用'], .001)
                 & 事件['二十日观察完整'].astype(bool) & (事件['信号日期'] >= '2018-01-01')]
        比较.append(汇总(子, 'V11', h))
    pd.DataFrame(比较).to_csv(输出 / 'V09与V11同口径比较_V11.csv', index=False, encoding='utf-8-sig')

    主10 = 事件[(事件['观察期'] == 10) & np.isclose(事件['每边费用'], .001)
                & 事件['二十日观察完整'].astype(bool) & (事件['信号日期'] >= '2018-01-01')]
    决策 = {
        '版本': 'V11', '规格': 规格, '事件数': 61, '全期20日完整事件数': 59,
        '主评价10日有效事件数': len(主10), '状态': '回测候选，尚未冻结',
        '规则': '冻结V09全部条件，并要求60日涨幅排名的3日日均改善速度V>0、持续性P≥50且V>信号日前252日历史速度H90；重新执行20交易日去重',
        '执行': 'T日收盘形成信号，T+1开盘入场，每边10基点',
    }
    (输出 / 'V11回测结果.json').write_text(json.dumps(决策, ensure_ascii=False, indent=2), encoding='utf-8')
    验收 = {'通过': True, '底座事件行数': len(事件), '底座唯一事件数': 61,
            '底座条件行数': len(条件), '比较行数': len(比较), '主评价10日有效事件数': len(主10),
            '数据库连接次数': 0}
    (输出 / '底座数据准备验收_V11.json').write_text(json.dumps(验收, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({**决策, **验收}, ensure_ascii=False))


if __name__ == '__main__':
    运行()
