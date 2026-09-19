"""冻结V10基础上，重算删除两项过滤规则的三个V11候选。"""
from pathlib import Path
import hashlib
import json
import runpy

import numpy as np
import pandas as pd


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V11'
阶段_前缀 = '行业入场研究'
阶段_排名名 = '官方行业六十日对数价格回归动量行业排名'
阶段_规格 = [
    '冻结V10基线',
    'V11删除动量日变化限制',
    'V11删除连续三日站线限制',
    'V11同时删除两项限制',
]


def 阶段_文件哈希(路径):
    return hashlib.sha256(Path(路径).read_bytes()).hexdigest()


def 阶段_核对V10冻结资产():
    清单路径 = 阶段_目录 / '入场验证结果_V10/V10冻结资产清单.json'
    登记 = json.loads(清单路径.read_text(encoding='utf-8'))
    for 相对路径, 期望 in 登记['资产SHA256'].items():
        assert 阶段_文件哈希(阶段_目录 / 相对路径) == 期望, f'冻结V10资产发生变化：{相对路径}'
    return 阶段_文件哈希(清单路径)


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    V10冻结清单哈希 = 阶段_核对V10冻结资产()
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))
    V07模块 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V07b.py'))
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期, 行业 = 元['日期'], 元['行业']
    代码 = [项['行业代码'] for 项 in 行业]
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz', allow_pickle=False) as 文件:
        输入 = {名: 文件[名] for 名 in 文件.files}
    with np.load(阶段_目录 / '入场验证结果_V10/入场特征与事件_V10.npz', allow_pickle=False) as 文件:
        V10特征 = {名: 文件[名] for 名 in 文件.files}
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][代码值]['OHLC'] for 代码值 in 代码], dtype=float)

    排名进入 = V10特征['行业入场研究六十日回归动量排名进入较强区域条件'].astype(bool)
    排名改善 = V10特征['行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'] > 0
    动量合格 = V10特征['行业入场研究二十五日回归动量零至三条件'].astype(bool)
    质量合格 = (V10特征['官方行业二十四交易日风险调整趋势质量分数']
            <= V10特征['行业入场研究二十四日质量分历史第九十百分位值'])
    关系合格 = V10特征['行业入场研究二十四日质量最近历史高质量价格正向关系条件'].astype(bool)
    EMA60上升 = V10特征['官方行业价格六十日指数移动平均值日变化'] > 0
    连续三日站线 = V10特征['行业入场研究连续三日不低于价格六十日指数均线条件'].astype(bool)

    共同基线 = 排名进入 & 排名改善 & 质量合格 & 关系合格 & EMA60上升
    原始 = {
        '冻结V10基线': 共同基线 & 动量合格 & 连续三日站线,
        'V11删除动量日变化限制': 共同基线 & 连续三日站线,
        'V11删除连续三日站线限制': 共同基线 & 动量合格,
        'V11同时删除两项限制': 共同基线,
    }
    保留 = {名: 准备['阶段_去重'](值) for 名, 值 in 原始.items()}
    V10原始 = V10特征['规格/六十日回归动量排名与二十四日质量V10入场规则/原始'].astype(bool)
    V10保留 = V10特征['规格/六十日回归动量排名与二十四日质量V10入场规则/保留'].astype(bool)
    assert np.array_equal(原始['冻结V10基线'], V10原始)
    assert np.array_equal(保留['冻结V10基线'], V10保留)
    for 值 in 保留.values():
        for i in range(len(代码)):
            assert np.all(np.diff(np.flatnonzero(值[i])) > 20)
    np.savez_compressed(阶段_输出 / '候选原始与去重_V11.npz',
        **{f'原始/{名}': 值 for 名, 值 in 原始.items()}, **{f'保留/{名}': 值 for 名, 值 in 保留.items()})

    排名 = 输入['既有/' + 阶段_排名名]
    动量变化 = V10特征['行业入场研究二十五日回归动量原始日变化']
    标签 = 评价['阶段_标签'](行情)
    评价['阶段_匹配'].__globals__['阶段_代码'] = 代码
    信号, 事件, 匹配 = [], [], []
    for 规格 in 阶段_规格:
        for i, t in zip(*np.where(原始[规格])):
            项 = {
                '规格': 规格, '行业代码': 代码[i], '行业名称': 行业[i]['行业名称'],
                '行业索引': int(i), '日期索引': int(t), '信号日期': 日期[t],
                '主评价保留': bool(保留[规格][i, t]), '二十日观察完整': bool(t + 20 < len(日期)),
                阶段_排名名: float(排名[i, t]), '前一交易日' + 阶段_排名名: float(排名[i, t-1]),
                '行业入场研究二十五日回归动量原始日变化': float(动量变化[i, t]),
                '行业入场研究二十五日回归动量零至三条件': bool(动量合格[i, t]),
                '行业入场研究连续三日不低于价格六十日指数均线条件': bool(连续三日站线[i, t]),
                '模拟入场日期': 日期[t+1] if t+1 < len(日期) else '',
            }
            信号.append(项)
            对照, 距离, _ = 评价['阶段_匹配'](输入, 60, 阶段_排名名, 原始[规格], i, t)
            匹配.append({'规格': 规格, '行业代码': 代码[i], '信号日期': 日期[t],
                '对照行业代码': [代码[j] for j in 对照], '行业入场研究匹配距离': 距离})
            for 期限 in [1, 3, 5, 10, 20]:
                for 费用 in [0., .001]:
                    行 = {**项, '观察期': 期限, '每边费用': 费用,
                        '评价终点日期': 日期[t+期限] if t+期限 < len(日期) else '', '对照个数': len(对照)}
                    行.update({名: float(值[i, t]) for 名, 值 in 标签[期限, 费用].items()})
                    对照值 = 标签[期限, 费用][阶段_前缀 + '观察期扣费收益率'][对照, t]
                    对照均值 = float(np.mean(对照值)) if len(对照) >= 3 and np.isfinite(对照值).all() else np.nan
                    行[阶段_前缀 + '匹配对照平均收益率'] = 对照均值
                    行[阶段_前缀 + '相对匹配对照收益差'] = 行[阶段_前缀 + '观察期扣费收益率'] - 对照均值
                    行[阶段_前缀 + '观察期正收益标记'] = (float(行[阶段_前缀 + '观察期扣费收益率'] > 0)
                        if np.isfinite(行[阶段_前缀 + '观察期扣费收益率']) else np.nan)
                    事件.append(行)
    信号表, 事件表 = pd.DataFrame(信号), pd.DataFrame(事件)
    信号表.to_csv(阶段_输出 / '候选信号条件_V11.csv', index=False, encoding='utf-8-sig')
    事件表.to_csv(阶段_输出 / '全部候选事件与评价_V11.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')
    (阶段_输出 / '匹配对照明细_V11.json').write_text(json.dumps(匹配, ensure_ascii=False, indent=2), encoding='utf-8')

    清单 = 信号表[信号表['主评价保留']].sort_values(['规格', '信号日期', '行业代码'], kind='stable')
    清单.to_csv(阶段_输出 / '候选入场清单_V11.csv', index=False, encoding='utf-8-sig', lineterminator='\n')
    汇总 = pd.concat([V07模块['阶段_主评价汇总'](评价, 事件表[事件表['规格'].eq(规格)], 规格)
                    for 规格 in 阶段_规格], ignore_index=True)
    汇总.to_csv(阶段_输出 / 'V10与V11三候选同口径比较_V11.csv', index=False, encoding='utf-8-sig')

    主 = 汇总[(汇总['时间区间'].eq('2018—2022')) & np.isclose(汇总['每边费用'], .001)]
    结果 = {'版本': 'V11', '状态': '完成对照研究，未接入底座，未冻结', '基线': '冻结V10',
        'V10冻结资产清单SHA256': V10冻结清单哈希, '数据库连接次数': 0, '候选': {}}
    for 规格 in 阶段_规格:
        当前 = 主[主['版本'].eq(规格)].set_index('观察期')
        结果['候选'][规格] = {
            '原始信号数': int(原始[规格].sum()), '去重后事件数': int(保留[规格].sum()),
            **{f'{期限}日有效事件数': int(当前.loc[期限, 阶段_前缀 + '有效事件数']) for 期限 in [1,3,5,10,20]},
            **{f'{期限}日正收益比例': float(当前.loc[期限, 阶段_前缀 + '正收益事件比例']) for 期限 in [1,3,5,10,20]},
            **{f'{期限}日平均扣费收益率': float(当前.loc[期限, 阶段_前缀 + '平均扣费收益率']) for 期限 in [1,3,5,10,20]},
        }
    assert V10冻结清单哈希 == 阶段_核对V10冻结资产()
    (阶段_输出 / 'V11对照结果.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
    print(主[['版本','观察期',阶段_前缀+'有效事件数','覆盖行业数',阶段_前缀+'正收益事件比例',
        阶段_前缀+'平均扣费收益率',阶段_前缀+'扣费收益率中位数',阶段_前缀+'平均不利幅度',
        阶段_前缀+'平均有利幅度',阶段_前缀+'平均相对匹配对照收益差']].to_string(index=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
