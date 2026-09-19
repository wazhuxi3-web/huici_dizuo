"""用户授权的质量分描述统计；不生成入场信号或未来收益。"""
from __future__ import annotations

import ast
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

阶段_目录 = Path(__file__).resolve().parent
阶段_根目录 = 阶段_目录.parent
阶段_输入目录 = 阶段_根目录 / '39_申万一级行业正簇成份结构研究_06_全成分大小权重分组与正簇位置研究_V01/图表数据_V07/data'
阶段_公式程序 = 阶段_根目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_V21/90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_02_V21.py'
阶段_周期 = [(20, '二十', '#487ea5'), (24, '二十四', '#48a17d'), (25, '二十五', '#c27831'), (60, '六十', '#935ca6')]
阶段_输出 = 阶段_目录 / '质量分分布结果_V02'


def 阶段_独立复算(价格, 周期):
    """以滑动矩阵与相关系数平方核对原函数的残差平方和表达。"""
    结果 = np.full(len(价格), np.nan)
    if len(价格) <= 周期:
        return 结果
    窗口 = np.lib.stride_tricks.sliding_window_view(价格, 周期 + 1)
    有效 = np.all(np.isfinite(窗口) & (窗口 > 0), axis=1)
    样本 = 窗口[有效]
    横 = np.arange(周期 + 1, dtype=float)
    横 -= 横.mean()
    对数 = np.log(样本)
    对数 -= 对数.mean(axis=1, keepdims=True)
    总和 = np.sum(对数 * 对数, axis=1)
    with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
        拟合 = np.clip((对数 @ 横) ** 2 / ((横 @ 横) * 总和), 0, 1)
        年化收益 = np.expm1(np.log(样本[:, -1] / 样本[:, 0]) * 252 / 周期)
        日收益 = np.diff(样本, axis=1) / 样本[:, :-1]
        中心收益 = 日收益 - 日收益.mean(axis=1, keepdims=True)
        波动 = np.sqrt(np.sum(中心收益 ** 2, axis=1) / (周期 - 1) * 252)
        分数 = 年化收益 * 拟合 / 波动
    恒价 = np.all(样本 == 样本[:, :1], axis=1)
    分数[恒价] = 0
    分数[~np.isfinite(分数)] = np.nan
    结果[np.flatnonzero(有效) + 周期] = 分数
    return 结果


def 阶段_手算分位(值, 分位):
    排序 = sorted(float(x) for x in 值)
    if not 排序:
        return None
    位置 = (len(排序) - 1) * 分位
    左 = int(位置)
    权重 = 位置 - 左
    return (1 - 权重) * 排序[左] + 权重 * 排序[min(左 + 1, len(排序) - 1)]


def 阶段_汇总(值, 周期, 范围, 对象):
    原数组 = np.asarray(值, dtype=float).reshape(-1)
    有效 = 原数组[np.isfinite(原数组)]
    正值 = 有效[有效 > 0]
    前缀 = '行业入场研究'
    行 = {'周期': 周期, '范围': 范围, '对象': 对象,
         前缀 + '质量分有效观测数': int(len(有效)),
         前缀 + '质量分缺失观测数': int(len(原数组) - len(有效))}
    for 名, p in [('第五百分位值', .05), ('中位值', .5), ('第九十百分位值', .9), ('第九十五百分位值', .95)]:
        值 = float(np.quantile(有效, p, method='linear')) if len(有效) else None
        if 值 is not None:
            assert np.isclose(值, 阶段_手算分位(有效, p), rtol=1e-12, atol=1e-12)
        行[前缀 + '质量分' + 名] = 值
    for 名, 条件 in [('负值比例', 有效 < 0), ('原近零带占比', np.abs(有效) <= 1), ('不高于负二比例', 有效 <= -2)]:
        行[前缀 + '质量分' + 名] = float(np.mean(条件)) if len(有效) else None
    行[前缀 + '正质量分有效观测数'] = int(len(正值))
    for 名, p in [('第九十百分位值', .9), ('第九十五百分位值', .95)]:
        值 = float(np.quantile(正值, p, method='linear')) if len(正值) else None
        if 值 is not None:
            assert np.isclose(值, 阶段_手算分位(正值, p), rtol=1e-12, atol=1e-12)
        行[前缀 + '正质量分' + 名] = 值
    return 行


def 阶段_写表(路径, 行):
    with 路径.open('w', encoding='utf-8-sig', newline='') as 文件:
        写入 = csv.DictWriter(文件, fieldnames=list(行[0]))
        写入.writeheader()
        写入.writerows(行)


def 阶段_绘制(矩阵):
    import os
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt6 import QtCore, QtGui, QtWidgets
    import pyqtgraph as pg
    应用 = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    字体编号 = QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    assert 字体编号 >= 0, '中文字体加载失败'
    字体名称 = QtGui.QFontDatabase.applicationFontFamilies(字体编号)[0]
    应用.setFont(QtGui.QFont(字体名称, 10))
    pg.setConfigOptions(background='w', foreground='#253746', antialias=True)
    图 = pg.GraphicsLayoutWidget()
    图.resize(1540, 650)
    图.addLabel('31行业质量分经验分布｜2014—2022｜描述历史，不是入场阈值', colSpan=2, size='17pt')
    图.nextRow()
    轴组 = [图.addPlot(title='全部有效质量分（负值也进入分母）'),
            图.addPlot(title='仅正质量分（分母仅含正分观测）')]
    for 轴, 区间 in zip(轴组, [(-5, 25), (0, 40)]):
        轴.addLegend(offset=(15, -15))
        轴.setLabel('left', '不高于横轴数值的观测比例')
        轴.setLabel('bottom', '质量分原始值（显示范围以外的观测仍计入分母）')
        轴.setXRange(*区间, padding=0)
        轴.setYRange(0, 1, padding=0)
        轴.showGrid(x=True, y=True, alpha=.18)
        for 比例 in [.5, .9, .95]:
            轴.addItem(pg.InfiniteLine(pos=比例, angle=0,
                       pen=pg.mkPen('#aab5bf', style=QtCore.Qt.PenStyle.DashLine)))
    for 周期, _, 色 in 阶段_周期:
        值 = 矩阵[周期].reshape(-1)
        值 = 值[np.isfinite(值)]
        for 轴, 子集 in zip(轴组, [值, 值[值 > 0]]):
            排序 = np.sort(子集)
            轴.plot(排序, np.arange(1, len(排序) + 1) / len(排序),
                    name=f'{周期}日', pen=pg.mkPen(色, width=2))
    图.show()
    应用.processEvents()
    assert 图.grab().save(str(阶段_输出 / '四周期质量分经验分布_V02.png'))
    图.close()


def 阶段_主程序():
    阶段_输出.mkdir(exist_ok=True)
    证据 = json.loads((阶段_目录 / '准备证据_V01/原始输入结构核对_V01.json').read_text(encoding='utf-8'))
    for 项 in 证据['源文件']:
        assert hashlib.sha256((阶段_根目录 / 项['路径']).read_bytes()).hexdigest() == 项['SHA256'], 项['路径']
    源文 = 阶段_公式程序.read_text(encoding='utf-8')
    树 = ast.parse(源文)
    函数 = next(x for x in 树.body if isinstance(x, ast.FunctionDef) and x.name == '阶段_计算风险调整趋势质量')
    环境 = {'np': np, '阶段_质量周期': 阶段_周期}
    exec(compile(ast.Module(body=[函数], type_ignores=[]), str(阶段_公式程序), 'exec'), 环境)
    原计算 = 环境['阶段_计算风险调整趋势质量']
    清单 = json.loads((阶段_输入目录 / 'manifest.json').read_text(encoding='utf-8'))['行业']
    矩阵 = {n: [] for n, _, _ in 阶段_周期}
    行业表 = []
    核对数 = 0
    最大差 = 0.
    日期 = None
    with gzip.open(阶段_输出 / '逐日质量分_V02.csv.gz', 'wt', encoding='utf-8', newline='') as 文件:
        字段 = ['行业代码', '行业名称', '交易日期'] + ['官方行业' + z + '交易日风险调整趋势质量分数' for _, z, _ in 阶段_周期]
        写入 = csv.DictWriter(文件, fieldnames=字段)
        写入.writeheader()
        for 项 in 清单:
            数据 = json.loads((阶段_输入目录 / (项['行业代码'] + '.json')).read_text(encoding='utf-8'))
            if 日期 is None:
                日期 = 数据['日期']
            assert 日期 == 数据['日期']
            原计算(数据)
            价格 = np.asarray(数据['日记录']['官方行业价格指数'], dtype=float)
            for 周期, 中文, _ in 阶段_周期:
                名 = '官方行业' + 中文 + '交易日风险调整趋势质量分数'
                数组 = np.asarray(数据['日记录'][名], dtype=float)
                独立 = 阶段_独立复算(价格, 周期)
                np.testing.assert_allclose(数组, 独立, rtol=1e-8, atol=1e-8, equal_nan=True)
                有效 = np.isfinite(数组)
                核对数 += int(有效.sum())
                最大差 = max(最大差, float(np.max(np.abs(数组[有效] - 独立[有效]))))
                矩阵[周期].append(数组)
                行业表.append(阶段_汇总(数组, 周期, '逐行业全期', 项['行业名称']))
            for 位, 日 in enumerate(日期):
                行 = {'行业代码': 项['行业代码'], '行业名称': 项['行业名称'], '交易日期': 日}
                行.update({名: 数据['日记录'][名][位] for 名 in 字段[3:]})
                写入.writerow(行)
            print('完成：' + 项['行业名称'], flush=True)
    总表 = []
    年份 = np.asarray([int(x[:4]) for x in 日期])
    for 周期, _, _ in 阶段_周期:
        矩阵[周期] = np.asarray(矩阵[周期])
        总表.append(阶段_汇总(矩阵[周期], 周期, '全期', '31行业'))
        for 年 in sorted(set(年份)):
            总表.append(阶段_汇总(矩阵[周期][:, 年份 == 年], 周期, '逐年', str(年)))
        for 名, 掩码 in [('2014—2017', 年份 <= 2017), ('2018—2022', 年份 >= 2018)]:
            总表.append(阶段_汇总(矩阵[周期][:, 掩码], 周期, '分段', 名))
    阶段_写表(阶段_输出 / '总体与分期分布_V02.csv', 总表)
    阶段_写表(阶段_输出 / '逐行业分布_V02.csv', 行业表)
    阶段_绘制(矩阵)
    汇总 = {'身份': '已授权质量分描述统计；未生成入场信号或未来收益', '通过': True,
            '公式来源SHA256': hashlib.sha256(阶段_公式程序.read_bytes()).hexdigest(),
            '统计程序SHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            '核验输入文件数': len(证据['源文件']), '行业数': len(清单), '开始日期': 日期[0], '结束日期': 日期[-1],
            '独立质量分数值核对次数': 核对数, '最大绝对差': 最大差,
            '分位手算核对表行数': len(总表) + len(行业表), '全期': [x for x in 总表 if x['范围'] == '全期'],
            '数据库连接次数': 0}
    (阶段_输出 / '分布统计核对_V02.json').write_text(json.dumps(汇总, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(汇总, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_主程序()
