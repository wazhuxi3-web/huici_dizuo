"""固定 finplot 查看入口：读取已核研究文件，后台指定数据目录，无数据库写入。"""
from __future__ import annotations
import argparse
import json
import sys
import runpy
from pathlib import Path

阶段_解析 = argparse.ArgumentParser()
阶段_解析.add_argument('--数据目录', type=Path)
阶段_解析.add_argument('--行业', default='801960.SI')
阶段_解析.add_argument('--验收', action='store_true')
阶段_参数 = 阶段_解析.parse_args()

import numpy as np
import pandas as pd
import finplot as 绘图
import pyqtgraph as 图形
from PyQt6 import QtCore, QtGui, QtWidgets

阶段_目录 = Path(__file__).resolve().parent
阶段_界面 = runpy.run_path(str(阶段_目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_04_V30.py'))
阶段_数据目录 = 阶段_参数.数据目录 or (阶段_目录.parent / '39_申万一级行业正簇成份结构研究_06_全成分大小权重分组与正簇位置研究_V01' / '图表数据_V07' / 'data')
阶段_资金模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_资金流向读取_V31.py'))
阶段_波动模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_连续波动状态_V33.py'))
阶段_排名路径模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_排名路径持续性_V35a.py'))
阶段_累计涨幅动量模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_累计涨幅拟合动量_V41.py'))
阶段_累计涨幅动量排名模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_累计涨幅拟合动量排名_V42.py'))
阶段_累计涨幅动量排名缓存 = None
阶段_附图名称 = ['三条价格线', '乖离率（5/20/60日）', '共同上方连续日数', '回归动量分数', '回归动量排名', '涨幅排名', '风险调整趋势质量分数', '波动状态（5/20/60日）', '资金流向', '排名路径持续性（3/4/5/6日）', '排名日均改善速度（3/4/5/6日）', '累计涨幅×R²动量得分', '累计涨幅×R²得分行业排名']
阶段_类型 = ['大权重组', '小权重组', '官方行业']
阶段_颜色 = ['#ca483e', '#2785bc', '#8b65bd']
阶段_动量周期 = [(20, '二十'), (25, '二十五'), (60, '六十')]
阶段_质量周期 = [(20, '二十', '#c54e44'), (24, '二十四', '#287fba'),
              (25, '二十五', '#8d5ab5'), (60, '六十', '#c07a22')]
阶段_六十日动量缓存 = None


def 阶段_计算单周期回归动量(价格, 观察数):
    """按既有V06/V07口径计算单行业回归斜率、R²和动量分数。"""
    价格 = np.asarray(价格, dtype=float)
    结果 = np.full((len(价格), 3), np.nan)
    横轴 = np.arange(观察数, dtype=float)
    横轴 -= 横轴.mean()
    横轴平方和 = float(np.dot(横轴, 横轴))
    for 位 in range(观察数 - 1, len(价格)):
        窗口 = 价格[位 - 观察数 + 1:位 + 1]
        if not np.all(np.isfinite(窗口)) or np.any(窗口 <= 0):
            continue
        if np.all(窗口 == 窗口[0]):
            结果[位] = 0.0
            continue
        对数价格 = np.log(窗口)
        中心值 = 对数价格 - 对数价格.mean()
        总平方和 = float(np.dot(中心值, 中心值))
        回归斜率 = float(np.dot(横轴, 中心值) / 横轴平方和)
        残差 = 中心值 - 回归斜率 * 横轴
        拟合优度 = min(1.0, max(0.0, 1.0 - float(np.dot(残差, 残差)) / 总平方和))
        with np.errstate(over='ignore', invalid='ignore'):
            动量分数 = np.expm1(252.0 * 回归斜率) * 拟合优度
        if np.all(np.isfinite([回归斜率, 拟合优度, 动量分数])):
            结果[位] = [回归斜率, 拟合优度, 动量分数]
    return 结果


def 阶段_准备六十日动量缓存():
    """一次读取31个行业并形成同日横向排名；只缓存于当前查看器进程。"""
    global 阶段_六十日动量缓存
    if 阶段_六十日动量缓存 is not None:
        return 阶段_六十日动量缓存
    清单 = json.loads((阶段_数据目录 / 'manifest.json').read_text(encoding='utf-8'))
    行业代码 = [项['行业代码'] for 项 in 清单['行业']]
    if len(行业代码) != len(set(行业代码)):
        raise ValueError('六十日动量计算要求行业代码唯一')
    日期基准 = None
    指标集 = []
    for 代码 in 行业代码:
        数据 = json.loads((阶段_数据目录 / (代码 + '.json')).read_text(encoding='utf-8'))
        日期 = 数据['日期']
        if 日期 != sorted(set(日期)):
            raise ValueError(f'{代码}交易日期必须唯一且严格递增')
        if 日期基准 is None:
            日期基准 = 日期
        elif 日期 != 日期基准:
            raise ValueError('六十日动量横向排名要求31个行业日期轴完全一致')
        指标集.append(阶段_计算单周期回归动量(数据['日记录']['官方行业价格指数'], 60))
    分数矩阵 = np.stack(指标集)[:, :, 2]
    排名矩阵 = pd.DataFrame(分数矩阵.T).rank(axis=1, ascending=False, method='min').to_numpy().T
    有效行业数 = np.isfinite(分数矩阵).sum(axis=0)
    前缀 = '官方行业六十日对数价格回归'
    阶段_六十日动量缓存 = {}
    for 行业位, 代码 in enumerate(行业代码):
        指标 = 指标集[行业位]
        日变化 = np.full(len(指标), np.nan)
        有效相邻 = np.isfinite(指标[1:, 2]) & np.isfinite(指标[:-1, 2])
        日变化[1:][有效相邻] = np.diff(指标[:, 2])[有效相邻]
        阶段_六十日动量缓存[代码] = {
            前缀 + '斜率': 阶段_数值列表(指标[:, 0]),
            前缀 + '拟合优度': 阶段_数值列表(指标[:, 1]),
            前缀 + '动量分数': 阶段_数值列表(指标[:, 2]),
            前缀 + '动量有效行业数': [int(值) for 值 in 有效行业数],
            前缀 + '动量行业排名': 阶段_数值列表(排名矩阵[行业位]),
            前缀 + '动量分数日变化': 阶段_数值列表(日变化),
        }
    return 阶段_六十日动量缓存


def 阶段_数值列表(数值):
    return [None if not np.isfinite(值) else float(值) for 值 in 数值]


def 阶段_附加六十日回归动量(数据, 行业代码):
    字段 = 阶段_准备六十日动量缓存().get(行业代码)
    if 字段 is None:
        raise ValueError(f'六十日动量缓存缺少行业{行业代码}')
    if any(len(数值) != len(数据['日期']) for 数值 in 字段.values()):
        raise ValueError(f'{行业代码}六十日动量长度与行业日期不一致')
    数据['日记录'].update(字段)
    return 数据


def 阶段_计算风险调整趋势质量(数据):
    """按已锁定的 V21 口径从官方行业价格指数派生四个周期，结果只保存在当前内存对象。"""
    日 = 数据['日记录']
    日期 = 数据['日期']
    记录日期 = [str(值) for 值 in 日.get('交易日期', [])]
    if 记录日期 != [值.replace('-', '') for 值 in 日期]:
        raise ValueError('日记录交易日期与行业日期不一致')
    if len(set(日期)) != len(日期) or any(日期[位] >= 日期[位 + 1] for 位 in range(len(日期) - 1)):
        raise ValueError('行业交易日期必须唯一且严格递增')
    价格 = np.asarray(日['官方行业价格指数'], dtype=float)
    if len(价格) != len(日期):
        raise ValueError('官方行业价格指数与交易日期长度不一致')
    for 周期, 中文, _颜色 in 阶段_质量周期:
        区间收益率 = np.full(len(价格), np.nan)
        区间年化收益率 = np.full(len(价格), np.nan)
        拟合优度 = np.full(len(价格), np.nan)
        年化波动率 = np.full(len(价格), np.nan)
        分数 = np.full(len(价格), np.nan)
        横坐标 = np.arange(周期 + 1, dtype=float)
        横坐标中心化 = 横坐标 - 横坐标.mean()
        横坐标平方和 = float(np.dot(横坐标中心化, 横坐标中心化))
        for 位 in range(周期, len(价格)):
            窗口 = 价格[位 - 周期:位 + 1]
            if not np.all(np.isfinite(窗口)) or np.any(窗口 <= 0):
                continue
            if np.all(窗口 == 窗口[0]):
                区间收益率[位] = 区间年化收益率[位] = 拟合优度[位] = 年化波动率[位] = 分数[位] = 0.0
                continue
            比率 = 窗口[-1] / 窗口[0]
            区间收益率[位] = 比率 - 1.0
            区间年化收益率[位] = 比率 ** (252.0 / 周期) - 1.0
            对数价格 = np.log(窗口)
            对数价格中心化 = 对数价格 - 对数价格.mean()
            总平方和 = float(np.dot(对数价格中心化, 对数价格中心化))
            回归斜率 = float(np.dot(横坐标中心化, 对数价格中心化) / 横坐标平方和)
            残差 = 对数价格中心化 - 回归斜率 * 横坐标中心化
            残差平方和 = float(np.dot(残差, 残差))
            拟合优度[位] = min(1.0, max(0.0, 1.0 - 残差平方和 / 总平方和))
            日收益率 = 窗口[1:] / 窗口[:-1] - 1.0
            年化波动率[位] = float(np.std(日收益率, ddof=1) * np.sqrt(252.0))
            if 年化波动率[位] != 0:
                当前分数 = 区间年化收益率[位] * 拟合优度[位] / 年化波动率[位]
                if np.isfinite(当前分数):
                    分数[位] = 当前分数
        日变化 = np.full(len(价格), np.nan)
        有效相邻 = np.isfinite(分数[1:]) & np.isfinite(分数[:-1])
        日变化[1:][有效相邻] = np.diff(分数)[有效相邻]
        前缀 = '官方行业' + 中文 + '交易日'
        for 名, 数值 in [
                ('区间收益率', 区间收益率), ('区间年化收益率', 区间年化收益率),
                ('对数价格回归拟合优度', 拟合优度), ('日收益率年化波动率', 年化波动率),
                ('风险调整趋势质量分数', 分数), ('风险调整趋势质量分数日变化', 日变化)]:
            日[前缀 + 名] = [None if not np.isfinite(值) else float(值) for 值 in 数值]
    return 数据


def 阶段_计算实体与波动率异常(数据):
    """按既有已锁定口径派生实体异常、真实波幅比率和六十交易日高位距离。"""
    日期 = 数据['日期']
    日 = 数据['日记录']
    行情 = np.asarray(数据['OHLC'], dtype=float)
    if 行情.shape != (len(日期), 4):
        raise ValueError('OHLC必须按[开盘、最高、最低、收盘]逐日对应交易日期')
    开, 高, 低, 收 = 行情.T
    有效 = (np.all(np.isfinite(行情), axis=1) & np.all(行情 > 0, axis=1)
          & (低 <= np.minimum(开, 收)) & (np.maximum(开, 收) <= 高) & (低 <= 高))
    前收 = np.full(len(日期), np.nan)
    if len(日期) > 1:
        前收[1:] = np.where(有效[:-1], 收[:-1], np.nan)
    实体 = np.where(有效, 收 - 开, np.nan)
    真实波幅 = np.full(len(日期), np.nan)
    if len(日期) > 1:
        可算 = 有效[1:] & 有效[:-1]
        候选 = np.maximum.reduce([
            高[1:] - 低[1:], np.abs(高[1:] - 收[:-1]), np.abs(低[1:] - 收[:-1])])
        真实波幅[1:] = np.where(可算, 候选, np.nan)

    平均真实波幅 = np.full(len(日期), np.nan)
    连续真实波幅 = []
    前一平均 = np.nan
    for 位, 当前真实波幅 in enumerate(真实波幅):
        if not np.isfinite(当前真实波幅):
            连续真实波幅.clear()
            前一平均 = np.nan
            continue
        if not np.isfinite(前一平均):
            连续真实波幅.append(float(当前真实波幅))
            if len(连续真实波幅) == 20:
                前一平均 = float(np.mean(连续真实波幅))
                平均真实波幅[位] = 前一平均
        else:
            前一平均 = (前一平均 * 19.0 + 当前真实波幅) / 20.0
            平均真实波幅[位] = 前一平均
    前一交易日平均真实波幅 = np.full(len(日期), np.nan)
    if len(日期) > 1:
        前一交易日平均真实波幅[1:] = 平均真实波幅[:-1]
    分母有效 = np.isfinite(前一交易日平均真实波幅) & (前一交易日平均真实波幅 > 0)
    实体异常值 = np.divide(实体, 前一交易日平均真实波幅,
        out=np.full(len(日期), np.nan), where=有效 & 分母有效)
    波动率比率 = np.divide(真实波幅, 前一交易日平均真实波幅,
        out=np.full(len(日期), np.nan), where=np.isfinite(真实波幅) & 分母有效)

    六十日最高价 = np.full(len(日期), np.nan)
    高位距离 = np.full(len(日期), np.nan)
    连续有效数 = 0
    for 位 in range(len(日期)):
        连续有效数 = 连续有效数 + 1 if 有效[位] else 0
        if 连续有效数 >= 60:
            六十日最高价[位] = float(np.max(高[位 - 59:位 + 1]))
            高位距离[位] = 收[位] / 六十日最高价[位] - 1.0
    高位状态 = []
    for 距离 in 高位距离:
        if not np.isfinite(距离):
            高位状态.append('缺失')
        elif 距离 >= -0.03 - 1e-12:
            高位状态.append('近期高位')
        elif 距离 >= -0.08 - 1e-12:
            高位状态.append('刚从近期高位回落')
        else:
            高位状态.append('低于近期高位区')

    def 写入(名称, 数值):
        日[名称] = [None if not np.isfinite(值) else float(值) for 值 in 数值]

    日['官方行业OHLC有效'] = [bool(值) for 值 in 有效]
    for 名称, 数值 in [
            ('官方行业开盘价', 开), ('官方行业最高价', 高), ('官方行业最低价', 低), ('官方行业收盘价', 收),
            ('官方行业前一交易日收盘价', 前收), ('官方行业有方向实体', 实体),
            ('官方行业当日真实波幅', 真实波幅), ('官方行业二十交易日平均真实波幅', 平均真实波幅),
            ('官方行业前一交易日二十交易日平均真实波幅', 前一交易日平均真实波幅),
            ('官方行业二十交易日有方向实体异常值', 实体异常值),
            ('官方行业二十交易日波动率比率', 波动率比率),
            ('官方行业六十交易日最高价', 六十日最高价), ('官方行业六十交易日最高价距离', 高位距离)]:
        写入(名称, 数值)
    日['官方行业六十交易日高位状态'] = 高位状态
    return 数据


def 阶段_高位背景连续段(状态):
    """把同色的连续高位状态压缩成有限个横轴区间。"""
    结果 = []
    开始 = 0
    前态 = None
    for 位, 当前 in enumerate([*状态, None]):
        if 当前 == 前态:
            continue
        if 前态 in ('近期高位', '刚从近期高位回落'):
            结果.append((开始, 位 - 1, 前态))
        开始, 前态 = 位, 当前
    return 结果


def 阶段_创建波动状态图层(页, 数据):
    """两页共用连续波动曲线；不绘制旧实体柱、异常比率或高位背景。"""
    对象, 图线, 数值 = [], {}, {}
    for 名, 值, 色 in 阶段_波动模块['阶段_波动曲线'](数据):
        线 = 绘图.plot(页.日期, 值, ax=页.axs[8], color=色,
            width=1.8 if 名 == '20日波动趋势' else 1.4, legend=名, connect='finite')
        对象.append((线, (名,), 8))
        图线[名] = 线
        数值[名] = 值
    return {'对象': 对象, '图线': 图线, '数值': 数值}


def 阶段_准备累计涨幅动量排名缓存():
    global 阶段_累计涨幅动量排名缓存
    if 阶段_累计涨幅动量排名缓存 is None:
        阶段_累计涨幅动量排名缓存 = 阶段_累计涨幅动量排名模块['阶段_准备排名缓存'](阶段_数据目录, 阶段_准备六十日动量缓存())
    return 阶段_累计涨幅动量排名缓存


def 阶段_读取(名称):
    数据 = json.loads((阶段_数据目录 / 名称).read_text(encoding='utf-8'))
    if 名称 != 'manifest.json':
        排名目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_09_行业多周期涨幅排名图层_V01/排名结果_V02'
        排名 = json.loads((排名目录 / 名称).read_text(encoding='utf-8'))
        if 排名['日期'] != 数据['日期']:
            raise ValueError('涨幅排名与研究数据日期不一致')
        数据['日记录'].update(排名['日记录'])
        阶段_附加六十日回归动量(数据, Path(名称).stem)
        数据['日记录'].update(阶段_准备累计涨幅动量排名缓存()[Path(名称).stem])
        阶段_计算风险调整趋势质量(数据)
        阶段_计算实体与波动率异常(数据)
        阶段_波动模块['阶段_计算连续波动状态'](数据)
        阶段_排名路径模块['阶段_计算排名路径持续性'](数据)
    return 数据


class 阶段_蜡烛图项(绘图.CandlestickItem):
    def viewRect(self):
        return self.ax.vb.viewRect()

    def _generate_picture(self, boundingRect):
        # 重建画面缓存，并通知 Qt 更新图形边界。
        self.prepareGeometryChange()
        self.picture = QtGui.QPicture()
        super()._generate_picture(boundingRect)


绘图.CandlestickItem = 阶段_蜡烛图项


def 阶段_准备乖离(数据):
    序列 = 数据['序列']['官方行业']
    if '全成分研究价格六十日乖离率三日指数平滑值' in 序列:
        return 序列
    日期 = 数据['日记录']['交易日期']
    if len(set(日期)) != len(日期) or 日期 != sorted(日期):
        raise ValueError('乖离率日期重复或倒序')
    价格 = np.asarray(序列['全成分研究当前价格'], float)
    有效价格 = np.where(np.isfinite(价格) & (价格 > 0), 价格, np.nan)
    for 周期, 中文 in [(20, '二十'), (60, '六十')]:
        均值 = pd.Series(有效价格).rolling(周期, min_periods=周期).mean().to_numpy()
        if 周期 == 20:
            np.testing.assert_allclose(均值, np.asarray(序列['全成分研究价格二十日均值'], float), equal_nan=True, rtol=1e-10)
        else:
            序列['全成分研究价格六十日均值'] = 均值
        原始 = 有效价格 / 均值 - 1
        平滑 = np.full(len(价格), np.nan)
        前值 = np.nan
        for 位, 值 in enumerate(原始):
            前值 = (值 if not np.isfinite(前值) else .5 * 值 + .5 * 前值) if np.isfinite(值) else np.nan
            平滑[位] = 前值
        名 = '全成分研究价格' + 中文 + '日乖离率'
        序列[名] = 原始
        序列[名 + '三日指数平滑值'] = 平滑
    return 序列


def 阶段_准备乖离均线(数据):
    序列 = 阶段_准备乖离(数据)
    for 周期, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
        字段 = '全成分研究价格' + 中文 + '日乖离率'
        输出 = 字段 + 中文 + '日指数平滑值'
        if 输出 in 序列:
            continue
        前值 = np.nan
        结果 = []
        系数 = 2 / (周期 + 1)
        for 值 in np.asarray(序列[字段], float):
            前值 = (值 if not np.isfinite(前值) else 系数 * 值 + (1 - 系数) * 前值) if np.isfinite(值) else np.nan
            结果.append(前值)
        序列[输出] = np.asarray(结果)
    return 序列


def 阶段_缺失重启指数平滑(数值, 周期):
    """按已登记排名EMA口径：缺失即重置，恢复后以首个有效值重新启动。"""
    结果 = np.full(len(数值), np.nan)
    前值 = np.nan
    系数 = 2 / (周期 + 1)
    for 位, 值 in enumerate(np.asarray(数值, float)):
        if np.isfinite(值):
            前值 = 值 if not np.isfinite(前值) else 系数 * 值 + (1 - 系数) * 前值
            结果[位] = 前值
        else:
            前值 = np.nan
    return 结果


def 阶段_回归动量排名曲线(日记录, 动量窗口):
    前缀 = '官方行业' + dict(阶段_动量周期)[动量窗口] + '日对数价格回归'
    排名 = np.asarray(日记录[前缀 + '动量行业排名'], float)
    return {'行业排名': 排名, **{
        '动量排名EMA' + str(周期): 阶段_缺失重启指数平滑(排名, 周期)
        for 周期 in (5, 20, 60)}}


阶段_价格EMA缓存 = None

def 阶段_附加价格EMA(数据):
    global 阶段_价格EMA缓存
    if 阶段_价格EMA缓存 is None:
        目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01'
        元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
        with np.load(目录 / '入场验证结果_V06/入场特征与事件_V06.npz', allow_pickle=False) as 文件:
            阶段_价格EMA缓存 = (元, {键: 文件[键] for 键 in 文件.files if 键.startswith('官方行业价格')})
    元, 特征 = 阶段_价格EMA缓存
    assert 数据['日期'] == 元['日期']
    位 = [项['行业代码'] for 项 in 元['行业']].index(数据['行业']['行业代码'])
    for 键, 数组 in 特征.items():
        数据['日记录'][键] = 数组[位]


def 阶段_附图数值(数据, 乖离口径, 连续周期, 动量窗口):
    if 数据 is None:
        return []
    阶段_附加价格EMA(数据)
    日 = 数据['日记录']
    资金 = 阶段_资金模块['阶段_读取资金'](数据['行业']['行业代码'], 数据['日期'])
    数据['资金数据覆盖率'] = 资金['资金数据覆盖率']
    结果 = [(9, 名, 资金[名], 色, (), False) for 名, 色 in zip(阶段_资金模块['阶段_曲线'], ['#7b75ba', '#399ac2', '#db9638', '#ce4350', '#27895f'])]
    for 周期, 中文, 颜色 in [(20, '二十', '#187f99'), (60, '六十', '#cc4889')]:
        名 = '价格EMA' + str(周期)
        结果.append((0, 名, 日['官方行业价格' + 中文 + '日指数移动平均值'], 颜色, (名,), True))
    位置 = {日期: 位 for 位, 日期 in enumerate(日['交易日期'])}
    基准 = np.asarray([日['官方行业价格指数'][位置[日期]] if 日期 in 位置 else np.nan
                     for 日期 in 日['全成分价格序列段基准日期']], float)
    段 = np.asarray(日['全成分价格序列段编号'])
    for 类型, 颜色 in zip(阶段_类型, 阶段_颜色):
        序列 = 数据['序列'][类型]
        for 键, 后缀 in [('全成分研究当前价格', ''), ('全成分研究价格五日均值', '5日均线'), ('全成分研究价格二十日均值', '20日均线')]:
            值 = np.asarray(序列[键], float).copy()
            if 类型 == '官方行业':
                值 = 100 * 值 / 基准
            值[段 == 0] = np.nan
            结果.append((1, 类型 + 后缀, 值, 颜色, (类型, 后缀) if 后缀 else (类型,), bool(后缀)))
    序列 = 阶段_准备乖离均线(数据)
    for 周期, 中文, 颜色 in [(5, '五', '#b88029'), (20, '二十', '#2785bc'), (60, '六十', '#8b65bd')]:
        名 = str(周期) + '日均线'
        结果.append((0, '官方原始' + 名, np.asarray(序列['全成分研究价格' + 中文 + '日均值'], float), 颜色, (名,), False))
    for 周期, 中文, 颜色 in [(5, '五', '#8b65bd'), (20, '二十', '#2785bc'), (60, '六十', '#d58a1f')]:
        键 = '全成分研究价格' + 中文 + '日乖离率' + ('三日指数平滑值' if 乖离口径 == '平滑' else '')
        名 = str(周期) + '日乖离率'
        结果.append((2, 名, np.asarray(序列[键], float) * 100, 颜色, (名,), False))
        均线名 = 名 + 'EMA' + str(周期)
        均线键 = '全成分研究价格' + 中文 + '日乖离率' + 中文 + '日指数平滑值'
        结果.append((2, 均线名, np.asarray(序列[均线键], float) * 100, 颜色, (均线名,), True))
    if 连续周期 == 20:
        键 = ['全成分研究二十日均线共同上方已连续日数', '全成分研究二十日均线共同上方可见连续日数',
              '全成分研究二十日均线共同上方已连续日数二十日指数平滑趋势值']
    else:
        键 = ['全成分研究共同上方已连续日数', '可见连续上方日数',
              '全成分研究五日均线共同上方已连续日数五日指数平滑趋势值']
    已知, 可见, 趋势 = [np.asarray(日[名], float) for 名 in 键]
    for 名, 值, 色, 虚线 in [('已连续日数', 已知, '#288c68', False),
            ('起点未知的可见日数', np.where(np.isnan(已知) & (可见 > 0), 可见, np.nan), '#aaaaaa', False),
            ('连续日数EMA趋势', 趋势, '#d58a1f', True)]:
        结果.append((3, 名, 值, 色, (), 虚线))
    前缀 = '官方行业' + dict(阶段_动量周期)[动量窗口] + '日对数价格回归'
    结果.append((4, '回归动量分数×100', np.asarray(日[前缀 + '动量分数'], float) * 100, '#b46824', (), False))
    名 = 阶段_累计涨幅动量模块['阶段_曲线名']
    结果.append((12, 名, 阶段_累计涨幅动量模块['阶段_图面值'](数据, 动量窗口), '#248b83', (名,), False))
    名 = 阶段_累计涨幅动量排名模块['阶段_曲线名']
    结果.append((13, 名, 阶段_累计涨幅动量排名模块['阶段_图面值'](数据, 动量窗口), '#376a9f', (名,), False))
    动量排名曲线 = 阶段_回归动量排名曲线(日, 动量窗口)
    结果.append((5, '行业排名', 动量排名曲线['行业排名'], '#376a9f', ('行业排名',), False))
    for 周期, 颜色 in [(5, '#d27a25'), (20, '#248b83'), (60, '#9459a6')]:
        名 = '动量排名EMA' + str(周期)
        结果.append((5, 名, 动量排名曲线[名], 颜色, (名,), True))
    for 周期, 中文, 颜色 in [(10, '十', '#cf6d22'), (20, '二十', '#287cb9'), (60, '六十', '#9857a5')]:
        名 = '官方行业' + 中文 + '日累计涨幅行业排名'
        曲线名 = str(周期) + '日涨幅排名'
        均线名 = 'EMA' + str(周期)
        结果.append((6, 曲线名, np.asarray(日[名], float), 颜色, (曲线名,), False))
        结果.append((6, 均线名, np.asarray(日[名 + 中文 + '日指数平滑趋势值'], float), 颜色, (均线名,), True))
    for 周期, 中文, 颜色 in 阶段_质量周期:
        名 = str(周期) + '日质量分'
        结果.append((7, 名, np.asarray(日['官方行业' + 中文 + '交易日风险调整趋势质量分数'], float), 颜色, (名,), False))
    for 名, 值, 颜色 in 阶段_排名路径模块['阶段_图面曲线'](数据):
        结果.append((10, 名, 值, 颜色, (名,), False))
    for 名, 值, 颜色 in 阶段_排名路径模块['阶段_速度图面曲线'](数据):
        结果.append((11, 名, 值, 颜色, (名,), False))
    return 结果


def 阶段_建立附图容器(self):
    self.连续选择 = QtWidgets.QComboBox()
    self.连续选择.addItem('共同在5日均线上方', 5)
    self.连续选择.addItem('共同在20日均线上方', 20)
    self.乖离选择 = QtWidgets.QComboBox()
    self.乖离选择.addItem('平滑趋势（3日指数平滑）', '平滑')
    self.乖离选择.addItem('原始数值', '原始')
    self.动量选择 = QtWidgets.QComboBox()
    self.动量选择.addItem('20日', 20)
    self.动量选择.addItem('25日', 25)
    self.动量选择.addItem('60日', 60)
    self.动量选择.setCurrentIndex(1)
    self.排名趋势选择 = QtWidgets.QComboBox()
    self.排名趋势选择.addItems(['原始排名', 'EMA趋势', '原始排名＋EMA趋势'])
    self.排名趋势选择.setCurrentIndex(2)
    self.附图容器 = []
    self.附图标题 = []
    for 序号, 轴 in enumerate(self.axs):
        容器 = QtWidgets.QWidget()
        布局 = QtWidgets.QVBoxLayout(容器)
        布局.setContentsMargins(0, 0, 0, 0)
        布局.setSpacing(0)
        标题栏 = QtWidgets.QHBoxLayout()
        标题栏.setContentsMargins(5, 0, 5, 0)
        标题 = QtWidgets.QLabel()
        标题.setStyleSheet('color:#3b5365; font-size:11px;')
        标题.setMinimumWidth(0)
        标题.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        标题栏.addWidget(标题, 1)
        布局.addLayout(标题栏)
        布局.addWidget(轴.ax_widget, 1)
        self.分隔.addWidget(容器)
        self.附图容器.append(容器)
        self.附图标题.append(标题)
        绘图.add_crosshair_info(self.光标读数, ax=轴)


class 阶段_查看器(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.title = '申万一级行业 · 研究图层 V43'
        self.偏好名称 = '研究图层'
        self.偏好保存启用 = not 阶段_参数.验收
        self.show_maximized = False
        self.closing = False
        self.setWindowTitle(self.title)
        self.resize(1450, 970)
        self.清单 = 阶段_读取('manifest.json')
        if (self.清单.get('算法版本') != 'V02'
                or self.清单.get('连续日数公式版本') != 'V03'
                or self.清单.get('乖离趋势公式版本') != 'V04'
                or self.清单.get('连续日数趋势公式版本') != 'V05'
                or self.清单.get('动量图层公式版本') != 'V06'
                or self.清单.get('动量图层价格观察数') != 25
                or self.清单.get('二十日动量图层公式版本') != 'V07'
                or self.清单.get('动量图层可选价格观察数') != [20, 25]):
            raise ValueError('本查看器要求以含20日和25日对数回归动量的公式V07数据为基础')
        self.数据 = None
        self.图层 = []
        self.图面数值 = {}
        self.布局 = QtWidgets.QVBoxLayout(self)
        self.布局.setContentsMargins(10, 8, 10, 8)
        工具栏 = QtWidgets.QHBoxLayout()
        工具栏.addWidget(QtWidgets.QLabel('行业'))
        self.行业选择 = QtWidgets.QComboBox()
        for 行业 in self.清单['行业']:
            self.行业选择.addItem(行业['行业名称'] + ' · ' + 行业['行业代码'], 行业['行业代码'])
        工具栏.addWidget(self.行业选择)
        self.开关 = {}
        for 名 in ['大权重组', '小权重组', '官方行业', '5日均线', '20日均线', '60日均线', '价格EMA20', '价格EMA60', '原正簇', '事件',
                '20日质量分', '24日质量分', '25日质量分', '60日质量分',
                '5日乖离率', '20日乖离率', '60日乖离率',
                '5日乖离率EMA5', '20日乖离率EMA20', '60日乖离率EMA60',
                '5日波动趋势', '20日波动趋势', '60日波动趋势',
                '行业排名', '动量排名EMA5', '动量排名EMA20', '动量排名EMA60',
                '10日涨幅排名', '20日涨幅排名', '60日涨幅排名', 'EMA10', 'EMA20', 'EMA60',
                '3日持续性', '4日持续性', '5日持续性', '6日持续性',
                '3日改善速度', '4日改善速度', '5日改善速度', '6日改善速度', '累计涨幅×R²得分×100', '累计涨幅×R²得分行业排名']:
            项 = QtWidgets.QCheckBox(名)
            项.setChecked(True)
            项.toggled.connect(lambda _选中: self.应用开关())
            self.开关[名] = 项
        工具栏.addStretch()
        self.布局.addLayout(工具栏)
        附图栏 = QtWidgets.QHBoxLayout()
        附图栏.addWidget(QtWidgets.QLabel('附图显示'))
        self.附图开关 = {}
        for 序号, 名 in enumerate(阶段_附图名称, 1):
            项 = QtWidgets.QCheckBox(名)
            项.setChecked(序号 >= 4)
            self.附图开关[序号] = 项
            附图栏.addWidget(项)
        附图栏.addStretch()
        self.提示 = QtWidgets.QLabel('滚轮缩放 / 拖动平移 / 十字光标同步读数；原簇与未来距离为事后信息。')
        绘图.background = '#ffffff'
        绘图.foreground = '#33434b'
        绘图.legend_text_color = '#33434b'
        绘图.legend_fill_color = '#ffffffe0'
        绘图.odd_plot_background = '#ffffff'
        绘图.candle_bull_color = '#c64843'
        绘图.candle_bull_body_color = '#c64843'
        绘图.candle_bear_color = '#288c68'
        绘图.candle_bear_body_color = '#288c68'
        绘图.autoviewrestore(False)
        self.axs = 绘图.create_plot_widget(self, rows=14, init_zoom_periods=220)
        self.分隔 = QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical)
        阶段_建立附图容器(self)
        self.排名趋势选择.currentIndexChanged.connect(lambda _序号: self.应用排名显示())
        self.连续选择.currentIndexChanged.connect(lambda _序号: self.切换连续口径())
        self.乖离选择.currentIndexChanged.connect(lambda _序号: self.切换乖离显示())
        self.动量选择.currentIndexChanged.connect(lambda _序号: self.切换动量窗口())
        for 项 in self.附图开关.values():
            项.toggled.connect(lambda _选中: self.应用附图显示())
        self.分隔.setChildrenCollapsible(False)
        self.滚动区 = QtWidgets.QScrollArea()
        self.滚动区.setWidgetResizable(True)
        self.滚动区.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.滚动区.setWidget(self.分隔)
        self.布局.addWidget(self.滚动区, 1)
        self.详情 = QtWidgets.QLabel()
        self.详情.setMinimumHeight(130)
        self.详情.setWordWrap(True)
        self.详情.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.行业选择.setCurrentIndex(max(0, self.行业选择.findData(阶段_参数.行业)))
        self.行业选择.currentIndexChanged.connect(lambda _序号: self.切换行业())
        self.切换行业()
        self.应用附图显示()
        阶段_界面['阶段_安装紧凑页面'](self, self.布局, 工具栏)

    def 应用附图显示(self):
        范围 = self.axs[0].vb.viewRange()[0]
        for 序号, 项 in self.附图开关.items():
            self.附图容器[序号].setVisible(项.isChecked())
        阶段_界面['阶段_刷新页面'](self)
        self.axs[0].vb.setXRange(*范围, padding=0)
        if self.数据:
            self.更新详情(self.详情序号)

    def 注册(self, 对象, *条件):
        self.图层.append((对象, 条件))
        return 对象

    def 画线(self, 轴位, 名称, 数值, 颜色, 条件=(), 虚线=False):
        值 = np.asarray(数值, dtype=float)
        self.图面数值[名称] = 值.copy()
        对象 = 绘图.plot(self.日期, 值, ax=self.axs[轴位], color=颜色, width=1.3, legend=名称, connect='finite')
        if 虚线:
            对象.setPen(图形.mkPen(颜色, width=1, style=QtCore.Qt.PenStyle.DashLine))
        return self.注册(对象, *条件)

    def 切换行业(self):
        代码 = self.行业选择.currentData()
        try:
            数据 = 阶段_读取(代码 + '.json')
            日期 = pd.to_datetime(数据['日期'])
            行情 = np.asarray(数据['OHLC'], dtype=float)
            assert 行情.shape == (len(日期), 4)
            np.testing.assert_allclose(行情[:, 3], 数据['日记录']['官方行业价格指数'], equal_nan=True)
        except Exception as 错误:
            self.提示.setText('读取失败：' + str(错误))
            return
        范围 = self.axs[0].vb.viewRange()[0] if self.数据 else None
        self.数据, self.日期 = 数据, 日期
        for 轴 in self.axs:
            轴.reset()
        self.图层.clear()
        self.图面数值.clear()
        标题 = ['官方行业日K · 原始点位', '三条价格线 · 当天权重分组，缺失涨跌幅按0', '官方行业5 / 20 / 60日乖离率 · %', '共同上方 · 当日已连续日数',
              '25日对数价格回归动量 · 分数×100（非预期收益）', '25日对数回归动量 · 行业排名（第1名在上）']
        for 轴, 标题字 in zip(self.axs, 标题):
            轴.setTitle(标题字, size='10pt')
        帧 = pd.DataFrame({'日期': 日期, '开盘': 行情[:, 0], '收盘': 行情[:, 3], '最高': 行情[:, 1], '最低': 行情[:, 2]})
        self.蜡烛 = 绘图.candlestick_ochl(帧, ax=self.axs[0])
        日 = 数据['日记录']
        附图线 = {}
        for 轴位, 名, 值, 色, 条件, 虚线 in 阶段_附图数值(数据, self.乖离选择.currentData(), self.连续选择.currentData(), self.动量选择.currentData()):
            附图线[名] = self.画线(轴位, 名, 值, 色, 条件, 虚线)
        self.乖离线 = [附图线[str(周期) + '日乖离率'] for 周期 in [5, 20, 60]]
        self.连续线 = [附图线[名] for 名 in ['已连续日数', '起点未知的可见日数', '连续日数EMA趋势']]
        self.连续线[2].setPen(图形.mkPen('#d58a1f', width=1.5, style=QtCore.Qt.PenStyle.DashLine))
        self.动量线, self.排名线 = 附图线['回归动量分数×100'], 附图线['行业排名']
        self.累计涨幅动量线 = 附图线[阶段_累计涨幅动量模块['阶段_曲线名']]
        self.累计涨幅动量排名线 = 附图线[阶段_累计涨幅动量排名模块['阶段_曲线名']]
        self.动量排名EMA线 = {周期: 附图线['动量排名EMA' + str(周期)] for 周期 in (5, 20, 60)}
        self.涨幅排名线 = {名: 线 for 名, 线 in 附图线.items() if 名.endswith('日涨幅排名') or 名.startswith('EMA')}
        self.质量线 = {名: 附图线[名] for 名 in ['20日质量分', '24日质量分', '25日质量分', '60日质量分']}
        波动图层 = 阶段_创建波动状态图层(self, 数据)
        self.波动图层 = 波动图层
        self.图面数值.update(波动图层['数值'])
        for 对象, 条件, _轴位 in 波动图层['对象']:
            self.注册(对象, *条件)
        for 轴位 in [2, 4, 7, 9, 10, 11, 12]:
            self.axs[轴位].addItem(图形.InfiniteLine(pos=0, angle=0, pen=图形.mkPen('#aab3b9', style=QtCore.Qt.PenStyle.DashLine)))
        self.更新乖离标题()
        self.更新连续标题()
        self.更新动量标题()
        self.axs[5].vb.invertY(True)
        self.axs[6].setTitle('全行业涨幅排名 · 10日 / 20日 / 60日（第1名在上）', size='10pt')
        self.axs[6].vb.invertY(True)
        self.axs[6].vb.setYRange(.5, 31.5, padding=0)
        self.axs[7].setTitle('风险调整趋势质量分数 · 20日 / 24日 / 25日 / 60日', size='10pt')
        self.axs[9].setTitle('资金流向 · 当日成分加权净额（数据库原单位）', size='10pt')
        self.axs[8].setTitle(阶段_波动模块['阶段_波动标题'], size='10pt')
        self.axs[10].setTitle(阶段_排名路径模块['阶段_排名路径标题'], size='10pt')
        self.axs[10].vb.setYRange(-105, 105, padding=0)
        self.axs[11].setTitle(阶段_排名路径模块['阶段_排名速度标题'], size='10pt')
        for 键, 名称, 颜色, 符号 in [('全成分研究首次共同上方', '首次', '#d49a24', 'o'), ('全成分研究连续三日确认', '第3日', '#376a9f', '^')]:
            值 = np.where(np.asarray(日[键], dtype=bool), 行情[:, 3], np.nan)
            self.注册(绘图.plot(日期, 值, ax=self.axs[0], color=颜色, style=符号, legend=名称), '事件')
        for 簇 in 数据['原簇']:
            # 波动状态图保持白底，避免事后簇背景干扰连续波动识读。
            for 轴 in self.axs[:8]:
                区 = 图形.LinearRegionItem([簇['开始序号'] - .5, 簇['结束序号'] + .5], movable=False, brush=(70, 145, 95, 24), pen=图形.mkPen(None))
                区.setZValue(-20)
                轴.addItem(区, ignoreBounds=True)
                self.注册(区, '原正簇')
        绘图.refresh()
        if 范围:
            self.axs[0].vb.setXRange(*范围, padding=0)
            self.蜡烛.prepareGeometryChange()
            self.蜡烛.repaint()
            self.蜡烛.update()
        self.应用开关()
        self.更新详情(len(日期) - 1)
        阶段_界面['阶段_刷新页面'](self)
        self.提示.setText(f"{数据['行业']['行业名称']} · {len(日期)}日 · 三线共同有效{数据['行业']['三线五日共同有效日数']}日。当天快照，缺失涨跌幅按0；滚轮缩放 / 拖动平移；原正簇为事后信息。")

    def 动量字段前缀(self):
        return '官方行业' + dict(阶段_动量周期)[self.动量选择.currentData()] + '日对数价格回归'

    def 动量数据(self):
        前缀 = self.动量字段前缀()
        日 = self.数据['日记录']
        排名曲线 = 阶段_回归动量排名曲线(日, self.动量选择.currentData())
        return {'回归动量分数×100': np.asarray(日[前缀 + '动量分数'], dtype=float) * 100,
                阶段_累计涨幅动量模块['阶段_曲线名']: 阶段_累计涨幅动量模块['阶段_图面值'](self.数据, self.动量选择.currentData()),
                阶段_累计涨幅动量排名模块['阶段_曲线名']: 阶段_累计涨幅动量排名模块['阶段_图面值'](self.数据, self.动量选择.currentData()),
                **排名曲线}

    def 更新动量标题(self):
        窗口 = self.动量选择.currentData()
        self.axs[4].setTitle(f'{窗口}日对数价格回归动量 · 分数×100（非预期收益）', size='10pt')
        self.axs[5].setTitle(f'{窗口}日对数回归动量 · 行业排名与EMA5 / EMA20 / EMA60（第1名在上）', size='10pt')
        self.axs[12].setTitle(阶段_累计涨幅动量模块['阶段_标题'](窗口), size='10pt')
        self.axs[13].setTitle(阶段_累计涨幅动量排名模块['阶段_标题'](窗口), size='10pt')
        self.axs[13].vb.invertY(True)
        self.axs[13].vb.setYRange(0.5, 31.5, padding=0)

    def 切换动量窗口(self):
        if self.数据 is None:
            return
        范围 = self.axs[0].vb.viewRange()[0]
        数据 = self.动量数据()
        对象集 = {'回归动量分数×100': self.动量线, '行业排名': self.排名线,
                阶段_累计涨幅动量模块['阶段_曲线名']: self.累计涨幅动量线,
                阶段_累计涨幅动量排名模块['阶段_曲线名']: self.累计涨幅动量排名线,
                **{'动量排名EMA' + str(周期): self.动量排名EMA线[周期] for 周期 in (5, 20, 60)}}
        for 名称, 对象 in 对象集.items():
            数值 = 数据[名称]
            对象.update_data(pd.DataFrame({'日期': self.日期, '数值': 数值}), gfx=False)
            self.图面数值[名称] = 数值.copy()
        for 对象 in 对象集.values():
            对象.update_gfx()
        self.axs[0].vb.setXRange(*范围, padding=0)
        for 轴 in self.axs[4:]:
            轴.vb.update_y_zoom(*范围)
        self.axs[5].vb.invertY(True)
        self.更新动量标题()
        self.应用开关()
        self.更新详情(self.详情序号)

    def 乖离数据(self, 周期):
        中文 = {5: '五', 20: '二十', 60: '六十'}[周期]
        名 = '全成分研究价格' + 中文 + '日乖离率' + ('三日指数平滑值' if self.乖离选择.currentData() == '平滑' else '')
        return np.asarray(阶段_准备乖离(self.数据)[名], dtype=float) * 100

    def 更新乖离标题(self):
        模式 = '3日指数平滑趋势' if self.乖离选择.currentData() == '平滑' else '原始数值'
        self.axs[2].setTitle(f'官方行业5 / 20 / 60日乖离率 · {模式} · %', size='10pt')

    def 切换乖离显示(self):
        if self.数据 is None:
            return
        范围 = self.axs[0].vb.viewRange()[0]
        for 周期, 对象 in zip([5, 20, 60], self.乖离线):
            值 = self.乖离数据(周期)
            对象.update_data(pd.DataFrame({'日期': self.日期, '乖离': 值}), gfx=False)
            self.图面数值[str(周期) + '日乖离率'] = 值.copy()
        for 对象 in self.乖离线:
            对象.update_gfx()
        self.axs[0].vb.setXRange(*范围, padding=0)
        self.axs[2].vb.update_y_zoom(*范围)
        self.更新乖离标题()
        self.应用开关()
        self.更新详情(self.详情序号)

    def 连续数据(self):
        日 = self.数据['日记录']
        if self.连续选择.currentData() == 20:
            键 = [
                '全成分研究二十日均线共同上方已连续日数',
                '全成分研究二十日均线共同上方可见连续日数',
                '全成分研究二十日均线共同上方已连续日数二十日指数平滑趋势值',
            ]
        else:
            键 = [
                '全成分研究共同上方已连续日数',
                '可见连续上方日数',
                '全成分研究五日均线共同上方已连续日数五日指数平滑趋势值',
            ]
        return [np.asarray(日[名], dtype=float) for 名 in 键]

    def 更新连续标题(self):
        周期 = self.连续选择.currentData()
        self.axs[3].setTitle(f'共同在{周期}日均线上方 · 已连续日数与EMA{周期}趋势', size='10pt')

    def 切换连续口径(self):
        if self.数据 is None:
            return
        范围 = self.axs[0].vb.viewRange()[0]
        已知, 可见, 趋势 = self.连续数据()
        数值 = [已知, np.where(np.isnan(已知) & (可见 > 0), 可见, np.nan), 趋势]
        名称 = ['已连续日数', '起点未知的可见日数', '连续日数EMA趋势']
        for 对象, 名, 值 in zip(self.连续线, 名称, 数值):
            对象.update_data(pd.DataFrame({'日期': self.日期, '日数': 值}), gfx=False)
            self.图面数值[名] = 值.copy()
        for 对象 in self.连续线:
            对象.update_gfx()
        self.axs[0].vb.setXRange(*范围, padding=0)
        self.axs[3].vb.update_y_zoom(*范围)
        self.更新连续标题()
        self.更新详情(self.详情序号)

    def 应用开关(self):
        for 对象, 条件 in self.图层:
            对象.setVisible(all(self.开关[名].isChecked() for 名 in 条件))
        self.应用排名显示()

    def 光标读数(self, 轴, 横, 纵, 横字, 纵字):
        if self.数据:
            self.更新详情(max(0, min(len(self.日期) - 1, int(round(横)))))
        return 横字, 纵字

    def 更新原详情(self, 位):
        self.详情序号 = 位
        日 = self.数据['日记录']
        def 格式(值):
            return '缺失' if 值 is None else f'{值:.3f}'
        行 = [f"{self.数据['行业']['行业名称']}  {self.数据['日期'][位]}  |  {日['组合状态'][位]}  |  {日['全成分研究原正簇位置'][位]}（事后）"]
        官方乖离 = 阶段_准备乖离均线(self.数据)
        for 周期, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
            字段 = '全成分研究价格' + 中文 + '日乖离率'
            行.append('对应EMA' + str(周期) + '：' + 格式(100 * 官方乖离[字段 + 中文 + '日指数平滑值'][位]) + '%')
            行.append(str(周期) + '日乖离率：原始 ' + 格式(100 * float(官方乖离[字段][位]) if 官方乖离[字段][位] is not None else None) + '%；EMA3 ' + 格式(100 * float(官方乖离[字段 + '三日指数平滑值'][位]) if 官方乖离[字段 + '三日指数平滑值'][位] is not None else None) + '%')
        行.append('连续段 ' + str(日['全成分价格序列段编号'][位]) + '；' + (日['不可计算原因'][位] or '基础价格有效') + '；原参与标签 ' + str(日.get('主三态标签', ['—'] * len(self.日期))[位]))
        行.append('当天按零处理：' + '；'.join(
            类型 + ' ' + str(int(self.数据['序列'][类型]['全成分分组按零成员数'][位] or 0)) + '只 / 组内权重 ' +
            ('不可计算' if self.数据['序列'][类型]['全成分分组按零成员组内权重份额'][位] is None else
             f"{100 * self.数据['序列'][类型]['全成分分组按零成员组内权重份额'][位]:.2f}%")
            for 类型 in 阶段_类型[:2]))
        已知, 可见, 趋势 = self.连续数据()
        连续说明 = (f'{int(已知[位])}天' if np.isfinite(已知[位]) else
                    f'起点未知，已可见连续{int(可见[位])}天' if 可见[位] > 0 else '数据不足')
        趋势说明 = f'{趋势[位]:.3f}天' if np.isfinite(趋势[位]) else '缺失'
        周期 = self.连续选择.currentData()
        行.append(f'附图：共同在{周期}日均线上方；已连续日数 {连续说明}；EMA{周期}趋势 {趋势说明}')
        保留 = [行[0]]
        if self.附图开关[1].isChecked():
            保留.extend([行[1], 行[3], 行[4]])
        if self.附图开关[2].isChecked():
            保留.append(行[2])
        if self.附图开关[3].isChecked():
            保留.append(行[5])
        if self.附图开关[4].isChecked() or self.附图开关[5].isChecked():
            前缀 = self.动量字段前缀()
            分数 = 日[前缀 + '动量分数'][位]
            名次 = 日[前缀 + '动量行业排名'][位]
            有效数 = 日[前缀 + '动量有效行业数'][位]
            名次字 = f'{int(名次)}/{int(有效数)}' if 名次 is not None else f'缺失 / 有效行业{int(有效数)}个'
            保留.append(f'{self.动量选择.currentData()}日对数回归动量：分数×100 ' + 格式(None if 分数 is None else 分数 * 100)
                       + '；行业排名 ' + 名次字 + '；R² ' + 格式(日[前缀 + '拟合优度'][位]))
        if self.附图开关[7].isChecked():
            质量详情 = 阶段_界面['阶段_质量分数详情文字'](self, 位)
            if 质量详情:
                保留.append(质量详情)
        if self.附图开关[8].isChecked():
            异常详情 = 阶段_界面['阶段_异常详情文字'](self, 位)
            if 异常详情:
                保留.append(异常详情)
        行 = 保留
        self.详情.setMinimumHeight(max(55, len(行) * 20))
        self.详情.setText('\n'.join(行))


    def 应用排名显示(self):
        if not hasattr(self, '涨幅排名线'):
            return
        模式 = self.排名趋势选择.currentIndex()
        for 名, 线 in self.涨幅排名线.items():
            曲线允许 = self.开关.get(名) is None or self.开关[名].isChecked()
            模式允许 = 模式 == 2 or (名.startswith('EMA') if 模式 == 1 else not 名.startswith('EMA'))
            线.setVisible(曲线允许 and 模式允许)
        if self.数据 and hasattr(self, '详情序号'):
            self.更新详情(self.详情序号)

    def 更新详情(self, 位):
        self.详情序号 = 位
        阶段_界面['阶段_更新紧凑读数'](self, 位)
