"""回测与研究指标同屏，在策略回测页切换十一轮结果。"""
from pathlib import Path
import json
import runpy
import sys
from functools import partial
import numpy as np
import pandas as pd
import finplot as 绘图
import pyqtgraph as 图形
from PyQt6 import QtCore, QtGui, QtWidgets

阶段_目录 = Path(__file__).resolve().parent
阶段_旧入口 = 阶段_目录.parent / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_V30/90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_02_V30.py'
阶段_研究模块 = runpy.run_path(str(阶段_旧入口))
阶段_界面 = 阶段_研究模块['阶段_界面']
阶段_回测配置 = {
    '首轮': {
        '名称': '首轮 V01', '字段前缀': '首轮回测', '清单文件': '回测清单_V01.json',
        '结果目录': 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_07_首轮交易规则回测_V01/回测结果_V01',
        '规则': '20日动量分数斜率>0且连续日数EMA20斜率>0'},
    '第二轮': {
        '名称': '第二轮 V02', '字段前缀': '第二轮回测', '清单文件': '回测清单_V02.json',
        '结果目录': 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_08_第二轮交易规则回测_V02/回测结果_V02',
        '规则': '20日动量分数斜率>0.1且连续日数EMA20斜率>0.1'},
    '第三轮': {
        '名称': '第三轮 V03', '类型': '入场研究', '规格': '排名转强候选', '事件数': 463,
        '规则': '排名由16—31名进入7—15名，25日回归斜率>0，25日质量分>0且改善，并且不超过历史90%分位',
        '结果文件': 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V03/全部入场事件与评价_V03.csv.gz'},
    '第四轮': {
        '名称': '第四轮 V04', '类型': '入场研究', '规格': '排名指数平滑转强候选', '事件数': 246,
        '规则': '20日涨幅排名EMA20从>15向上进入7—15（排名数值下降）；25日回归斜率>0，25日质量分正向改善且不超过历史90%分位',
        '结果文件': 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V04/全部入场事件与评价_V04.csv.gz'},
    '第五轮': {
        '名称': '第五轮 V05', '类型': '入场研究', '规格': '排名转强与指数平滑方向确认候选', '事件数': 384,
        '规则': '原始20日涨幅排名由16—31进入7—15，且排名EMA20数值下降；自身趋势及25日质量条件沿用V03',
        '结果文件': 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V05/全部入场事件与评价_V05.csv.gz'},
}
阶段_V06目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V06'
阶段_V06决策 = json.loads((阶段_V06目录 / 'V06选择与验收.json').read_text(encoding='utf-8'))
阶段_回测配置['第六轮'] = {'名称': '第六轮 V06', '类型': '入场研究', '规格': 阶段_V06决策['规格'], '事件数': 阶段_V06决策['事件数'], '规则': 阶段_V06决策['规则'], '结果文件': 阶段_V06目录 / '全部入场事件与评价_V06.csv.gz'}
阶段_V07目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V07b'
阶段_V07决策 = json.loads((阶段_V07目录 / 'V07选择与验收.json').read_text(encoding='utf-8'))
阶段_回测配置['第七轮'] = {'名称': '第七轮 V07', '类型': '入场研究', '规格': 阶段_V07决策['规格'], '事件数': 阶段_V07决策['事件数'], '规则': 阶段_V07决策['规则'], '结果文件': 阶段_V07目录 / '全部入场事件与评价_V07.csv.gz'}
阶段_V08目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V08'
阶段_V08决策 = json.loads((阶段_V08目录 / 'V08选择与验收.json').read_text(encoding='utf-8'))
阶段_回测配置['第八轮'] = {'名称': '第八轮 V08', '类型': '入场研究', '规格': 阶段_V08决策['规格'], '事件数': 阶段_V08决策['事件数'], '规则': 阶段_V08决策['规则'], '结果文件': 阶段_V08目录 / '全部入场事件与评价_V08.csv.gz'}
阶段_V09目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V09b'
阶段_V09决策 = json.loads((阶段_V09目录 / 'V09选择与验收.json').read_text(encoding='utf-8'))
阶段_回测配置['第九轮'] = {'名称': '第九轮 V09', '类型': '入场研究', '规格': 阶段_V09决策['规格'], '事件数': 阶段_V09决策['事件数'], '规则': 阶段_V09决策['规则'], '冻结状态': 阶段_V09决策['状态'], '结果文件': 阶段_V09目录 / '全部入场事件与评价_V09.csv.gz'}
阶段_V10目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V10'
阶段_V10决策 = json.loads((阶段_V10目录 / 'V10回测结果.json').read_text(encoding='utf-8'))
阶段_回测配置['第十轮'] = {'名称': '第十轮 V10', '类型': '入场研究', '规格': 阶段_V10决策['规格'], '事件数': 阶段_V10决策['事件数'], '规则': 阶段_V10决策['规则'], '冻结状态': 阶段_V10决策['状态'], '结果文件': 阶段_V10目录 / '全部入场事件与评价_V10.csv.gz'}
阶段_V11目录 = 阶段_目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_策略V11前十九名双EMA改善与温和动量'
阶段_V11决策 = json.loads((阶段_V11目录 / 'V11回测结果.json').read_text(encoding='utf-8'))
阶段_回测配置['第十一轮'] = {'名称': '第十一轮 V11', '类型': '入场研究', '规格': 阶段_V11决策['规格'], '事件数': 阶段_V11决策['事件数'], '规则': 阶段_V11决策['规则'], '冻结状态': 阶段_V11决策['状态'], '结果文件': 阶段_V11目录 / '全部入场事件与评价_V11.csv.gz'}
阶段_入场评价缓存 = {}


def 阶段_读结果(配置, 代码):
    return json.loads((配置['结果目录'] / (代码 + '.json')).read_text(encoding='utf-8'))


def 阶段_读取入场评价(配置):
    """读取第三轮首选规则的入场事件与既有多期限评价。"""
    名称 = 配置['名称']
    if 名称 in 阶段_入场评价缓存:
        return 阶段_入场评价缓存[名称]
    字段 = ['规格', '行业代码', '行业名称', '信号日期', '日期索引', '主评价保留', '二十日观察完整',
          '观察期', '每边费用', '模拟入场日期', '行业入场研究观察期扣费收益率',
          '行业入场研究观察期最大不利幅度', '行业入场研究观察期最大有利幅度',
          '行业入场研究相对同日行业收益差', '行业入场研究相对匹配对照收益差',
          '行业入场研究观察期正收益标记']
    路径 = 配置['结果文件']
    表 = pd.read_csv(路径, compression='gzip', usecols=字段)
    表 = 表.loc[(表['规格'] == 配置['规格'])
              & 表['主评价保留'].astype(str).str.casefold().eq('true')
              & np.isclose(pd.to_numeric(表['每边费用'], errors='coerce'), .001, atol=1e-12, rtol=0)].copy()
    表['日期索引'] = pd.to_numeric(表['日期索引'], errors='raise').astype(int)
    表['观察期'] = pd.to_numeric(表['观察期'], errors='raise').astype(int)
    if set(表['观察期']) != {1, 3, 5, 10, 20}:
        raise ValueError('第三轮评价必须包含1、3、5、10、20日五个观察期')
    主事件 = 表.loc[表['观察期'] == 10]
    if len(主事件) != 配置['事件数'] or 主事件.duplicated(['行业代码', '信号日期']).any():
        raise ValueError(f'{名称}事件数量或唯一性不符：{len(主事件)}')
    if 表.duplicated(['行业代码', '信号日期', '观察期']).any() or len(表) != 配置['事件数'] * 5:
        raise ValueError('第三轮事件的五个观察期必须一一对应且无重复')
    阶段_入场评价缓存[名称] = 表
    return 表


def 阶段_格式(值, 百分比=False):
    if 值 is None or (isinstance(值, (float, np.floating)) and not np.isfinite(值)):
        return '—'
    return f'{值:.2%}' if 百分比 else f'{值:.2f}'


def 阶段_斜率文字(序列, 位, 动量=False):
    if 位 < 1 or not all(值 is not None and np.isfinite(值) for 值 in [序列[位 - 1], 序列[位]]):
        return '不可计算（相邻交易日数据缺失或首日）'
    差 = 序列[位] - 序列[位 - 1]
    方向 = '上升' if 差 > 0 else '下降' if 差 < 0 else '持平'
    return f'{差:+.8g}（{方向}）' + (f'；图面日变化×100={差 * 100:+.8g}' if 动量 else ' 日/交易日')


def 阶段_吸附候选(页, 轴位, 日期位):
    轴 = 页.axs[轴位]
    数据 = getattr(页, '数据', None)
    if not 数据:
        return []
    if 轴位 == 0 and 'OHLC' in 数据:
        return [(名, float(价), float(轴.vb.yscale.invxform(价)))
                for 名, 价 in zip(['开盘', '最高', '最低', '收盘'], 数据['OHLC'][日期位])
                if 价 is not None and np.isfinite(价)]
    结果 = []
    for 线 in 轴.items:
        if not isinstance(线, 图形.PlotDataItem) or not 线.isVisible() or not 线.opts.get('name'):
            continue
        if 线.xData is None or 线.yData is None:
            continue
        横 = np.asarray(线.xData)
        索引 = np.flatnonzero(横 == 日期位)
        if not len(索引):
            continue
        纵 = float(线.yData[索引[0]])
        if np.isfinite(纵):
            结果.append((线.opts['name'], float(轴.vb.yscale.xform(纵)), 纵))
    return 结果


def 阶段_对齐日期范围(页):
    if getattr(页, '正在对齐日期', False):
        return
    页.正在对齐日期 = True
    状态 = [轴.vb.updating_linked for 轴 in 页.axs]
    try:
        范围 = 页.axs[0].vb.viewRange()[0]
        for 轴 in 页.axs:
            轴.vb.updating_linked = True
        for 轴 in 页.axs[1:]:
            if not np.allclose(轴.vb.viewRange()[0], 范围, atol=1e-9, rtol=0):
                轴.vb.setXRange(*范围, padding=0)
    finally:
        for 轴, 原状态 in zip(页.axs, 状态):
            轴.vb.updating_linked = 原状态
        页.正在对齐日期 = False


def 阶段_吸附更新(页, 轴位, 光标, point=None):
    数据 = getattr(页, '数据', None)
    if not 数据 or not 数据.get('日期'):
        return
    if 轴位 == 0:
        阶段_对齐日期范围(页)
    轴 = 页.axs[轴位]
    if point is not None:
        光标.x, 光标.y = point.x(), point.y()
    位 = max(0, min(len(数据['日期']) - 1, int(np.floor(光标.x + .5))))
    候选 = 阶段_吸附候选(页, 轴位, 位)
    光标.vline.setPos(位)
    光标.xtext.setText(数据['日期'][位])
    光标.xtext.setAnchor((0, 1))
    范围 = 轴.vb.viewRange()
    底部 = 轴.vb.mapSceneToView(QtCore.QPointF(轴.vb.sceneBoundingRect().left(), 轴.vb.sceneBoundingRect().bottom() - 3)).y()
    光标.xtext.setPos(位, 底部)
    # 日期有效但所有曲线缺失时，仅显示日期，不用鼠标空白值冒充指标。
    if not 候选:
        光标.hline.hide()
        光标.ytext.setText('该日无可吸附的有效数据')
        光标.ytext.setPos(位, np.mean(范围[1]))
        光标.吸附结果 = {'日期序号': 位, '名称': None, '数值': None}
        光标.吸附点.hide()
        侧栏文字 = '该日无可吸附的有效数据'
    else:
        名, 值, 纵 = min(候选, key=lambda 项: abs(项[2] - 光标.y))
        光标.clamp_x, 光标.clamp_y = 位, 纵
        光标.hline.show()
        光标.hline.setPos(纵)
        文字 = f'{名}  {值:.8g}'
        文字 = 阶段_界面['阶段_统一吸附文字'](页, 轴位, 名, 位) or 文字
        光标.ytext.setText(文字)
        场景位置 = 轴.vb.mapViewToScene(QtCore.QPointF(位, 纵))
        中心 = 轴.vb.sceneBoundingRect().center()
        光标.ytext.setAnchor((1 if 场景位置.x() > 中心.x() else 0, 1 if 场景位置.y() > 中心.y() else 0))
        光标.ytext.setPos(位, 纵)
        if 光标.吸附点.scene() is None:
            轴.addItem(光标.吸附点, ignoreBounds=True)
        光标.吸附点.setData([位], [纵])
        光标.吸附点.show()
        光标.吸附结果 = {'日期序号': 位, '名称': 名, '数值': 值}
        侧栏文字 = 文字
    # 图内只保留十字线、日期与吸附点，完整数值统一进入右侧窄栏。
    光标.ytext.hide()
    更新侧栏 = not getattr(页, '正在鼠标联动', False) or 轴位 == getattr(页, '光标来源轴位', 轴位)
    if 更新侧栏:
        标题 = 轴.titleLabel.text
        页.光标侧栏吸附文字 = 数据['日期'][位] + ('\n' + 标题 if 标题 else '') + '\n' + 侧栏文字
        页.当前吸附名称 = 名 if 候选 else None
        页.当前吸附轴位 = 轴位
        if hasattr(页, '更新读数'):
            页.更新读数(位)
        else:
            页.更新详情(位)


阶段_原鼠标更新 = 绘图._mouse_moved


def 阶段_鼠标联动(页, 视框, 事件):
    if not getattr(页, '启用数据吸附', False):
        return 阶段_原鼠标更新(页, 视框, 事件)
    if getattr(页, 'closing', False):
        return
    元数据 = 绘图.master_data[页].get(视框)
    if 元数据 is None:
        return
    if not 事件:
        事件 = 元数据['last_mouse_evs']
    if not 事件:
        return
    元数据['last_mouse_evs'] = 事件
    阶段_对齐日期范围(页)
    场景点 = 事件[-1]
    来源点 = 视框.mapSceneToView(场景点)
    # 各图纵轴宽度/视域边缘可能不同，日期只能由鼠标所在图确定一次。
    横 = 来源点.x()
    页.光标来源轴位 = next((位 for 位, 轴 in enumerate(页.axs) if 轴.vb is 视框), 0)
    页.正在鼠标联动 = True
    try:
        for 轴 in 页.axs:
            if 轴.isVisible() and 轴.crosshair:
                纵 = 轴.vb.mapSceneToView(场景点).y()
                轴.crosshair.update(QtCore.QPointF(横, 纵))
    finally:
        页.正在鼠标联动 = False


def 阶段_安装吸附(页):
    页.启用数据吸附 = True
    页.鼠标联动回调 = []
    for 位, 轴 in enumerate(页.axs):
        光标 = 轴.crosshair
        光标.infos.clear()
        光标.ytext.hide()
        光标.ytext.setColor('#263e50')
        光标.xtext.setColor('#263e50')
        光标.ytext.fill = 图形.mkBrush('#ffffffdd')
        光标.吸附点 = 图形.ScatterPlotItem(size=8, pen=图形.mkPen('#2c5272', width=1.5), brush=图形.mkBrush('#ffffff'))
        光标.吸附点.setZValue(60)
        光标.update = partial(阶段_吸附更新, 页, 位, 光标)
        元数据 = 绘图.master_data[页].get(轴.vb)
        if 元数据 is not None:
            元数据['proxymm'].disconnect()
            回调 = partial(阶段_鼠标联动, 页, 轴.vb)
            页.鼠标联动回调.append(回调)
            元数据['proxymm'] = 图形.SignalProxy(轴.ax_widget.scene().sigMouseMoved, rateLimit=60, slot=回调)
    # 缩放和平移触发的光标刷新也使用相同日期分派；仅修改本进程。
    绘图._mouse_moved = 阶段_鼠标联动


class 阶段_回测页(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.title, self.closing, self.show_maximized = '策略回测', False, False
        self.偏好名称 = '策略回测'
        self.偏好保存启用 = not 阶段_研究模块['阶段_参数'].验收
        布局 = QtWidgets.QVBoxLayout(self)
        工具栏 = QtWidgets.QHBoxLayout()
        工具栏.addWidget(QtWidgets.QLabel('轮次'))
        self.轮次选择 = QtWidgets.QComboBox()
        for 键, 配置 in 阶段_回测配置.items():
            self.轮次选择.addItem(配置['名称'], 键)
        self.轮次选择.setCurrentIndex(self.轮次选择.findData('第二轮'))
        工具栏.addWidget(self.轮次选择)
        self.配置 = 阶段_回测配置[self.轮次选择.currentData()]
        self.清单 = json.loads((self.配置['结果目录'] / self.配置['清单文件']).read_text(encoding='utf-8'))
        工具栏.addWidget(QtWidgets.QLabel('行业'))
        self.行业选择 = QtWidgets.QComboBox()
        self.行业选择.addItem('全行业组合 · 31个初始等额独立账户', '全行业组合')
        for 行 in self.清单['行业']:
            self.行业选择.addItem(行['行业名称'] + ' · ' + 行['行业代码'], 行['行业代码'])
        工具栏.addWidget(self.行业选择)
        工具栏.addWidget(QtWidgets.QLabel('成本'))
        self.成本选择 = QtWidgets.QComboBox()
        for 基点 in [0, 5, 10, 20]:
            self.成本选择.addItem(f'每边 {基点} 基点', str(基点))
        self.成本选择.setCurrentIndex(2)
        工具栏.addWidget(self.成本选择)
        self.全年 = QtWidgets.QPushButton('查看全期')
        工具栏.addWidget(self.全年)
        工具栏.addStretch()
        布局.addLayout(工具栏)
        self.附图开关 = {}
        for 序号, 名称 in enumerate(阶段_研究模块['阶段_附图名称'], 1):
            项 = QtWidgets.QCheckBox(名称)
            项.setChecked(序号 >= 4)
            self.附图开关[序号] = 项
        self.明细显示 = QtWidgets.QCheckBox('显示明细面板')
        self.明细显示.setChecked(False)
        self.读数显示 = QtWidgets.QCheckBox('显示光标读数')
        self.读数显示.setChecked(True)
        self.研究曲线开关 = {}
        for 名 in ['大权重组', '小权重组', '官方行业', '5日均线', '20日均线', '60日均线', '价格EMA20', '价格EMA60',
                '20日质量分', '24日质量分', '25日质量分', '60日质量分',
                '5日乖离率', '20日乖离率', '60日乖离率',
                '5日乖离率EMA5', '20日乖离率EMA20', '60日乖离率EMA60',
                '5日波动趋势', '20日波动趋势', '60日波动趋势',
                '行业排名', '动量排名EMA5', '动量排名EMA20', '动量排名EMA60',
                '10日涨幅排名', '20日涨幅排名', '60日涨幅排名', 'EMA10', 'EMA20', 'EMA60',
                '3日持续性', '4日持续性', '5日持续性', '6日持续性',
                '3日改善速度', '4日改善速度', '5日改善速度', '6日改善速度', '累计涨幅×R²得分×100', '累计涨幅×R²得分行业排名']:
            控件 = QtWidgets.QCheckBox(名)
            控件.setChecked(True)
            self.研究曲线开关[名] = 控件
        self.口径提示 = QtWidgets.QLabel()
        self.口径提示.setWordWrap(True)
        说明 = QtWidgets.QLabel('2014-01-02—2022-12-30 ｜ 收盘信号→下一交易日开盘成交 ｜ ▲买入 / ▼卖出 ｜ 行业价格指数模拟，非ETF实盘收益')
        说明.setWordWrap(True)
        self.规则说明 = 说明
        self.指标 = QtWidgets.QLabel()
        self.指标.setWordWrap(False)
        self.指标.setMinimumWidth(0)
        self.指标.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        self.指标.setStyleSheet('QLabel { background:#eef3f7; padding:4px; font-size:12px; }')
        布局.addWidget(self.指标)
        self.axs = 绘图.create_plot_widget(self, rows=14, init_zoom_periods=220)
        self.分隔 = QtWidgets.QSplitter(QtCore.Qt.Orientation.Vertical)
        阶段_研究模块['阶段_建立附图容器'](self)
        self.分隔.setChildrenCollapsible(False)
        self.滚动区 = QtWidgets.QScrollArea()
        self.滚动区.setWidgetResizable(True)
        self.滚动区.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.滚动区.setWidget(self.分隔)
        布局.addWidget(self.滚动区, 1)
        self.读数 = QtWidgets.QLabel('选择成交记录可定位K线；滚轮缩放、拖动平移，三图时间同步。')
        self.读数.setWordWrap(True)
        self.明细页 = QtWidgets.QTabWidget()
        self.成交表 = QtWidgets.QTableWidget()
        self.成交表.setColumnCount(7)
        self.成交表.setHorizontalHeaderLabels(['成交日期', '买卖', '成交价', '信号日期', '触发原因', '成交费用', '成交额'])
        self.成交表.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.成交表.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.成交表.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.成交表.horizontalHeader().setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.明细页.addTab(self.成交表, '成交明细 · 选中定位K线')
        self.统计表 = QtWidgets.QTableWidget()
        self.统计表.setColumnCount(2)
        self.统计表.setHorizontalHeaderLabels(['检验指标', '结果'])
        self.统计表.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.统计表.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.明细页.addTab(self.统计表, '完整绩效指标')
        self.年度表 = QtWidgets.QTableWidget()
        self.年度表.setColumnCount(3)
        self.年度表.setHorizontalHeaderLabels(['年份', '策略收益', '买入持有收益'])
        self.年度表.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.年度表.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.明细页.addTab(self.年度表, '年度收益')
        self.对比表 = QtWidgets.QTableWidget()
        对比版本 = ['V05', 'V06', 'V07', 'V08', 'V09', 'V10', 'V11']
        self.对比表.setColumnCount(22)
        self.对比表.setHorizontalHeaderLabels(['期限'] + [版本 + 指标 for 指标 in ['正收益', '扣费收益', '相对匹配'] for 版本 in 对比版本])
        self.对比表.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.对比表.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        比较路径 = 阶段_回测配置['第七轮']['结果文件'].parent / 'V03至V07同口径比较_V07.csv'
        V08比较路径 = 阶段_回测配置['第八轮']['结果文件'].parent / 'V07与V08同口径比较_V08.csv'
        V09比较路径 = 阶段_回测配置['第九轮']['结果文件'].parent / 'V07与V09同口径比较_V09.csv'
        V10比较路径 = 阶段_回测配置['第十轮']['结果文件'].parent / 'V09与V10同口径比较_V10.csv'
        V11比较路径 = 阶段_回测配置['第十一轮']['结果文件'].parent / 'V09_V10与V11同口径比较_V11.csv'
        V11比较 = pd.read_csv(V11比较路径).loc[lambda x: x['版本'].eq('候选V11')].copy()
        V11比较['版本'] = 'V11'
        比较 = pd.concat([
            pd.read_csv(比较路径),
            pd.read_csv(V08比较路径).loc[lambda x: x['版本'].eq('V08')],
            pd.read_csv(V09比较路径).loc[lambda x: x['版本'].eq('V09')],
            pd.read_csv(V10比较路径).loc[lambda x: x['版本'].eq('V10')],
            V11比较,
        ], ignore_index=True)
        比较 = 比较[比较['时间区间'].eq('2018—2022') & 比较['每边费用'].eq(.001)]
        self.对比表.setRowCount(5)
        for 行号, 期 in enumerate([1, 3, 5, 10, 20]):
            两轮 = 比较[比较['观察期'].eq(期)].set_index('版本')
            值集 = [f'{期}日'] + [阶段_格式(两轮.loc[版, 名], True) for 名 in ['行业入场研究正收益事件比例', '行业入场研究平均扣费收益率', '行业入场研究平均相对匹配对照收益差'] for 版 in 对比版本]
            for 列号, 值 in enumerate(值集):
                self.对比表.setItem(行号, 列号, QtWidgets.QTableWidgetItem(值))
        样本数 = {版: int(比较[(比较['版本'].eq(版)) & (比较['观察期'].eq(10))]['行业入场研究有效事件数'].iloc[0]) for 版 in 对比版本}
        self.对比表.setToolTip(f"2018—2022，各版20日观察完整样本，每边10基点；V05为{样本数['V05']}次、V06为{样本数['V06']}次、V07为{样本数['V07']}次、V08为{样本数['V08']}次、V09为{样本数['V09']}次、V10为{样本数['V10']}次、V11为{样本数['V11']}次。历史追加检验。")
        self.明细页.addTab(self.对比表, 'V05至V11对比')
        self.明细页.setMaximumHeight(220)
        self.明细页.setMinimumHeight(150)
        self.明细显示.toggled.connect(lambda _显示: self.应用面板显示())
        self.读数显示.toggled.connect(lambda _显示: self.应用面板显示())
        self.应用面板显示()
        self.行业选择.setCurrentIndex(max(1, self.行业选择.findData('801960.SI')))
        self.轮次选择.setCurrentIndex(self.轮次选择.findData('第十一轮'))
        # 经lambda桥接中文方法，避免当前PyQt在直接注册中文动态槽时崩溃。
        self.行业选择.currentIndexChanged.connect(lambda _序号: self.更新())
        self.成本选择.currentIndexChanged.connect(lambda _序号: self.更新())
        self.轮次选择.currentIndexChanged.connect(lambda _序号: self.更新())
        self.全年.clicked.connect(lambda: self.axs[0].vb.setXRange(-.5, len(self.数据['日期']) - .5, padding=0))
        self.成交表.itemSelectionChanged.connect(lambda: self.定位成交())
        for 项 in self.附图开关.values():
            项.toggled.connect(lambda _选中: self.应用附图显示())
        for 项 in self.研究曲线开关.values():
            项.toggled.connect(lambda _选中: self.应用研究曲线())
        for 项 in [self.乖离选择, self.连续选择, self.动量选择]:
            项.currentIndexChanged.connect(lambda _序号: self.切换研究口径())
        self.排名趋势选择.currentIndexChanged.connect(lambda _序号: self.应用研究曲线())
        self.更新()
        阶段_界面['阶段_安装紧凑页面'](self, 布局, 工具栏)

    def 应用面板显示(self):
        if hasattr(self, '明细窗口'):
            self.明细窗口.setVisible(self.明细显示.isChecked())
        if hasattr(self, '底部读数'):
            self.底部读数.setVisible(self.读数显示.isChecked())

    def 更新(self, *_):
        self.光标侧栏吸附文字 = '移动光标查看当前曲线数值。'
        self.配置 = 阶段_回测配置[self.轮次选择.currentData()]
        self.第三轮模式 = self.配置.get('类型') == '入场研究'
        if self.第三轮模式 and self.成本选择.currentData() != '10':
            self.成本选择.blockSignals(True)
            self.成本选择.setCurrentIndex(self.成本选择.findData('10'))
            self.成本选择.blockSignals(False)
        self.成本选择.setEnabled(not self.第三轮模式)
        if self.第三轮模式:
            self.更新第三轮()
            return
        self.字段前缀 = self.配置['字段前缀']
        self.规则说明.setText('2014-01-02—2022-12-30 ｜ 收盘信号→下一交易日开盘成交 ｜ ▲买入 / ▼卖出 ｜ 行业价格指数模拟，非ETF实盘收益')
        self.成交表.setHorizontalHeaderLabels(['成交日期', '买卖', '成交价', '信号日期', '触发原因', '成交费用', '成交额'])
        self.明细页.setTabText(0, '成交明细 · 选中定位K线')
        self.明细页.setTabText(1, '完整绩效指标')
        self.明细页.setTabText(2, '年度收益')
        self.年度表.setHorizontalHeaderLabels(['年份', '策略收益', '买入持有收益'])
        self.数据 = 阶段_读结果(self.配置, self.行业选择.currentData())
        self.研究数据 = None
        if 'OHLC' in self.数据:
            self.研究数据 = 阶段_研究模块['阶段_读取'](self.数据['行业代码'] + '.json')
            if self.研究数据['日期'] != self.数据['日期']:
                raise ValueError('研究指标与回测日期不一致')
            np.testing.assert_allclose(self.研究数据['OHLC'], self.数据['OHLC'])
        self.日期 = pd.to_datetime(self.数据['日期'])
        self.当前 = self.数据['情景'][self.成本选择.currentData()]
        self.成交 = self.当前['成交']
        for 轴 in self.axs:
            轴.reset()
        self.标记 = {}
        if 'OHLC' in self.数据:
            价格 = np.asarray(self.数据['OHLC'], float)
            帧 = pd.DataFrame({'日期': self.日期, '开盘': 价格[:, 0], '收盘': 价格[:, 3], '最高': 价格[:, 1], '最低': 价格[:, 2]})
            self.蜡烛 = 绘图.candlestick_ochl(帧, ax=self.axs[0])
            for 方向, 样式, 颜色 in [('买入', '^', '#df483c'), ('卖出', 'v', '#258557')]:
                值 = np.full(len(self.日期), np.nan)
                for 笔 in self.成交:
                    if 笔['方向'] == 方向:
                        值[笔['成交序号']] = 笔['成交价格']
                self.标记[方向] = 绘图.plot(self.日期, 值, ax=self.axs[0], style=样式, color=颜色, width=2, legend=方向 + ' · 次日开盘')
                self.标记[方向].setSymbolSize(11)
            self.axs[0].setTitle(self.数据['行业名称'] + ' · 日K与实际买卖点（红▲买入、绿▼卖出）', size='10pt')
        else:
            绘图.plot(self.日期, np.asarray(self.当前['持仓']) * 100, ax=self.axs[0], color='#8b65bd', legend='持仓行业占比 %')
            self.axs[0].setTitle('全行业组合 · 持仓行业占比（选择具体行业可看K线买卖点）', size='10pt')
        self.绘制研究指标()
        绩效 = self.当前['绩效']
        百分项 = ['累计收益率', '年化收益率', '最大回撤', '交易胜率', '持仓时间占比']
        摘要 = [名 + ' ' + 阶段_格式(绩效[名], True) for 名 in 百分项]
        摘要 += ['夏普 ' + 阶段_格式(绩效['夏普比率']), '完成交易 ' + str(绩效['完成交易次数']), '期末持仓 ' + str(绩效['期末未平仓笔数'])]
        self.指标.setText(self.配置['名称'] + '  ｜  ' + '  ｜  '.join(摘要[:3] + 摘要[5:7]))
        self.指标.setToolTip('  ｜  '.join(摘要))
        self.成交表.blockSignals(True)
        self.成交表.setRowCount(len(self.成交))
        for 序号, 笔 in enumerate(self.成交):
            for 列, 键 in enumerate(['成交日期', '方向', '成交价格', '信号日期', '触发原因',
                    self.字段前缀 + '成交费用', self.字段前缀 + '成交额']):
                值 = 笔[键]
                项 = QtWidgets.QTableWidgetItem(f'{值:.6f}' if isinstance(值, float) else str(值))
                if 列 == 1:
                    项.setForeground(QtGui.QColor('#df483c' if 值 == '买入' else '#258557'))
                self.成交表.setItem(序号, 列, 项)
        self.成交表.blockSignals(False)
        self.明细页.setCurrentIndex(0 if 'OHLC' in self.数据 else 1)
        self.统计表.setRowCount(len(绩效))
        for 行, (名, 值) in enumerate(绩效.items()):
            self.统计表.setItem(行, 0, QtWidgets.QTableWidgetItem(名))
            文 = str(值) if isinstance(值, (str, int)) else 阶段_格式(值, any(字 in 名 for 字 in ['收益率', '胜率', '占比', '波动率']) or 名 == '最大回撤')
            self.统计表.setItem(行, 1, QtWidgets.QTableWidgetItem(文))
        self.年度表.setRowCount(len(self.当前['年度收益']))
        for 行, 项 in enumerate(self.当前['年度收益']):
            for 列, 文 in enumerate([项['期间'][:4], 阶段_格式(项['策略收益率'], True), 阶段_格式(项['基准收益率'], True)]):
                self.年度表.setItem(行, 列, QtWidgets.QTableWidgetItem(文))
        绘图.refresh()
        self.axs[0].vb.setXRange(max(0, len(self.日期) - 220), len(self.日期) - 1, padding=0)
        self.应用附图显示()
        self.更新读数(len(self.日期) - 1)

    def 更新第三轮(self):
        if self.行业选择.currentData() == '全行业组合':
            self.行业选择.blockSignals(True)
            self.行业选择.setCurrentIndex(1)
            self.行业选择.blockSignals(False)
        代码 = self.行业选择.currentData()
        self.研究数据 = 阶段_研究模块['阶段_读取'](代码 + '.json')
        self.数据 = {
            '日期': self.研究数据['日期'], 'OHLC': self.研究数据['OHLC'],
            '行业代码': 代码, '行业名称': self.研究数据['行业']['行业名称']}
        self.日期 = pd.to_datetime(self.数据['日期'])
        if hasattr(self, '当前'):
            del self.当前
        表 = 阶段_读取入场评价(self.配置)
        self.入场条件 = {}
        if self.轮次选择.currentData() in ('第四轮', '第五轮', '第六轮', '第七轮', '第八轮', '第九轮', '第十轮', '第十一轮'):
            条件表 = pd.read_csv(self.配置['结果文件'].parent / ('入场信号当时条件_' + self.配置['名称'].split()[-1] + '.csv'))
            self.入场条件 = {行['信号日期']: 行 for 行 in 条件表[条件表['行业代码'].eq(代码)].to_dict('records')}
        行业表 = 表.loc[表['行业代码'] == 代码]
        主表 = 行业表.loc[行业表['观察期'] == 10].sort_values('日期索引')
        价格 = np.asarray(self.数据['OHLC'], float)
        self.第三轮入场, self.第三轮信号, self.成交 = {}, {}, []
        标记值 = np.full(len(self.日期), np.nan)
        for _, 主行 in 主表.iterrows():
            信号位 = int(主行['日期索引'])
            入场位 = 信号位 + 1
            if not 0 <= 信号位 < len(self.日期) - 1:
                raise ValueError(f'{代码}第三轮信号索引越界：{信号位}')
            if self.数据['日期'][信号位] != 主行['信号日期'] or self.数据['日期'][入场位] != 主行['模拟入场日期']:
                raise ValueError(f"{代码}第三轮事件日期未与K线对齐：{主行['信号日期']}")
            开, 高, 低, 收 = 价格[入场位]
            标记值[入场位] = 低 - max((高 - 低) * .45, abs(收) * .004)
            各期 = 行业表.loc[行业表['信号日期'] == 主行['信号日期']].set_index('观察期')
            事件 = {
                '成交序号': 入场位, '成交日期': 主行['模拟入场日期'], '方向': '入场',
                '成交价格': float(开), '信号日期': 主行['信号日期'], '触发原因': self.配置['规格'],
                '10日扣费收益': float(主行['行业入场研究观察期扣费收益率']),
                '10日相对匹配': float(主行['行业入场研究相对匹配对照收益差']),
                '各期限': {int(期): {
                    '扣费收益': float(行['行业入场研究观察期扣费收益率']),
                    '正收益': bool(行['行业入场研究观察期正收益标记']),
                    '最大不利': float(行['行业入场研究观察期最大不利幅度']),
                    '最大有利': float(行['行业入场研究观察期最大有利幅度'])}
                    for 期, 行 in 各期.iterrows()}}
            self.成交.append(事件)
            self.第三轮入场[入场位] = 事件
            self.第三轮信号[信号位] = 事件
        for 轴 in self.axs:
            轴.reset()
        帧 = pd.DataFrame({'日期': self.日期, '开盘': 价格[:, 0], '收盘': 价格[:, 3], '最高': 价格[:, 1], '最低': 价格[:, 2]})
        self.蜡烛 = 绘图.candlestick_ochl(帧, ax=self.axs[0])
        入场线 = 绘图.plot(self.日期, 标记值, ax=self.axs[0], style='^', color='#7a3db8',
                       width=2, legend=self.配置['名称'] + '入场 · 次日开盘', connect='finite')
        入场线.setSymbolSize(12)
        入场线.setSymbolPen(图形.mkPen('#5b238a', width=1.4))
        入场线.setSymbolBrush(图形.mkBrush('#a65ad4'))
        入场线.setZValue(40)
        self.标记 = {'入场': 入场线}
        self.axs[0].setTitle(self.数据['行业名称'] + ' · ' + self.配置['名称'] + '入场点（紫▲为信号次日开盘）', size='10pt')
        self.绘制研究指标()
        主评价 = 表.loc[(表['观察期'] == 10) & 表['二十日观察完整'].astype(bool)
                    & (pd.to_datetime(表['信号日期']) >= pd.Timestamp('2018-01-01'))]
        胜率 = 主评价['行业入场研究观察期正收益标记'].mean()
        收益 = 主评价['行业入场研究观察期扣费收益率'].mean()
        相对 = 主评价['行业入场研究相对匹配对照收益差'].mean()
        状态文字 = '  ｜  已冻结' if self.配置.get('冻结状态') == '用户已确认冻结' else ''
        self.指标.setText(f"{self.配置['名称']}{状态文字}  ｜  当前行业入场 {len(self.成交)} 次  ｜  主评价全行业 {len(主评价)} 次  ｜  10日正收益 {胜率:.2%}  ｜  平均扣费收益 {收益:.2%}  ｜  相对匹配 {阶段_格式(相对, True)}")
        期限摘要 = []
        for 期限 in [1, 3, 5, 10, 20]:
            分组 = 表.loc[(表['观察期'] == 期限) & 表['二十日观察完整'].astype(bool)
                       & (pd.to_datetime(表['信号日期']) >= pd.Timestamp('2018-01-01'))]
            期限摘要.append(f"{期限}日：正收益{分组['行业入场研究观察期正收益标记'].mean():.2%}，平均扣费收益{分组['行业入场研究观察期扣费收益率'].mean():+.2%}")
        self.指标.setToolTip('主评价2018—2022（历史分段，不是新独立样本）；每边10基点\n' + '\n'.join(期限摘要))
        self.规则说明.setText(self.配置['名称'] + ' ｜ 仅研究入场时机 ｜ 紫▲为T日收盘信号后的下一交易日开盘入场 ｜ 当前没有持仓、退出、卖出点或净值曲线')
        self.成交表.blockSignals(True)
        self.成交表.setHorizontalHeaderLabels(['入场日期', '事件', '开盘价', '信号日期', '规则', '10日扣费收益', '10日相对匹配'])
        self.成交表.setRowCount(len(self.成交))
        for 序号, 事件 in enumerate(self.成交):
            值集 = [事件['成交日期'], '入场', f"{事件['成交价格']:.2f}", 事件['信号日期'],
                  事件['触发原因'], f"{事件['10日扣费收益']:.2%}", 阶段_格式(事件['10日相对匹配'], True)]
            for 列, 值 in enumerate(值集):
                项 = QtWidgets.QTableWidgetItem(str(值))
                if 列 == 1:
                    项.setForeground(QtGui.QColor('#7a3db8'))
                self.成交表.setItem(序号, 列, 项)
        self.成交表.blockSignals(False)
        self.明细页.setTabText(0, '入场事件 · 选中定位K线')
        self.明细页.setTabText(1, '入场评价')
        self.明细页.setTabText(2, '逐年入场评价')
        统计 = [('当前行业全期入场事件数', len(self.成交)), ('主评价全行业入场事件数', len(主评价)),
              ('主评价10日正收益比例', 胜率), ('主评价10日平均扣费收益率', 收益),
              ('主评价10日相对匹配收益差', 相对)]
        self.统计表.setRowCount(len(统计))
        for 行号, (名称, 值) in enumerate(统计):
            self.统计表.setItem(行号, 0, QtWidgets.QTableWidgetItem(名称))
            self.统计表.setItem(行号, 1, QtWidgets.QTableWidgetItem(阶段_格式(值, True) if isinstance(值, float) else str(值)))
        主表 = 主表.assign(年份=主表['信号日期'].astype(str).str[:4])
        年表 = 主表.groupby('年份').agg(事件数=('信号日期', 'size'), 平均收益=('行业入场研究观察期扣费收益率', 'mean')).reset_index()
        self.年度表.setHorizontalHeaderLabels(['年份', '入场事件数', '10日平均扣费收益'])
        self.年度表.setRowCount(len(年表))
        for 行号, 行 in 年表.iterrows():
            for 列, 值 in enumerate([行['年份'], str(int(行['事件数'])), f"{行['平均收益']:.2%}"]):
                self.年度表.setItem(行号, 列, QtWidgets.QTableWidgetItem(值))
        self.明细页.setCurrentIndex(0)
        绘图.refresh()
        self.axs[0].vb.setXRange(max(0, len(self.日期) - 220), len(self.日期) - 1, padding=0)
        self.应用附图显示()
        self.更新读数(len(self.日期) - 1)

    def 研究数值(self):
        return 阶段_研究模块['阶段_附图数值'](self.研究数据, self.乖离选择.currentData(),
            self.连续选择.currentData(), self.动量选择.currentData())

    def 绘制研究指标(self):
        self.研究图线 = {}
        self.研究图面值 = {}
        self.研究图层对象 = []
        for 轴位, 名, 值, 色, 条件, 虚线 in self.研究数值():
            线 = 绘图.plot(self.日期, 值, ax=self.axs[轴位], color=色, width=1.3, legend=名, connect='finite')
            if 虚线:
                线.setPen(图形.mkPen(色, width=(1.5 if 名 == '连续日数EMA趋势' else 1), style=QtCore.Qt.PenStyle.DashLine))
            self.研究图线[名] = (线, 条件, 轴位)
            self.研究图面值[名] = 值
        if self.研究数据 is not None:
            波动图层 = 阶段_研究模块['阶段_创建波动状态图层'](self, self.研究数据)
            self.研究图面值.update(波动图层['数值'])
            self.研究图层对象.extend(波动图层['对象'])
            for 名, 线 in 波动图层['图线'].items():
                self.研究图线[名] = (线, (名,), 8)
        for 轴位 in [2, 4, 7, 9, 10, 11, 12]:
            self.axs[轴位].addItem(图形.InfiniteLine(pos=0, angle=0, pen=图形.mkPen('#aab3b9', style=QtCore.Qt.PenStyle.DashLine)))
        self.更新研究标题()
        self.应用研究曲线()

    def 更新研究标题(self):
        self.axs[1].setTitle('三条价格线 · 当天权重分组，缺失涨跌幅按0', size='10pt')
        模式 = '3日指数平滑趋势' if self.乖离选择.currentData() == '平滑' else '原始数值'
        self.axs[2].setTitle(f'官方行业5 / 20 / 60日乖离率 · {模式} · %', size='10pt')
        周期 = self.连续选择.currentData()
        self.axs[3].setTitle(f'共同在{周期}日均线上方 · 已连续日数与EMA{周期}趋势', size='10pt')
        窗口 = self.动量选择.currentData()
        self.axs[4].setTitle(f'{窗口}日对数价格回归动量 · 分数×100（非预期收益）', size='10pt')
        self.axs[5].setTitle(f'{窗口}日对数回归动量 · 行业排名与EMA5 / EMA20 / EMA60（第1名在上）', size='10pt')
        self.axs[12].setTitle(阶段_研究模块['阶段_累计涨幅动量模块']['阶段_标题'](窗口), size='10pt')
        self.axs[13].setTitle(阶段_研究模块['阶段_累计涨幅动量排名模块']['阶段_标题'](窗口), size='10pt')
        self.axs[13].vb.invertY(True)
        self.axs[13].vb.setYRange(0.5, 31.5, padding=0)
        self.axs[5].vb.invertY(True)
        self.axs[6].setTitle('全行业涨幅排名 · 10日 / 20日 / 60日（第1名在上）', size='10pt')
        self.axs[6].vb.invertY(True)
        self.axs[7].setTitle('风险调整趋势质量分数 · 20日 / 24日 / 25日 / 60日', size='10pt')
        self.axs[9].setTitle('资金流向 · 当日成分加权净额（数据库原单位）', size='10pt')
        self.axs[8].setTitle(阶段_研究模块['阶段_波动模块']['阶段_波动标题'], size='10pt')
        self.axs[10].setTitle(阶段_研究模块['阶段_排名路径模块']['阶段_排名路径标题'], size='10pt')
        self.axs[10].vb.setYRange(-105, 105, padding=0)
        self.axs[11].setTitle(阶段_研究模块['阶段_排名路径模块']['阶段_排名速度标题'], size='10pt')
        不一致 = 周期 != 20 or 窗口 != 20
        if self.第三轮模式:
            self.口径提示.setText(self.配置['名称'] + '：' + self.配置['规则'] + '。附图周期切换不改变信号。')
        else:
            self.口径提示.setText(
                '展示口径已切换；买卖点和收益仍来自' + self.配置['名称'] + '固定规则：' + self.配置['规则'] + '。'
                if 不一致 else '研究附图与买卖点日期联动；' + self.配置['名称'] + '固定规则：' + self.配置['规则'] + '。')
        阶段_界面['阶段_刷新页面'](self)
        self.口径提示.setStyleSheet('color:#a35612;' if 不一致 else 'color:#54656f;')

    def 切换研究口径(self):
        if not hasattr(self, '研究图线'):
            return
        范围 = self.axs[0].vb.viewRange()[0]
        for 轴位, 名, 值, 色, 条件, 虚线 in self.研究数值():
            线 = self.研究图线[名][0]
            线.update_data(pd.DataFrame({'日期': self.日期, '数值': 值}), gfx=False)
            线.update_gfx()
            self.研究图面值[名] = 值
        self.更新研究标题()
        self.应用研究曲线()
        self.axs[0].vb.setXRange(*范围, padding=0)
        for 轴 in self.axs[1:]:
            轴.vb.update_y_zoom(*范围)
        self.更新读数(getattr(self, '读数序号', len(self.日期) - 1))

    def 应用研究曲线(self):
        模式 = self.排名趋势选择.currentIndex()
        for 名, (线, 条件, 轴位) in getattr(self, '研究图线', {}).items():
            显示 = all(self.研究曲线开关[项].isChecked() for 项 in 条件)
            if 轴位 == 6:
                显示 = 显示 and (模式 == 2 or 名.startswith('EMA') == (模式 == 1))
            线.setVisible(显示)
        for 对象, 条件, _轴位 in getattr(self, '研究图层对象', []):
            对象.setVisible(all(self.研究曲线开关[项].isChecked() for 项 in 条件))
        if hasattr(self, '当前'):
            self.更新读数(getattr(self, '读数序号', len(self.日期) - 1))

    def 应用附图显示(self):
        if not hasattr(self, '数据'):
            return
        范围 = self.axs[0].vb.viewRange()[0]
        行业有效 = self.研究数据 is not None
        显示数 = 0
        for 序号, 项 in self.附图开关.items():
            有效 = 行业有效
            项.setEnabled(有效)
            显示 = 有效 and 项.isChecked()
            self.附图容器[序号].setVisible(显示)
            显示数 += int(显示)
        for 项 in [self.乖离选择, self.连续选择, self.动量选择, self.排名趋势选择, *self.研究曲线开关.values()]:
            项.setEnabled(行业有效)
        阶段_界面['阶段_刷新页面'](self)
        self.axs[0].vb.setXRange(*范围, padding=0)
        self.更新读数(getattr(self, '读数序号', len(self.日期) - 1))

    def 更新读数(self, 序号):
        self.读数序号 = 序号
        笔 = [笔 for 笔 in self.成交 if 笔['成交序号'] == 序号]
        if self.第三轮模式:
            文字 = self.数据['日期'][序号]
        else:
            文字 = f"{self.数据['日期'][序号]} ｜ 策略净值 {self.当前['净值'][序号]:.4f} ｜ 买入持有 {self.数据['基准净值'][序号]:.4f} ｜ 回撤 {self.当前['回撤'][序号]:.2%}"
        if 'OHLC' in self.数据:
            价 = self.数据['OHLC'][序号]
            文字 += f' ｜ 开 {价[0]:.2f} 高 {价[1]:.2f} 低 {价[2]:.2f} 收 {价[3]:.2f}'
        if self.第三轮模式 and 序号 in self.第三轮信号:
            事件 = self.第三轮信号[序号]
            文字 += f" ｜ {self.配置['名称']}信号：下一交易日 {事件['成交日期']} 开盘入场 {事件['成交价格']:.2f}"
        if self.第三轮模式 and 笔:
            文字 += ' ｜ ' + '；'.join(
                f"{self.配置['名称']}入场，信号 {项['信号日期']}，10日扣费收益 {项['10日扣费收益']:.2%}，相对匹配 {项['10日相对匹配']:+.2%}"
                for 项 in 笔)
        elif 笔:
            文字 += ' ｜ ' + '；'.join(f"{项['方向']} @{项['成交价格']:.2f}，信号 {项['信号日期']}：{项['触发原因']}" for 项 in 笔)
        研究读数 = []
        for 名, (线, _, 轴位) in getattr(self, '研究图线', {}).items():
            if (轴位 == 0 or self.附图开关[轴位].isChecked()) and 线.isVisible():
                值 = self.研究图面值[名][序号]
                研究读数.append(名 + ' ' + (f'{值:.3f}' if np.isfinite(值) else '缺失'))
        self.读数.setText(文字 + ('\n' + ' ｜ '.join(研究读数) if 研究读数 else ''))
        if self.研究数据 is not None:
            日 = self.研究数据['日记录']
            斜率 = []
            if self.附图开关[3].isChecked() and self.连续选择.currentData() == 20:
                斜率.append('T日连续日数EMA20斜率 ' + 阶段_斜率文字(日['全成分研究二十日均线共同上方已连续日数二十日指数平滑趋势值'], 序号))
            if 斜率:
                self.读数.setText(self.读数.text() + '\n' + ' ｜ '.join(斜率))
            if 笔 and not self.第三轮模式:
                信号斜率 = []
                for 项 in 笔:
                    信号斜率.append(f"本日{项['方向']}依据T−1={项['信号日期']}：动量分数斜率 " +
                        阶段_斜率文字(日['官方行业二十日对数价格回归动量分数'], 序号 - 1, True) +
                        '；EMA20斜率 ' + 阶段_斜率文字(日['全成分研究二十日均线共同上方已连续日数二十日指数平滑趋势值'], 序号 - 1))
                self.读数.setText(self.读数.text() + '\n' + ' ｜ '.join(信号斜率))

            质量详情 = 阶段_界面['阶段_质量分数详情文字'](self, 序号)
            if 质量详情:
                self.读数.setText(self.读数.text() + '\n' + 质量详情)
            if self.附图开关[8].isChecked():
                异常详情 = 阶段_界面['阶段_异常详情文字'](self, 序号)
                if 异常详情:
                    self.读数.setText(self.读数.text() + '\n' + 异常详情)

        if self.研究数据 is not None and self.附图开关[9].isChecked():
            覆盖 = self.研究数据.get('资金数据覆盖率', [np.nan] * len(self.日期))[序号]
            self.读数.setText(self.读数.text() + f'\n资金数据覆盖率 {覆盖:.2f}%（含历史状态确认停牌按0）；其他缺失金额时对应曲线断线，金额为成分加权值。')
        阶段_界面['阶段_更新紧凑读数'](self, 序号)
        if self.第三轮模式 and (笔 or 序号 in self.第三轮信号):
            事件 = 笔[0] if 笔 else self.第三轮信号[序号]
            入场文字 = (f"{self.配置['名称']}入场 ｜ {self.配置['规格']} ｜ 信号 {事件['信号日期']} ｜ 本日开盘 {事件['成交价格']:.2f}"
                    if 笔 else f"{self.配置['名称']}信号 ｜ {self.配置['规格']} ｜ 下一交易日 {事件['成交日期']} 开盘 {事件['成交价格']:.2f}")
            摘要 = self.日期摘要.text() + ('  ｜  ' + self.配置['名称'] + ('入场' if 笔 else '信号'))
            if 事件['信号日期'] in self.入场条件:
                条件 = self.入场条件[事件['信号日期']]
                是V10 = self.轮次选择.currentData() == '第十轮'
                是V11 = self.轮次选择.currentData() == '第十一轮'
                if 是V11:
                    涨幅排名 = '官方行业六十日累计涨幅行业排名'
                    涨幅EMA = 涨幅排名 + '六十日指数平滑趋势值'
                    动量排名 = '官方行业六十日对数价格回归动量行业排名'
                    动量EMA = 动量排名 + '六十日指数平滑趋势值'
                    动量EMA斜率 = '行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'
                    入场文字 += (f"\n60日涨幅排名：{条件[涨幅排名]:.0f}（要求<20；前一日{条件['前一交易日'+涨幅排名]:.0f}）"
                               f"\n60日涨幅排名EMA60：{条件['前一交易日'+涨幅EMA]:.3f} → {条件[涨幅EMA]:.3f}"
                               f"（图面方向斜率 {条件['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率']:+.4f}，要求>0）"
                               f"\n60日动量排名：{条件['前一交易日'+动量排名]:.0f} → {条件[动量排名]:.0f}"
                               f"\n60日动量排名EMA60：{条件['前一交易日'+动量EMA]:.3f} → {条件[动量EMA]:.3f}"
                               f"（图面方向斜率 {条件[动量EMA斜率]:+.4f}，要求>0）")
                else:
                    排名本体周期 = 60 if self.轮次选择.currentData() in ('第九轮', '第十轮') else 20
                    排名本体中文 = '六十' if 排名本体周期 == 60 else '二十'
                    原始名 = (f'官方行业{排名本体中文}日对数价格回归动量行业排名'
                             if 是V10 else f'官方行业{排名本体中文}日累计涨幅行业排名')
                    if '前一交易日'+原始名 in 条件:
                        入场文字 += f"\n信号日原始排名：{条件['前一交易日'+原始名]:.0f} → {条件[原始名]:.0f}"
                    排名周期 = 60 if self.轮次选择.currentData() in ('第八轮', '第九轮', '第十轮') else 20
                    中文周期 = '六十' if 排名周期 == 60 else '二十'
                    名 = (f'官方行业{排名本体中文}日对数价格回归动量行业排名{中文周期}日指数平滑趋势值'
                        if 是V10 else f'官方行业{排名本体中文}日累计涨幅行业排名{中文周期}日指数平滑趋势值')
                    斜率名 = (f'行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'
                           if self.轮次选择.currentData() == '第九轮'
                           else f'行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'
                           if 是V10
                           else f'行业入场研究排名{中文周期}日指数平滑图面方向斜率')
                    入场文字 += f"\n信号日排名EMA{排名周期}：{条件['前一交易日'+名]:.3f} → {条件[名]:.3f}（图面方向斜率 {条件.get(斜率名, 条件['前一交易日'+名]-条件[名]):+.4f}）"
                if self.轮次选择.currentData() in ('第七轮', '第八轮', '第十轮', '第十一轮'):
                    入场文字 += (f"\n24日质量分 {条件['官方行业二十四交易日风险调整趋势质量分数']:.4f}"
                               f"；历史90%阈值 {条件['行业入场研究二十四日质量分历史第九十百分位值']:.4f}")
                elif self.轮次选择.currentData() == '第九轮':
                    入场文字 += (f"\n60日质量分 {条件['官方行业六十交易日风险调整趋势质量分数']:.4f}"
                               f"；历史90%阈值 {条件['行业入场研究六十日质量分历史第九十百分位值']:.4f}")
                else:
                    入场文字 += (f"\n25日质量分 {条件['官方行业二十五交易日风险调整趋势质量分数']:.4f}，日变化 {条件['官方行业二十五交易日风险调整趋势质量分数日变化']:+.4f}"
                               f"\n历史90%阈值 {条件['行业入场研究质量分历史第九十百分位值']:.4f}")
            if self.轮次选择.currentData() in ('第六轮', '第七轮', '第八轮', '第九轮', '第十轮', '第十一轮') and 事件['信号日期'] in self.入场条件:
                条件 = self.入场条件[事件['信号日期']]
                入场文字 += f"\n信号日价格EMA60 {条件['官方行业价格六十日指数移动平均值']:.2f}；日变化 {条件['官方行业价格六十日指数移动平均值日变化']:+.2f}"
                入场文字 += '\n买入前3日收盘 / 当日EMA60：'
                符号 = '≥' if self.轮次选择.currentData() in ('第七轮', '第八轮', '第九轮', '第十轮', '第十一轮') else '>'
                for 滞后 in [2, 1, 0]:
                    入场文字 += f"\n{条件[f'前{滞后}日收盘价']:.2f} {符号} {条件[f'前{滞后}日价格EMA60']:.2f}"
            if self.轮次选择.currentData() in ('第七轮', '第八轮', '第九轮', '第十轮', '第十一轮') and 事件['信号日期'] in self.入场条件:
                条件 = self.入场条件[事件['信号日期']]
                是V11 = self.轮次选择.currentData() == '第十一轮'
                if 是V11:
                    入场文字 += f"\n60日动量原始日变化 {条件['行业入场研究六十日回归动量原始日变化']:+.8f}（要求≤0.2；没有下限）"
                else:
                    入场文字 += f"\n25日动量原始日变化 {条件['行业入场研究二十五日回归动量原始日变化']:+.8f}（要求0—3）"
                是V09 = self.轮次选择.currentData() == '第九轮'
                是V10 = self.轮次选择.currentData() in ('第十轮', '第十一轮')
                参照前缀 = ('行业入场研究六十日质量最近历史高质量' if 是V09
                         else '行业入场研究二十四日质量最近历史高质量' if 是V10
                         else '行业入场研究最近历史高质量')
                关系名 = ('行业入场研究六十日质量价格关系乘积' if 是V09
                       else '行业入场研究二十四日质量价格关系乘积' if 是V10
                       else '行业入场研究质量价格关系乘积')
                参照日 = 条件.get(参照前缀 + '参照日期', '')
                if isinstance(参照日, str) and 参照日:
                    入场文字 += (f"\n最近{'60' if 是V09 else '24'}日质量分>10参照：{参照日}，质量分 {条件[参照前缀+'参照质量分']:.4f}，收盘 {条件[参照前缀+'参照收盘价']:.2f}"
                               f"\n质量×价格方向乘积 {条件[关系名]:+.4f}（要求>0）")
                else:
                    入场文字 += f"\n前30日没有{'60' if 是V09 else '24'}日质量分>10的参照日：本项允许通过"
            self.日期摘要.setText(摘要)
            self.日期摘要.setToolTip(摘要 + '\n' + 入场文字)
            self.吸附摘要.setText(入场文字 + '\n' + self.吸附摘要.text())
        阶段_界面['阶段_更新紧凑读数'](self, 序号)

    def 光标读数(self, 轴, x, y, xtext, ytext):
        if hasattr(self, '数据'):
            self.更新读数(max(0, min(len(self.日期) - 1, int(round(x)))))
        return xtext, ytext

    def 定位成交(self):
        行 = self.成交表.currentRow()
        if 0 <= 行 < len(self.成交):
            位 = self.成交[行]['成交序号']
            self.axs[0].vb.setXRange(max(0, 位 - 25), min(len(self.日期) - 1, 位 + 25), padding=0)
            self.更新读数(位)


class 阶段_主窗口(QtWidgets.QTabWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('申万一级行业 · 研究图层与策略回测 V43')
        self.resize(1500, 1040)
        self.研究页 = 阶段_研究模块['阶段_查看器']()
        self.addTab(self.研究页, '研究图层')
        self.回测页 = 阶段_回测页()
        self.addTab(self.回测页, '策略回测')
        阶段_安装吸附(self.研究页)
        阶段_安装吸附(self.回测页)
        self.setCurrentIndex(1)


if __name__ == '__main__':
    应用 = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    应用.setFont(QtGui.QFont('Microsoft YaHei', 9))
    窗口 = 阶段_主窗口()
    窗口.show()
    应用.processEvents()
    if 阶段_研究模块['阶段_参数'].验收:
        runpy.run_path(str(阶段_目录 / '90_辅助工具_统一图表交互验收_V43.py'))['阶段_验收'](窗口, 应用)
        窗口.close()
    else:
        窗口.setCurrentIndex(1)
        sys.exit(应用.exec())
