"""5/20/60日收益率标准差与仅用于显示的EMA3平滑；无数据库访问。"""
import numpy as np
import pandas as pd

阶段_波动周期 = [(5, '五', '#d38322'), (20, '二十', '#287fba'), (60, '六十', '#8d5ab5')]
阶段_波动标题 = '波动状态 · 5 / 20 / 60日（日收益波动%，EMA3平滑）'


def 阶段_波动字段(中文):
    return '官方行业' + 中文 + '交易日日收益率非年化波动率'


def 阶段_计算连续波动状态(数据):
    日期 = 数据['日期']
    if len(set(日期)) != len(日期) or any(a >= b for a, b in zip(日期, 日期[1:])):
        raise ValueError('波动状态要求交易日期唯一且严格递增')
    行情 = np.asarray(数据['OHLC'], float)
    if 行情.shape != (len(日期), 4):
        raise ValueError('波动状态OHLC须为日期对应的开高低收四列')
    收盘 = 行情[:, 3]
    有效 = np.isfinite(收盘) & (收盘 > 0)
    收益 = np.full(len(日期), np.nan)
    相邻 = 有效[1:] & 有效[:-1]
    np.divide(收盘[1:], 收盘[:-1], out=收益[1:], where=相邻)
    收益[1:] -= 1
    日 = 数据['日记录']
    for n, 中文, _色 in 阶段_波动周期:
        原值 = pd.Series(收益).rolling(n, min_periods=n).std(ddof=1).to_numpy()
        平滑 = np.full(len(日期), np.nan)
        前值 = np.nan
        for t, 值 in enumerate(原值):
            if not np.isfinite(值):
                前值 = np.nan
                continue
            前值 = 值 if not np.isfinite(前值) else .5 * 值 + .5 * 前值
            平滑[t] = 前值
        for 名, 数组 in [(阶段_波动字段(中文), 原值), (阶段_波动字段(中文) + '三日指数平滑值', 平滑)]:
            日[名] = [float(v) if np.isfinite(v) else None for v in 数组]
    return 数据


def 阶段_波动曲线(数据):
    return [(str(n) + '日波动趋势', np.asarray(数据['日记录'][阶段_波动字段(中文) + '三日指数平滑值'], float) * 100, 色)
            for n, 中文, 色 in 阶段_波动周期]
