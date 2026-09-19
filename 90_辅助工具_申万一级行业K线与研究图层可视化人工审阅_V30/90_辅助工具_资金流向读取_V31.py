"""只读主库的每日成分加权资金流向；无落盘缓存。"""
from pathlib import Path
import sqlite3
import numpy as np

阶段_缓存 = {}
阶段_曲线 = ['小单净流入', '中单净流入', '大单净流入', '特大单净流入', '净流入净额']

def 阶段_读取资金(代码, 日期):
    键 = (代码, tuple(日期))
    if 键 in 阶段_缓存:
        return 阶段_缓存[键]
    股票库 = Path(r'E:\学习\交易\stock_data\stock_data.db')
    权重库 = Path(r'D:\data\plate_data.db')
    字段 = [类 + 向 + '金额' for 类 in ['小单', '中单', '大单', '特大单'] for 向 in ['买入', '卖出']] + ['净流入金额']
    起, 止 = [str(x).replace('-', '') for x in [日期[0], 日期[-1]]]
    连接 = sqlite3.connect(股票库.as_uri() + '?mode=ro', uri=True)
    try:
        连接.execute('PRAGMA query_only=ON')
        连接.execute('ATTACH DATABASE ? AS 权重库', (权重库.as_uri() + '?mode=ro',))
        # V32：只以同日历史状态确认停牌，保留停牌股票权重并将金额置零。
        列 = ','.join('CASE WHEN s.状态=\'停牌\' THEN 0.0 ELSE f."' + x + '" END' for x in 字段)
        查询 = 'SELECT w.交易日期,w.权重,' + 列 + ' FROM 权重库.板块权重 w LEFT JOIN main.股票资金流向日表 f ON f.股票代码=substr(w.股票代码,1,6) AND f.日期=CAST(w.交易日期 AS INTEGER) LEFT JOIN main.股票历史状态 s ON s.股票代码=substr(w.股票代码,1,6) AND s.日期=CAST(w.交易日期 AS INTEGER) WHERE w.板块代码=? AND w.交易日期 BETWEEN ? AND ? ORDER BY w.交易日期,w.股票代码'
        行们 = 连接.execute(查询, (代码, 起, 止)).fetchall()
    finally:
        连接.close()
    结果 = {名: np.full(len(日期), np.nan) for 名 in 阶段_曲线 + ['资金数据覆盖率']}
    日期位 = {str(日).replace('-', ''): i for i, 日 in enumerate(日期)}
    分组 = {}
    for 行 in 行们:
        分组.setdefault(str(行[0]), []).append(行[1:])
    for 日, 行 in 分组.items():
        if 日 not in 日期位:
            continue
        数组 = np.asarray(行, dtype=float)
        权 = 数组[:, 0]
        if not np.isfinite(权).all() or (权 < 0).any() or 权.sum() <= 0:
            continue
        正 = 权 > 0
        权 = 权[正]
        金额 = 数组[正, 1:]
        位 = 日期位[日]
        有效 = np.isfinite(金额)
        结果['资金数据覆盖率'][位] = 100 * 权[有效.all(axis=1)].sum() / 权.sum()
        for k, 名 in enumerate(阶段_曲线):
            列号 = [2*k, 2*k+1] if k < 4 else [8]
            if 有效[:, 列号].all():
                值 = 金额[:, 2*k] - 金额[:, 2*k+1] if k < 4 else 金额[:, 8]
                结果[名][位] = np.dot(权, 值) / 权.sum()
    阶段_缓存[键] = 结果
    return 结果
