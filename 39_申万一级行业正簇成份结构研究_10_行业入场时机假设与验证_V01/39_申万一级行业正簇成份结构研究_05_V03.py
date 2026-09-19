"""按预登记清单绘制遮蔽/揭示图；图例选择不由未来收益决定。"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import numpy as np
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6 import QtCore, QtGui, QtWidgets
import pyqtgraph as pg

阶段_目录 = Path(__file__).resolve().parent / '入场验证结果_V03'


def 阶段_绘制(揭示=False, 事后清单=None):
    应用 = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    编号 = QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    assert 编号 >= 0
    应用.setFont(QtGui.QFont(QtGui.QFontDatabase.applicationFontFamilies(编号)[0], 9))
    pg.setConfigOptions(background='w', foreground='#273747', antialias=True)
    元 = json.loads((阶段_目录 / '事件准备记录_V03.json').read_text(encoding='utf-8'))
    值 = np.load(阶段_目录 / '入场特征与事件_V03.npz', allow_pickle=False)
    案例 = 事后清单 if 事后清单 is not None else 元['遮蔽图例清单']
    身份 = '事后解释' if 事后清单 is not None else ('揭示' if 揭示 else '遮蔽')
    文本 = []
    for 批次 in range(0, len(案例), 5):
        图 = pg.GraphicsLayoutWidget()
        图.resize(2050, 1600)
        图.addLabel(f'入场图形观察｜{身份}｜行内依次为价格、质量分、回归动量、涨幅排名、共同上方连续EMA', colSpan=5, size='14pt')
        图.nextRow()
        for 案 in 案例[批次:批次+5]:
            i, t = 案['行业索引'], 案['日期索引']
            左, 右 = max(0, t-119), min(len(元['日期']), t+21 if 揭示 else t+1)
            x = np.arange(左, 右)
            前缀 = '25/官方行业二十五交易日'
            组成 = {名: float(值[前缀 + 名][i, t]) for 名 in ['风险调整趋势质量分数', '区间年化收益率', '对数价格回归拟合优度', '日收益率年化波动率']}
            图.addLabel(f'{案["行业名称"]} {案["信号日期"]}　Q25={组成["风险调整趋势质量分数"]:.2f}　年化收益={组成["区间年化收益率"]:.2f}　拟合={组成["对数价格回归拟合优度"]:.2f}　年化波动={组成["日收益率年化波动率"]:.2f}', colSpan=5, size='11pt')
            图.nextRow()
            图层 = [
                ('行业价格', [('既有/官方行业价格指数', '#244d73')]),
                ('质量分：25日橙 / 60日紫 / 75分位虚线', [(前缀 + '风险调整趋势质量分数', '#c27831'), ('60/官方行业六十交易日风险调整趋势质量分数', '#935ca6'), ('25/行业入场研究质量分历史上四分位值', '#808a92')]),
                ('25日回归动量（原分数）', [('既有/官方行业二十五日对数价格回归动量分数', '#c27831')]),
                ('20日涨幅名次（越靠上越强）', [('既有/官方行业二十日累计涨幅行业排名', '#287fba')]),
                ('共同上方连续日数EMA（5日）', [('既有/全成分研究五日均线共同上方已连续日数五日指数平滑趋势值', '#339b75')])]
            for 序, (标题, 曲线) in enumerate(图层):
                轴 = 图.addPlot(title=标题)
                for 键, 色 in 曲线:
                    轴.plot(x, 值[键][i, 左:右], pen=pg.mkPen(色, width=2, style=QtCore.Qt.PenStyle.DashLine if '分位值' in 键 else QtCore.Qt.PenStyle.SolidLine), connect='finite')
                轴.addItem(pg.InfiniteLine(pos=t, angle=90, pen=pg.mkPen('#9a5967', style=QtCore.Qt.PenStyle.DashLine)))
                轴.setXRange(左, 右-1, padding=.02)
                轴.getAxis('bottom').setTicks([[(k, 元['日期'][k][2:]) for k in sorted(set([左, t, 右-1]))]])
                轴.showGrid(x=False, y=True, alpha=.15)
                if 序 == 3:
                    轴.invertY(True)
                    轴.setYRange(1, 31, padding=.02)
            图.nextRow()
            项 = dict(案)
            项['当日既有组成量'] = 组成
            项['过去可见读数'] = [{ '日期': 元['日期'][k], **{名: float(值[键][i, k]) for 名, 键 in [('价格', '既有/官方行业价格指数'), ('质量分', 前缀+'风险调整趋势质量分数'), ('拟合优度', 前缀+'对数价格回归拟合优度'), ('年化收益率', 前缀+'区间年化收益率'), ('年化波动率', 前缀+'日收益率年化波动率'), ('涨幅排名', '既有/官方行业二十日累计涨幅行业排名'), ('动量分数', '既有/官方行业二十五日对数价格回归动量分数')]} } for k in [t-5, t-1, t]]
            文本.append(项)
        图.show()
        应用.processEvents()
        assert 图.grab().save(str(阶段_目录 / f'{身份}图例_{批次//5+1:02d}_V03.png'))
        图.close()
    (阶段_目录 / f'{身份}图例当时读数_V03.json').write_text(json.dumps(文本, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'身份': 身份, '案例数': len(案例)}, ensure_ascii=False))


if __name__ == '__main__':
    参数 = argparse.ArgumentParser()
    参数.add_argument('--揭示', action='store_true')
    阶段_绘制(参数.parse_args().揭示)
