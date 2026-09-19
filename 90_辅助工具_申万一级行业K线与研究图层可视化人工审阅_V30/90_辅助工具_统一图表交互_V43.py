"""只改变展示：设置作为唯一显隐来源，读数只读取可见曲线及相邻交易日差。"""
from html import escape
import math
import numpy as np
from PyQt6 import QtCore, QtGui, QtWidgets
import pyqtgraph as 图形


def 阶段_曲线开关(页):
    return getattr(页, '研究曲线开关', getattr(页, '开关', {}))


def 阶段_曲线清单(页, 轴位):
    return [线 for 线 in 页.axs[轴位].items
            if isinstance(线, 图形.PlotDataItem) and 线.opts.get('name')]


def 阶段_同步可见(页):
    """额外开关补齐原先不能独立选择的曲线；原有条件仍由原页面负责。"""
    for 轴位 in range(len(页.axs)):
        for 线 in 阶段_曲线清单(页, 轴位):
            名 = 线.opts['name']
            项 = getattr(页, '独立曲线开关', {}).get((轴位, 名))
            if 项 is not None:
                线.setVisible(项.isChecked())


def 阶段_图形装饰(页):
    阶段_同步可见(页)
    for 位, 轴 in enumerate(页.axs):
        页.附图标题[位].setText(轴.titleLabel.text)
        轴.titleLabel.hide()
        轴.titleLabel.setMaximumHeight(0)
        轴.layout.setRowMaximumHeight(0, 0)
        图例 = getattr(轴, 'legend', None)
        if 图例 is not None:
            图例.hide()
            图例.setEnabled(False)
        if hasattr(页, '曲线说明'):
            项 = []
            for 线 in 阶段_曲线清单(页, 位):
                if 线.isVisible():
                    色 = 图形.mkPen(线.opts.get('pen')).color().name()
                    项.append(f'<span style="color:{色}">━ {escape(线.opts["name"])}</span>')
            页.曲线说明[位].setText('　'.join(项) if 项 else '当前没有选中曲线')
            if 位 > 0:
                勾选 = 页.附图开关[位]
                页.设置图层选择.setItemText(位, ('● ' if 勾选.isChecked() and 勾选.isEnabled() else '○ ') + 勾选.text())
    if hasattr(页, '设置按钮'):
        数 = sum(项.isChecked() and 项.isEnabled() for 项 in 页.附图开关.values())
        页.设置按钮.setText(f'图表设置 · {数}张附图')
    if hasattr(页, '底部读数'):
        阶段_更新读数(页, getattr(页, '读数序号', getattr(页, '详情序号', 0)))


def 阶段_曲线值(页, 轴位, 线, 位):
    名 = 线.opts['name']
    数组 = getattr(页, '研究图面值', getattr(页, '图面数值', {})).get(名)
    if 数组 is not None:
        return 数组[位] if 0 <= 位 < len(数组) else None
    # 少数主图标记不在曲线数组中；只读取精确日期，不把邻近点当作当天。
    if 线.xData is None or 线.yData is None:
        return None
    位置 = np.flatnonzero(np.asarray(线.xData) == 位)
    return float(页.axs[轴位].vb.yscale.xform(线.yData[位置[0]])) if len(位置) else None


def 阶段_有限(数):
    return 数 is not None and math.isfinite(数)


def 阶段_单行读数(页, 轴位, 线, 位):
    名 = 线.opts['name']
    当前 = 阶段_曲线值(页, 轴位, 线, 位)
    前值 = 阶段_曲线值(页, 轴位, 线, 位 - 1)
    排名 = 轴位 in (5, 6, 13)
    单位 = '名' if 排名 else '%' if 轴位 in (2, 8) else '点' if 轴位 == 0 else ''
    差 = (当前 - 前值) if 阶段_有限(当前) and 阶段_有限(前值) else None
    斜率单位 = '名/日' if 排名 else '百分点/日' if 轴位 in (2, 8) else '点/日' if 轴位 == 0 else '分数/日'
    if 轴位 == 9:
        斜率单位 = '金额/日'
    elif 轴位 == 3:
        斜率单位 = '天/日'
    elif 轴位 == 11:
        斜率单位 = '名/日²'
    if 排名 and 差 is not None:
        差 = -差
    if 轴位 in (4, 12) and 差 is not None:
        差 /= 100
        斜率单位 = '原始分数/日'
    值字 = f'{当前:.4f}'.rstrip('0').rstrip('.') + 单位 if 阶段_有限(当前) else '—'
    差字 = f'{差:+.6f}'.rstrip('0').rstrip('.') if 差 is not None else '—'
    if 差 == 0:
        差字 = '0'
    if 排名 and 差 is not None:
        差字 += '（改善）' if 差 > 0 else '（退后）' if 差 < 0 else '（持平）'
    return 名, 值字, 差字, 斜率单位


def 阶段_可见读数(页, 位):
    结果 = []
    for 轴位 in range(len(页.axs)):
        if 轴位 and not (页.附图开关[轴位].isChecked() and 页.附图开关[轴位].isEnabled()):
            continue
        行 = []
        for 线 in 阶段_曲线清单(页, 轴位):
            if not 线.isVisible():
                continue
            if 线.opts.get('symbol') and not 阶段_有限(阶段_曲线值(页, 轴位, 线, 位)):
                continue
            行.append(阶段_单行读数(页, 轴位, 线, 位))
        if 行:
            结果.append((轴位, 页.axs[轴位].titleLabel.text, 行))
    return 结果


def 阶段_吸附文字(页, 轴位, 名, 位):
    for 线 in 阶段_曲线清单(页, 轴位):
        if 线.opts['name'] == 名 and 线.isVisible():
            名, 值, 差, 单位 = 阶段_单行读数(页, 轴位, 线, 位)
            return f'{名}\n当前值 {值}\n斜率 {差} {单位}'
    return ''


def 阶段_更新读数(页, 位):
    if not hasattr(页, '底部读数') or not getattr(页, '数据', None):
        return
    数据 = 页.数据
    位 = max(0, min(len(数据['日期']) - 1, 位))
    日期 = 数据['日期'][位]
    摘要 = f'{页.行业选择.currentText()}　{日期}'
    if 'OHLC' in 数据:
        开, 高, 低, 收 = 数据['OHLC'][位]
        摘要 += f'\n开 {开:.2f}　高 {高:.2f}\n低 {低:.2f}　收 {收:.2f}'
    页.日期摘要.setText(摘要)
    吸附名 = getattr(页, '当前吸附名称', None)
    吸附轴 = getattr(页, '当前吸附轴位', 0)
    显示 = not 吸附轴 or (页.附图开关[吸附轴].isChecked() and 页.附图开关[吸附轴].isEnabled())
    吸附文 = 阶段_吸附文字(页, 吸附轴, 吸附名, 位) if 显示 and 吸附名 else ''
    页.吸附摘要.setText(吸附文 or '移动光标查看当前曲线数值与斜率。')
    分组 = 阶段_可见读数(页, 位)
    页.当前可见读数 = 分组
    表 = ['<table width="100%" cellspacing="0" cellpadding="7">', '<tr style="background:#e8eef5"><th align="left">指标</th><th align="right">当前值</th><th align="right">斜率</th><th align="left">斜率单位</th></tr>']
    简表 = []
    for _, 标题, 行 in 分组:
        表.append(f'<tr style="background:#f0f4f8"><td colspan="4"><b>{escape(标题)}</b></td></tr>')
        for 名, 值, 差, 单位 in 行:
            表.append(f'<tr><td>{escape(名)}</td><td align="right">{escape(值)}</td><td align="right">{escape(差)}</td><td>{escape(单位)}</td></tr>')
            简表.append(f'{名}：{值}；斜率 {差}')
    表.append('</table>')
    表.append('<p style="color:#657789">斜率为相邻交易日之差；排名取图形方向，正值表示名次改善。<br>动量得分曲线显示×100；斜率保留原始分数口径，未乘100。</p>')
    控件 = getattr(页, '读数', getattr(页, '详情', None))
    控件.setTextFormat(QtCore.Qt.TextFormat.RichText)
    控件.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop | QtCore.Qt.AlignmentFlag.AlignLeft)
    控件.setMinimumHeight(0)
    控件.setText('<p><b>' + escape(摘要).replace('\n', '<br>') + '</b></p>' + ''.join(表))
    页.EMA摘要.setText('\n'.join(简表))
    页.EMA摘要.setToolTip('')
    页.指标摘要按钮.setText('收起已选指标' if 页.指标摘要按钮.isChecked() else '展开已选指标')
    页.EMA摘要.setVisible(页.指标摘要按钮.isChecked())


def 阶段_安装(页, 工具栏, 共用):
    页.口径控制条.hide()
    页.附图按钮.hide()
    页.曲线按钮.hide()
    页.设置按钮 = QtWidgets.QToolButton(页)
    页.设置按钮.setCheckable(True)
    页.设置按钮.setText('图表设置')
    工具栏.insertWidget(max(0, 工具栏.indexOf(页.显示按钮)), 页.设置按钮)
    页.设置面板 = QtWidgets.QFrame()
    页.设置面板.setMinimumWidth(290)
    页.设置面板.setMaximumWidth(350)
    页.设置面板.setStyleSheet('QFrame {background:#f6f8fb;} QCheckBox {padding:5px;} QComboBox {padding:5px;}')
    布局 = QtWidgets.QVBoxLayout(页.设置面板)
    顶栏 = QtWidgets.QHBoxLayout()
    顶栏.addWidget(QtWidgets.QLabel('图表设置'), 1)
    关闭 = QtWidgets.QToolButton()
    关闭.setText('收起')
    顶栏.addWidget(关闭)
    布局.addLayout(顶栏)
    页.设置图层选择 = QtWidgets.QComboBox()
    页.设置图层选择.setSizeAdjustPolicy(QtWidgets.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    页.设置图层选择.addItem('主图')
    for 项 in 页.附图开关.values():
        页.设置图层选择.addItem(项.text())
    布局.addWidget(页.设置图层选择)
    页.设置分页 = QtWidgets.QStackedWidget()
    布局.addWidget(页.设置分页, 1)
    提示 = QtWidgets.QLabel('设置自动保存；切行业沿用当前选择。\n● 表示已显示的附图。')
    提示.setWordWrap(True)
    布局.addWidget(提示)
    页.图表侧栏分隔.addWidget(页.设置面板)
    页.设置面板.hide()
    def 展开(值):
        页.设置面板.setVisible(值)
        总宽 = 页.图表侧栏分隔.width()
        页.图表侧栏分隔.setSizes([max(300, 总宽 - 510), 205, 305] if 值 else [max(300, 总宽 - 205), 205, 0])
    页.设置按钮.toggled.connect(展开)
    关闭.clicked.connect(lambda: 页.设置按钮.setChecked(False))
    页.设置图层选择.currentIndexChanged.connect(页.设置分页.setCurrentIndex)
    页.曲线说明, 页.图层设置按钮, 页.独立曲线开关, 页.周期代理 = [], [], {}, []
    开关 = 阶段_曲线开关(页)
    # 原模式开关是第二套显隐来源：迁移到唯一曲线开关后停用。
    模式 = 页.排名趋势选择.currentIndex()
    for 名 in ['10日涨幅排名', '20日涨幅排名', '60日涨幅排名', 'EMA10', 'EMA20', 'EMA60']:
        if not (模式 == 2 or 名.startswith('EMA') == (模式 == 1)):
            开关[名].setChecked(False)
    页.排名趋势选择.setCurrentIndex(2)
    def 更新():
        阶段_同步可见(页)
        共用['阶段_刷新页面'](页)
        共用['阶段_保存页面偏好'](页)
    已安置 = set()
    for 轴位 in range(len(页.axs)):
        容器 = QtWidgets.QWidget()
        列 = QtWidgets.QVBoxLayout(容器)
        列.setContentsMargins(4, 6, 4, 6)
        if 轴位:
            列.addWidget(页.附图开关[轴位])
        if 轴位 in (4, 5, 12, 13):
            列.addWidget(QtWidgets.QLabel('计算周期（四张动量附图同步）'))
            代理 = QtWidgets.QComboBox()
            for 周期 in (20, 25, 60):
                代理.addItem(f'{周期}日', 周期)
            代理.setCurrentIndex(页.动量选择.currentIndex())
            代理.currentIndexChanged.connect(lambda 值: 页.动量选择.setCurrentIndex(值))
            页.动量选择.currentIndexChanged.connect(代理.setCurrentIndex)
            页.周期代理.append(代理)
            列.addWidget(代理)
        if 轴位 == 2:
            列.addWidget(QtWidgets.QLabel('乖离率显示'))
            列.addWidget(页.乖离选择)
        if 轴位 == 3:
            列.addWidget(QtWidgets.QLabel('共同上方均线'))
            列.addWidget(页.连续选择)
        列.addWidget(QtWidgets.QLabel('显示曲线'))
        for 线 in 阶段_曲线清单(页, 轴位):
            名 = 线.opts['name']
            键 = 名
            if 名.startswith('官方原始') and 名.endswith('日均线'):
                键 = 名.replace('官方原始', '')
            项 = 开关.get(键)
            if 项 is None:
                键 = '显示曲线：' + 名
                项 = 开关.get(键)
                if 项 is None:
                    项 = QtWidgets.QCheckBox(名)
                    项.setChecked(线.isVisible())
                    开关[键] = 项
                页.独立曲线开关[(轴位, 名)] = 项
            if id(项) not in 已安置:
                项.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum, QtWidgets.QSizePolicy.Policy.Fixed)
                列.addWidget(项)
                已安置.add(id(项))
            项.toggled.connect(lambda _值: 更新())
        if 轴位 == 0:
            for 名 in ('原正簇', '事件'):
                if 名 in 开关:
                    列.addWidget(开关[名])
                    已安置.add(id(开关[名]))
        列.addStretch()
        滚动 = QtWidgets.QScrollArea()
        滚动.setWidgetResizable(True)
        滚动.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        滚动.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        滚动.setWidget(容器)
        页.设置分页.addWidget(滚动)
        # 每张图都用相同的标题区设置入口，图例仅作被动色标。
        标题栏 = 页.附图容器[轴位].layout().itemAt(0).layout()
        按钮 = QtWidgets.QToolButton()
        按钮.setText('指标设置')
        按钮.setToolTip('选择本图曲线与周期')
        按钮.clicked.connect(lambda _值, 位置=轴位: (页.设置图层选择.setCurrentIndex(位置), 页.设置按钮.setChecked(True)))
        标题栏.addWidget(按钮)
        页.图层设置按钮.append(按钮)
        色标 = QtWidgets.QLabel()
        色标.setWordWrap(True)
        色标.setStyleSheet('font-size:11px; padding:2px 5px; background:#fafcfe;')
        页.附图容器[轴位].layout().insertWidget(1, 色标)
        页.曲线说明.append(色标)
    # 新建的独立开关也恢复并保存；旧组合模式迁移结果不再被覆盖。
    if 页.偏好保存启用:
        保存 = 共用['阶段_读取全部偏好']().get('页面', {}).get(页.偏好名称, {}).get('曲线', {})
        for 项 in 页.独立曲线开关.values():
            if 项.text() in 保存:
                项.setChecked(保存[项.text()])
        共用['阶段_保存页面偏好'](页)
    页.读数窗口.resize(930, 600)
    页.读数窗口.setWindowTitle('当前显示指标 · 数值与斜率')
    页.完整读数按钮.setText('完整读数')
    阶段_图形装饰(页)
