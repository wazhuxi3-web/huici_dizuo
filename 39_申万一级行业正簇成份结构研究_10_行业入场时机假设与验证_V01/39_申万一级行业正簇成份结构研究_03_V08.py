"""以冻结V07为基线，仅将排名EMA20改善改为排名EMA60改善。"""
from pathlib import Path
import hashlib
import json
import runpy

import numpy as np
import pandas as pd


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V08'
阶段_规格 = '排名EMA60改善V08入场规则'
阶段_前缀 = '行业入场研究'


def 阶段_价格EMA(价格, 周期):
    结果 = np.full_like(价格, np.nan)
    成熟 = np.zeros_like(价格, dtype=bool)
    系数 = 2 / (周期 + 1)
    for i in range(len(价格)):
        前值 = np.nan
        连续有效数 = 0
        for t, 值 in enumerate(价格[i]):
            if np.isfinite(值) and 值 > 0:
                前值 = 值 if not np.isfinite(前值) else 系数 * 值 + (1 - 系数) * 前值
                连续有效数 += 1
                结果[i, t] = 前值
                成熟[i, t] = 连续有效数 >= 周期
            else:
                前值 = np.nan
                连续有效数 = 0
    return 结果, 成熟


def 阶段_主评价汇总(评价模块, 表, 版本):
    汇总 = []
    可用 = 表[表['主评价保留'] & 表['二十日观察完整']]
    for (期限, 费用), 组 in 可用.groupby(['观察期', '每边费用']):
        for 区间 in ['2014—2017', '2018—2022', *map(str, range(2014, 2023))]:
            if 区间 == '2014—2017':
                子表 = 组[(组['信号日期'] < '2018-01-01') & (组['评价终点日期'] < '2018-01-01')]
            elif 区间 == '2018—2022':
                子表 = 组[组['信号日期'] >= '2018-01-01']
            else:
                子表 = 组[组['信号日期'].str.startswith(区间)]
            汇总.append(评价模块['阶段_汇总'](子表, {
                '版本': 版本, '观察期': 期限, '每边费用': 费用, '时间区间': 区间
            }))
    return pd.DataFrame(汇总)


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_公式与验证协议_V08.md'
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = 元['日期']
    行业 = 元['行业']
    代码 = [项['行业代码'] for 项 in 行业]
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz', allow_pickle=False) as 文件:
        输入 = {名: 文件[名] for 名 in 文件.files}
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][代码值]['OHLC'] for 代码值 in 代码], dtype=float)
    收盘 = 行情[:, :, 3]

    排名名 = '官方行业二十日累计涨幅行业排名'
    排名 = 输入['既有/' + 排名名]
    前排名 = 准备['阶段_滞后'](排名)
    排名完整 = np.isfinite(排名).all(axis=0) & np.isfinite(前排名).all(axis=0)
    排名进入 = (前排名 > 15) & (排名 >= 7) & (排名 <= 15) & 排名完整
    排名EMA = pd.DataFrame(排名.T).ewm(span=60, adjust=False).mean().to_numpy().T
    前排名EMA = 准备['阶段_滞后'](排名EMA)
    排名图面斜率 = 前排名EMA - 排名EMA
    排名改善 = np.isfinite(排名图面斜率) & (排名图面斜率 > 0)

    动量 = 输入['既有/官方行业二十五日对数价格回归动量分数']
    动量变化 = 动量 - 准备['阶段_滞后'](动量)
    动量合格 = np.isfinite(动量变化) & (动量变化 >= 0) & (动量变化 <= 3)

    质量 = 输入['既有/官方行业二十四交易日风险调整趋势质量分数']
    质量P90 = 准备['阶段_历史分位'](质量, .9)
    质量分位合格 = np.isfinite(质量) & np.isfinite(质量P90) & (质量 <= 质量P90)

    参照索引 = np.full(质量.shape, -1, dtype=int)
    参照存在 = np.zeros(质量.shape, dtype=bool)
    历史窗口完整 = np.zeros(质量.shape, dtype=bool)
    正向关系 = np.zeros(质量.shape, dtype=bool)
    参照质量 = np.full_like(质量, np.nan)
    参照收盘 = np.full_like(收盘, np.nan)
    关系乘积 = np.full_like(质量, np.nan)
    for i in range(len(代码)):
        for t in range(30, len(日期)):
            窗口质量 = 质量[i, t-30:t]
            窗口收盘 = 收盘[i, t-30:t]
            完整 = np.isfinite(窗口质量).all() and np.isfinite(窗口收盘).all() and np.isfinite(质量[i, t]) and np.isfinite(收盘[i, t])
            历史窗口完整[i, t] = 完整
            if not 完整:
                continue
            符合 = np.flatnonzero(窗口质量 > 10)
            if not len(符合):
                正向关系[i, t] = True
                continue
            k = int(t - 30 + 符合[-1])
            参照索引[i, t] = k
            参照存在[i, t] = True
            参照质量[i, t] = 质量[i, k]
            参照收盘[i, t] = 收盘[i, k]
            关系乘积[i, t] = (质量[i, t] - 质量[i, k]) * (收盘[i, t] - 收盘[i, k])
            正向关系[i, t] = 关系乘积[i, t] > 0
    历史关系合格 = 历史窗口完整 & 正向关系

    价格EMA60, EMA60成熟 = 阶段_价格EMA(收盘, 60)
    价格EMA60变化 = 价格EMA60 - 准备['阶段_滞后'](价格EMA60)
    EMA60上升 = EMA60成熟 & np.isfinite(价格EMA60变化) & (价格EMA60变化 > 0)
    当日不低于 = EMA60成熟 & np.isfinite(收盘) & np.isfinite(价格EMA60) & (收盘 >= 价格EMA60)
    连续三日不低于 = 当日不低于 & np.roll(当日不低于, 1, axis=1) & np.roll(当日不低于, 2, axis=1)
    连续三日不低于[:, :2] = False

    原始 = 排名进入 & 排名改善 & 动量合格 & 质量分位合格 & 历史关系合格 & EMA60上升 & 连续三日不低于
    保留 = 准备['阶段_去重'](原始)
    for i in range(len(代码)):
        assert np.all(np.diff(np.flatnonzero(保留[i])) > 20)

    特征 = {
        '行业入场研究二十日累计涨幅排名进入较强区域条件': 排名进入,
        '官方行业二十日累计涨幅行业排名六十日指数平滑趋势值': 排名EMA,
        '行业入场研究排名六十日指数平滑图面方向斜率': 排名图面斜率,
        '行业入场研究二十五日回归动量原始日变化': 动量变化,
        '行业入场研究二十五日回归动量零至三条件': 动量合格,
        '官方行业二十四交易日风险调整趋势质量分数': 质量,
        '行业入场研究二十四日质量分历史第九十百分位值': 质量P90,
        '行业入场研究最近历史高质量参照日期索引': 参照索引,
        '行业入场研究最近历史高质量参照存在条件': 参照存在,
        '行业入场研究历史三十日窗口完整条件': 历史窗口完整,
        '行业入场研究最近历史高质量参照质量分': 参照质量,
        '行业入场研究最近历史高质量参照收盘价': 参照收盘,
        '行业入场研究质量价格关系乘积': 关系乘积,
        '行业入场研究最近历史高质量价格正向关系条件': 历史关系合格,
        '官方行业价格六十日指数移动平均值': 价格EMA60,
        '官方行业价格六十日指数移动平均值日变化': 价格EMA60变化,
        '行业入场研究连续三日不低于价格六十日指数均线条件': 连续三日不低于,
        '规格/' + 阶段_规格 + '/原始': 原始,
        '规格/' + 阶段_规格 + '/保留': 保留,
    }
    with np.load(阶段_目录 / '入场验证结果_V07b/入场特征与事件_V07.npz', allow_pickle=False) as 文件:
        V07特征 = {名: 文件[名] for 名 in 文件.files}
    固定条件 = [
        '行业入场研究二十日累计涨幅排名进入较强区域条件',
        '行业入场研究二十五日回归动量原始日变化',
        '行业入场研究二十五日回归动量零至三条件',
        '行业入场研究二十四日质量分历史第九十百分位值',
        '行业入场研究最近历史高质量参照日期索引',
        '行业入场研究最近历史高质量价格正向关系条件',
        '官方行业价格六十日指数移动平均值',
        '官方行业价格六十日指数移动平均值日变化',
        '行业入场研究连续三日不低于价格六十日指数均线条件',
    ]
    for 名 in 固定条件:
        np.testing.assert_equal(特征[名], V07特征[名])
    np.savez_compressed(阶段_输出 / '入场特征与事件_V08.npz', **特征)

    信号 = []
    for i, t in zip(*np.where(原始)):
        k = int(参照索引[i, t])
        行 = {
            '规格': 阶段_规格, '行业代码': 代码[i], '行业名称': 行业[i]['行业名称'],
            '行业索引': int(i), '日期索引': int(t), '信号日期': 日期[t],
            '主评价保留': bool(保留[i, t]), '二十日观察完整': bool(t + 20 < len(日期)),
            排名名: float(排名[i, t]), '前一交易日' + 排名名: float(排名[i, t-1]),
            '官方行业二十日累计涨幅行业排名六十日指数平滑趋势值': float(排名EMA[i, t]),
            '前一交易日官方行业二十日累计涨幅行业排名六十日指数平滑趋势值': float(排名EMA[i, t-1]),
            '行业入场研究排名六十日指数平滑图面方向斜率': float(排名图面斜率[i, t]),
            '行业入场研究二十五日回归动量原始日变化': float(动量变化[i, t]),
            '官方行业二十四交易日风险调整趋势质量分数': float(质量[i, t]),
            '行业入场研究二十四日质量分历史第九十百分位值': float(质量P90[i, t]),
            '行业入场研究最近历史高质量参照日期': 日期[k] if k >= 0 else '',
            '行业入场研究最近历史高质量参照质量分': float(参照质量[i, t]) if k >= 0 else np.nan,
            '行业入场研究最近历史高质量参照收盘价': float(参照收盘[i, t]) if k >= 0 else np.nan,
            '行业入场研究最近历史高质量参照存在条件': bool(参照存在[i, t]),
            '行业入场研究质量价格关系乘积': float(关系乘积[i, t]) if k >= 0 else np.nan,
            '行业入场研究最近历史高质量价格正向关系条件': bool(历史关系合格[i, t]),
            '信号日收盘价': float(收盘[i, t]),
            '官方行业价格六十日指数移动平均值': float(价格EMA60[i, t]),
            '官方行业价格六十日指数移动平均值日变化': float(价格EMA60变化[i, t]),
            '行业入场研究连续三日不低于价格六十日指数均线条件': bool(连续三日不低于[i, t]),
        }
        for 滞后 in [0, 1, 2]:
            行[f'前{滞后}日收盘价'] = float(收盘[i, t-滞后])
            行[f'前{滞后}日价格EMA60'] = float(价格EMA60[i, t-滞后])
        信号.append(行)
    信号表 = pd.DataFrame(信号)
    信号表.to_csv(阶段_输出 / '入场信号当时条件_V08.csv', index=False, encoding='utf-8-sig')

    标签 = 评价['阶段_标签'](行情)
    评价['阶段_匹配'].__globals__['阶段_代码'] = 代码
    事件 = []
    匹配记录 = []
    for 项 in 信号:
        i, t = 项['行业索引'], 项['日期索引']
        对照, 距离, _ = 评价['阶段_匹配'](输入, 25, 排名名, 原始, i, t)
        匹配记录.append({'行业代码': 代码[i], '信号日期': 日期[t], '对照行业代码': [代码[j] for j in 对照], '行业入场研究匹配距离': 距离})
        for h in [1, 3, 5, 10, 20]:
            for f in [0., .001]:
                行 = {**项, '观察期': h, '每边费用': f,
                      '模拟入场日期': 日期[t+1] if t+1 < len(日期) else '',
                      '评价终点日期': 日期[t+h] if t+h < len(日期) else '',
                      '对照个数': len(对照)}
                行.update({名: float(值[i, t]) for 名, 值 in 标签[h, f].items()})
                对照值 = 标签[h, f][阶段_前缀 + '观察期扣费收益率'][对照, t]
                对照均值 = float(np.mean(对照值)) if len(对照) >= 3 and np.isfinite(对照值).all() else np.nan
                行[阶段_前缀 + '匹配对照平均收益率'] = 对照均值
                行[阶段_前缀 + '相对匹配对照收益差'] = 行[阶段_前缀 + '观察期扣费收益率'] - 对照均值
                行[阶段_前缀 + '观察期正收益标记'] = float(行[阶段_前缀 + '观察期扣费收益率'] > 0) if np.isfinite(行[阶段_前缀 + '观察期扣费收益率']) else np.nan
                if t + h < len(日期):
                    期望 = 行情[i, t+h, 3] * (1-f) / (行情[i, t+1, 0] * (1+f)) - 1
                    assert np.isclose(行[阶段_前缀 + '观察期扣费收益率'], 期望)
                事件.append(行)
    事件表 = pd.DataFrame(事件)
    事件表.to_csv(阶段_输出 / '全部入场事件与评价_V08.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')
    (阶段_输出 / '匹配对照明细_V08.json').write_text(json.dumps(匹配记录, ensure_ascii=False, indent=2), encoding='utf-8')

    V07 = pd.read_csv(阶段_目录 / '入场验证结果_V07b/全部入场事件与评价_V07.csv.gz')
    汇总V07 = 阶段_主评价汇总(评价, V07, 'V07')
    汇总V08 = 阶段_主评价汇总(评价, 事件表, 'V08')
    比较 = pd.concat([汇总V07, 汇总V08], ignore_index=True)
    比较.to_csv(阶段_输出 / 'V07与V08同口径比较_V08.csv', index=False, encoding='utf-8-sig')

    主 = 汇总V08[(汇总V08['时间区间'] == '2018—2022') & (汇总V08['观察期'] == 10) & np.isclose(汇总V08['每边费用'], .001)]
    assert len(主) == 1
    V07主 = 汇总V07[(汇总V07['时间区间'] == '2018—2022') & (汇总V07['观察期'] == 10) & np.isclose(汇总V07['每边费用'], .001)]
    assert len(V07主) == 1
    V07键 = set(map(tuple, V07.loc[V07['主评价保留'].astype(bool), ['行业代码', '信号日期']].drop_duplicates().to_numpy()))
    V08键 = set(map(tuple, 信号表.loc[信号表['主评价保留'], ['行业代码', '信号日期']].to_numpy()))
    决策 = {
        '版本': 'V08', '规格': 阶段_规格,
        '事件数': int(保留.sum()), '原始信号数': int(原始.sum()),
        '主评价事件数': int(主.iloc[0][阶段_前缀 + '有效事件数']),
        '规则': '冻结V07仅将20日涨幅排名EMA20改善改为排名EMA60改善；20日涨幅排名仍由16—31进入7—15，其余条件及T+1开盘不变',
        '状态': '已完成回测，尚未冻结', '基线': '冻结V07b',
        '唯一变更核对': '除排名EMA20改善改为排名EMA60改善外，其余逐日条件与冻结V07完全相同',
        '与V07共同入场数': len(V07键 & V08键),
        'V08新增入场数': len(V08键 - V07键), 'V08减少入场数': len(V07键 - V08键),
        '主评价十日平均扣费收益率': float(主.iloc[0][阶段_前缀 + '平均扣费收益率']),
        '相对V07十日平均扣费收益率变化': float(主.iloc[0][阶段_前缀 + '平均扣费收益率'] - V07主.iloc[0][阶段_前缀 + '平均扣费收益率']),
        '协议SHA256': hashlib.sha256(协议.read_bytes()).hexdigest(), '数据库连接次数': 0,
    }
    (阶段_输出 / 'V08选择与验收.json').write_text(json.dumps(决策, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    清单 = 信号表[信号表['主评价保留']].copy()
    清单['模拟入场日期'] = [日期[int(t)+1] for t in 清单['日期索引']]
    清单 = 清单[['行业代码', '行业名称', '信号日期', '模拟入场日期', '行业索引', '日期索引']].sort_values(['信号日期', '行业代码'], kind='stable').reset_index(drop=True)
    清单.to_csv(阶段_输出 / '入场清单_V08.csv', index=False, encoding='utf-8-sig', lineterminator='\n')
    规范文本 = ''.join(f'{行.行业代码},{行.信号日期},{行.模拟入场日期}\n' for 行 in 清单.itertuples(index=False)).encode('utf-8')
    哈希 = hashlib.sha256(规范文本).hexdigest()
    (阶段_输出 / '入场清单核对_V08.json').write_text(json.dumps({
        '版本': 'V08', '状态': '候选，尚未冻结', '入场数': len(清单),
        '唯一键': ['行业代码', '信号日期'], '规范文本SHA256': 哈希, '数据库连接次数': 0
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(决策, ensure_ascii=False), flush=True)
    print(比较.loc[lambda x: (x['时间区间'] == '2018—2022') & (x['每边费用'] == .001), [
        '版本', '观察期', 阶段_前缀 + '有效事件数', 阶段_前缀 + '正收益事件比例',
        阶段_前缀 + '平均扣费收益率', 阶段_前缀 + '扣费收益率中位数', 阶段_前缀 + '平均相对匹配对照收益差'
    ]].to_string(index=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
