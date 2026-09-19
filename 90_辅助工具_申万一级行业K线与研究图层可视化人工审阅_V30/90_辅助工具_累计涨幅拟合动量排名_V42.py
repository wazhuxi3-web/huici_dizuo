"""V41实际累计涨幅×R²得分的同日行业竞争排名；只读文件、内存缓存。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

阶段_动量模块 = runpy.run_path(str(Path(__file__).parent / '90_辅助工具_累计涨幅拟合动量_V41.py'))
阶段_曲线名 = '累计涨幅×R²得分行业排名'


def 阶段_字段(周期):
    前缀 = '官方行业' + 阶段_动量模块['阶段_周期'][周期] + '个收盘价窗口累计涨幅拟合动量'
    return 前缀 + '行业排名', 前缀 + '有效行业数'


def 阶段_横向排名(分数):
    分数 = np.asarray(分数, dtype=float)
    有效 = np.isfinite(分数)
    排名 = pd.DataFrame(np.where(有效, 分数, np.nan).T).rank(axis=1, ascending=False, method='min').to_numpy().T
    return 排名, 有效.sum(axis=0)


def 阶段_准备排名缓存(数据目录, 六十日缓存):
    清单 = json.loads((数据目录 / 'manifest.json').read_text(encoding='utf-8'))
    代码 = [项['行业代码'] for 项 in 清单['行业']]
    if len(代码) != 31 or len(set(代码)) != len(代码):
        raise ValueError('累计涨幅拟合动量排名要求31个唯一行业')
    日期基准 = None
    结果 = {}
    for 行业 in 代码:
        数据 = json.loads((数据目录 / (行业 + '.json')).read_text(encoding='utf-8'))
        日期 = 数据['日期']
        if 日期 != sorted(set(日期)) or (日期基准 is not None and 日期 != 日期基准):
            raise ValueError('累计涨幅拟合动量排名要求所有行业日期唯一递增并严格对齐')
        日期基准 = 日期
        数据['日记录'].update(六十日缓存[行业])
        阶段_动量模块['阶段_计算累计涨幅拟合动量'](数据)
        结果[行业] = {名: 数据['日记录'][名] for 周期 in (20, 25, 60)
                    for 名 in 阶段_动量模块['阶段_字段'](周期)}
    for 周期 in (20, 25, 60):
        得分名 = 阶段_动量模块['阶段_字段'](周期)[1]
        排名, 有效数 = 阶段_横向排名(np.stack([结果[行业][得分名] for 行业 in 代码]))
        排名名, 有效名 = 阶段_字段(周期)
        for 位, 行业 in enumerate(代码):
            结果[行业][排名名] = 排名[位]
            结果[行业][有效名] = 有效数
    return 结果


def 阶段_图面值(数据, 周期):
    return np.asarray(数据['日记录'][阶段_字段(周期)[0]], dtype=float)


def 阶段_标题(周期):
    return f'{周期}日累计涨幅×R²得分 · 行业排名（第1名在上）'


def 阶段_详情(数据, 周期, 位):
    排名名, 有效名 = 阶段_字段(周期)
    日 = 数据['日记录']
    if 排名名 not in 日 or not 0 <= 位 < len(数据['日期']):
        return ''
    排名 = 日[排名名][位]
    有效数 = int(日[有效名][位])
    文字 = f'{周期}日累计涨幅×R²得分排名：' + (f'第{排名:.0f}名 / {有效数}个有效行业' if np.isfinite(排名) else f'缺失 / {有效数}个有效行业')
    return 文字 + '\n' + 阶段_动量模块['阶段_详情'](数据, 周期, 位)
