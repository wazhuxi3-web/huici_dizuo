"""V20价格形态对照独立复核。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / 'V09价格三不高与三高对照_V20'


def 主程序():
    with np.load(目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        x = {k: f[k] for k in f.files}
    with np.load(目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        ohlc = f['OHLC']
    去重 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))['阶段_去重']
    基础 = (
        x['行业入场研究六十日累计涨幅排名进入较强区域条件'].astype(bool)
        & (x['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0)
        & (x['行业入场研究二十五日回归动量原始日变化'] >= 0)
        & (x['行业入场研究二十五日回归动量原始日变化'] <= 3)
        & (x['官方行业六十交易日风险调整趋势质量分数'] <= x['行业入场研究六十日质量分历史第九十百分位值'])
        & x['行业入场研究六十日质量最近历史高质量价格正向关系条件'].astype(bool)
        & (x['官方行业价格六十日指数移动平均值日变化'] > 0)
    )
    h, l, c = ohlc[:, :, 1], ohlc[:, :, 2], ohlc[:, :, 3]
    valid = np.zeros_like(基础)
    valid[:, 1:] = np.isfinite(h[:, 1:]) & np.isfinite(l[:, 1:]) & np.isfinite(c[:, 1:]) & np.isfinite(h[:, :-1]) & np.isfinite(l[:, :-1]) & np.isfinite(c[:, :-1])
    三不高 = np.zeros_like(基础)
    三不高[:, 1:] = valid[:, 1:] & (h[:, 1:] <= h[:, :-1]) & (l[:, 1:] <= l[:, :-1]) & (c[:, 1:] <= c[:, :-1])
    没有三不高 = valid & ~三不高
    三高 = np.zeros_like(基础)
    三高[:, 1:] = valid[:, 1:] & (h[:, 1:] > h[:, :-1]) & (l[:, 1:] > l[:, :-1]) & (c[:, 1:] > c[:, :-1])
    规格 = {
        '不加新价格条件': 基础,
        '只加没有三不高': 基础 & 没有三不高,
        '只加三高': 基础 & 三高,
        '两个条件都加': 基础 & 没有三不高 & 三高,
    }
    预期 = pd.DataFrame([{'规格': k, '原始信号数': int(v.sum()), '去重信号数': int(去重(v).sum())} for k, v in 规格.items()])
    实际 = pd.read_csv(输出 / '规格信号数量_V20.csv')
    实际 = 实际[实际['规格'] != '冻结V09'].reset_index(drop=True)
    pd.testing.assert_frame_equal(预期.reset_index(drop=True), 实际, check_dtype=False)
    assert np.array_equal(规格['只加三高'], 规格['两个条件都加'])
    收益 = pd.read_csv(输出 / '同口径收益比较_V20.csv')
    a = 收益[收益['策略'] == '只加三高'].drop(columns='策略').reset_index(drop=True)
    b = 收益[收益['策略'] == '两个条件都加'].drop(columns='策略').reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_dtype=False)
    明细 = pd.read_csv(输出 / '入场清单_V20.csv')
    assert not 明细[明细['规格'].isin(['只加三高', '两个条件都加'])]['三高'].eq(False).any()
    结果 = {
        '通过': True,
        '独立重算四规格信号数量一致': True,
        '三高与两条件同时用逐点一致': True,
        '三高与两条件同时用全部收益统计一致': True,
        '三高入场清单逐笔满足三高': True,
        '核验OHLC格点数': int(valid.sum()),
        '数据库连接次数': 0,
    }
    (输出 / '独立复核_V20.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False))


if __name__ == '__main__':
    主程序()
