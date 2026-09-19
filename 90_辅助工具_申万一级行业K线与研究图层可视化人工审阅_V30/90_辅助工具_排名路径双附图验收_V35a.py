"""排名路径公式边界、真实数据逐点复算及研究/回测两页集成验收。"""
from pathlib import Path
import hashlib
import json
import runpy
import sys
import numpy as np


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '验收结果_V35a'
阶段_输出.mkdir(exist_ok=True)
阶段_模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_排名路径持续性_V35a.py'))


def 阶段_公式验收():
    场景 = {
        '连续改善': ([20, 18, 16, 14], 100.0),
        '一次跳升后持平': ([20, 14, 14, 14], 100.0 / 3),
        '夹回落改善': ([20, 17, 18, 14], 100.0 * 6 * 8 / (3 * 26)),
        '连续退步': ([14, 16, 18, 20], -100.0),
        '完全持平': ([20, 20, 20, 20], 0.0),
    }
    for 名称, (排名, 预期) in 场景.items():
        结果 = 阶段_模块['阶段_计算单窗口'](排名, 3)
        assert np.isclose(结果['持续性分数'][-1], 预期), (名称, 结果['持续性分数'][-1], 预期)
    缺失 = 阶段_模块['阶段_计算单窗口']([20, np.nan, 16, 14], 3)
    assert np.isnan(缺失['持续性分数'][-1])
    研究目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01'
    V14目录 = 研究目录 / '排名持续性研究结果_V14'
    登记 = json.loads((V14目录 / '特征与候选登记_V14.json').read_text(encoding='utf-8'))
    排名目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_09_行业多周期涨幅排名图层_V01/排名结果_V02'
    字段集 = ['日均改善速度', '持续性分数', '改善日数', '退步日数', '持平日数']
    with np.load(V14目录 / '持续性特征与事件_V14.npz', allow_pickle=False) as V14:
        for 行业位, 行业 in enumerate(登记['行业']):
            数据 = json.loads((排名目录 / (行业['行业代码'] + '.json')).read_text(encoding='utf-8'))
            assert 数据['日期'] == 登记['日期']
            阶段_模块['阶段_计算排名路径持续性'](数据)
            for 窗口 in (3, 4, 5, 6):
                for 字段 in 字段集:
                    当前 = np.asarray(数据['日记录'][f'{窗口}日行业排名路径窗口{字段}'], float)
                    np.testing.assert_allclose(当前, V14[f'{窗口}/行业排名路径窗口{字段}'][行业位], equal_nan=True, atol=1e-12, rtol=0)
    return {'连续改善': True, '猛跳后持平受罚': True, '夹回落': True, '负向对称': True,
            '缺失不填充': True, 'V14全31行业五类字段逐点一致': True}


def 阶段_界面验收():
    from PyQt6 import QtCore, QtGui, QtWidgets
    import pyqtgraph as pg
    入口 = 阶段_目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_01_V30.py'
    sys.argv = [str(入口)]
    主模块 = runpy.run_path(str(入口))
    应用 = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    应用.setFont(QtGui.QFont('Microsoft YaHei', 9))
    窗口 = 主模块['阶段_主窗口']()
    窗口.resize(1500, 980)
    窗口.show()
    应用.processEvents()
    记录 = {}
    try:
        assert 窗口.windowTitle().endswith('V35a')
        两页图面 = []
        for 页号, 页 in enumerate([窗口.研究页, 窗口.回测页]):
            窗口.setCurrentIndex(页号)
            if 页号 == 1:
                页.行业选择.setCurrentIndex(页.行业选择.findData('801960.SI'))
            for 轴位, 控件 in 页.附图开关.items():
                控件.setChecked(轴位 in (10, 11))
            应用.processEvents()
            assert len(页.axs) == 12 and 页.附图开关[10].text().startswith('排名路径持续性')
            assert 页.附图开关[11].text().startswith('排名日均改善速度')
            开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
            图面 = getattr(页, '研究图面值', getattr(页, '图面数值', {}))
            曲线 = [对象 for 对象 in 页.axs[10].items if isinstance(对象, pg.PlotDataItem) and 对象.opts.get('name')]
            速度曲线 = [对象 for 对象 in 页.axs[11].items if isinstance(对象, pg.PlotDataItem) and 对象.opts.get('name')]
            assert {对象.opts['name'] for 对象 in 曲线} == {'3日持续性', '4日持续性', '5日持续性', '6日持续性'}
            assert {对象.opts['name'] for 对象 in 速度曲线} == {'3日改善速度', '4日改善速度', '5日改善速度', '6日改善速度'}
            for 窗口日 in (3, 4, 5, 6):
                名 = str(窗口日) + '日持续性'
                速度名 = str(窗口日) + '日改善速度'
                assert 名 in 开关 and 开关[名].isChecked() and 速度名 in 开关 and 开关[速度名].isChecked()
                排名 = np.asarray(getattr(页, '研究数据', 页.数据)['日记录']['官方行业六十日累计涨幅行业排名'], float)
                复算 = 阶段_模块['阶段_计算单窗口'](排名, 窗口日)
                np.testing.assert_allclose(图面[名], 复算['持续性分数'], equal_nan=True, atol=1e-12, rtol=0)
                np.testing.assert_allclose(图面[速度名], 复算['日均改善速度'], equal_nan=True, atol=1e-12, rtol=0)
            图面名 = [f'{窗口日}日{类型}' for 类型 in ('持续性', '改善速度') for 窗口日 in (3, 4, 5, 6)]
            两页图面.append({名: np.asarray(图面[名], float) for 名 in 图面名})
            有效 = np.flatnonzero(np.isfinite(图面['4日持续性']))
            t = int(有效[len(有效) // 2])
            页.axs[10].crosshair.update(QtCore.QPointF(t, float(图面['4日持续性'][t])))
            更新 = getattr(页, '更新读数', None) or 页.更新详情
            更新(t)
            应用.processEvents()
            assert '日均改善速度' in 页.吸附摘要.text() and '升/平/降' in 页.吸附摘要.text()
            速度有效 = np.flatnonzero(np.isfinite(图面['4日改善速度']))
            速度日 = int(速度有效[len(速度有效) // 2])
            页.axs[11].crosshair.update(QtCore.QPointF(速度日, float(图面['4日改善速度'][速度日])))
            更新(速度日)
            应用.processEvents()
            assert '日均改善速度' in 页.吸附摘要.text() and '升/平/降' in 页.吸附摘要.text()
            assert '排名路径' in 页.EMA摘要.text() and '速度' in 页.EMA摘要.text() and '持续' in 页.EMA摘要.text()
            完整读数 = getattr(页, '读数', None) or 页.详情
            assert '60日涨幅排名路径' in 完整读数.text()
            窗口.grab().save(str(阶段_输出 / ('研究页双附图_V35a.png' if 页号 == 0 else '回测页双附图_V35a.png')))
            记录['研究页' if 页号 == 0 else '回测页'] = {'两个并列附图各四条曲线': True, '逐点公式一致': True, '侧栏完整读数': True}
        for 名 in 两页图面[0]:
            np.testing.assert_allclose(两页图面[0][名], 两页图面[1][名], equal_nan=True, atol=1e-12, rtol=0)
        记录['两页同一行业逐点一致'] = True
    finally:
        窗口.close()
        应用.processEvents()
    return 记录


if __name__ == '__main__':
    冻结 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V09b/冻结入场清单_V09.csv'
    之前 = hashlib.sha256(冻结.read_bytes()).hexdigest()
    结果 = {'公式': 阶段_公式验收(), '界面': 阶段_界面验收()}
    assert hashlib.sha256(冻结.read_bytes()).hexdigest() == 之前
    结果['冻结V09入场清单未变'] = True
    (阶段_输出 / '排名路径双附图验收_V35a.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False, indent=2), flush=True)
