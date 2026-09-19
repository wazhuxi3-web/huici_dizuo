"""两页共用的紧凑控件、视口布局和已登记EMA日变化读数。"""
from __future__ import annotations
import json
import math
import os
import runpy
from pathlib import Path
from PyQt6 import QtCore, QtGui, QtWidgets
import pyqtgraph as 图形


阶段_偏好版本 = 'V01'
阶段_偏好组合框 = ('乖离选择', '连续选择', '动量选择', '排名趋势选择')
阶段_累计涨幅动量模块 = runpy.run_path(str(Path(__file__).parent / '90_辅助工具_累计涨幅拟合动量_V41.py'))


def 阶段_累计涨幅动量详情(页, 位):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    项 = 页.附图开关.get(12)
    开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {})).get(阶段_累计涨幅动量模块['阶段_曲线名'])
    if not 数据 or not 项 or not 项.isChecked() or not 项.isEnabled() or (开关 and not 开关.isChecked()):
        return ''
    return 阶段_累计涨幅动量模块['阶段_详情'](数据, 页.动量选择.currentData(), 位)


阶段_累计涨幅动量排名模块 = runpy.run_path(str(Path(__file__).parent / '90_辅助工具_累计涨幅拟合动量排名_V42.py'))


def 阶段_累计涨幅动量排名详情(页, 位):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    项 = 页.附图开关.get(13)
    开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {})).get(阶段_累计涨幅动量排名模块['阶段_曲线名'])
    if not 数据 or not 项 or not 项.isChecked() or not 项.isEnabled() or (开关 and not 开关.isChecked()):
        return ''
    return 阶段_累计涨幅动量排名模块['阶段_详情'](数据, 页.动量选择.currentData(), 位)


def 阶段_偏好路径():
    """用户级图形偏好；测试可用环境变量改到临时目录。"""
    指定 = os.environ.get('SW_INDUSTRY_CHART_PREFERENCES_PATH', '').strip()
    if 指定:
        return Path(指定)
    根 = QtCore.QStandardPaths.writableLocation(QtCore.QStandardPaths.StandardLocation.AppConfigLocation)
    return Path(根) / '申万一级行业研究图层与策略回测' / '图形偏好_V01.json'


def 阶段_读取全部偏好():
    路径 = 阶段_偏好路径()
    try:
        内容 = json.loads(路径.read_text(encoding='utf-8'))
        return 内容 if isinstance(内容, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def 阶段_复选框状态(开关):
    return {项.text(): bool(项.isChecked()) for 项 in 开关.values()}


def 阶段_当前页面偏好(页):
    曲线 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
    口径 = {}
    for 名 in 阶段_偏好组合框:
        if hasattr(页, 名):
            选择 = getattr(页, 名)
            值 = 选择.currentData()
            口径[名] = ({'文字': 选择.currentText()} if 值 is None else
                       值 if isinstance(值, (str, int, float, bool)) else str(值))
    显示 = {}
    for 名 in ('读数显示', '明细显示'):
        if hasattr(页, 名):
            显示[名] = bool(getattr(页, 名).isChecked())
    return {
        '附图': 阶段_复选框状态(页.附图开关),
        '曲线': 阶段_复选框状态(曲线),
        '口径': 口径,
        '显示': 显示,
    }


def 阶段_保存页面偏好(页):
    if not getattr(页, '偏好保存启用', True) or getattr(页, '正在恢复偏好', False):
        return
    路径 = 阶段_偏好路径()
    内容 = 阶段_读取全部偏好()
    页面 = 内容.get('页面')
    if not isinstance(页面, dict):
        页面 = {}
    页面[页.偏好名称] = 阶段_当前页面偏好(页)
    内容 = {'版本': 阶段_偏好版本, '页面': 页面}
    try:
        路径.parent.mkdir(parents=True, exist_ok=True)
        临时 = 路径.with_suffix(路径.suffix + '.tmp')
        临时.write_text(json.dumps(内容, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(临时, 路径)
    except OSError:
        # 偏好保存失败不能影响研究图层和回测数据的正常读取。
        return


def 阶段_按名称恢复复选框(开关, 保存值):
    if not isinstance(保存值, dict):
        return
    for 项 in 开关.values():
        if 项.text() in 保存值 and isinstance(保存值[项.text()], bool):
            项.setChecked(保存值[项.text()])


def 阶段_刷新偏好对应显示(页):
    for 代理 in getattr(页, '周期代理', []):
        阻断 = QtCore.QSignalBlocker(代理)
        代理.setCurrentIndex(页.动量选择.currentIndex())
        del 阻断
    if hasattr(页, '切换研究口径'):
        页.切换研究口径()
    else:
        for 名 in ('切换乖离显示', '切换连续口径', '切换动量窗口'):
            if hasattr(页, 名):
                getattr(页, 名)()
        if hasattr(页, '应用开关'):
            页.应用开关()
        elif hasattr(页, '应用研究曲线'):
            页.应用研究曲线()
    if hasattr(页, '应用排名显示'):
        页.应用排名显示()
    if hasattr(页, '应用附图显示'):
        页.应用附图显示()
    if hasattr(页, '应用面板显示'):
        页.应用面板显示()
    if hasattr(页, '光标侧栏') and hasattr(页, '读数显示'):
        页.光标侧栏.setVisible(页.读数显示.isChecked())


def 阶段_恢复页面偏好(页):
    内容 = 阶段_读取全部偏好()
    保存值 = 内容.get('页面', {}).get(页.偏好名称, {})
    if not isinstance(保存值, dict):
        return False
    页.正在恢复偏好 = True
    控件 = [*页.附图开关.values(), *getattr(页, '研究曲线开关', getattr(页, '开关', {})).values()]
    控件 += [getattr(页, 名) for 名 in 阶段_偏好组合框 if hasattr(页, 名)]
    控件 += [getattr(页, 名) for 名 in ('读数显示', '明细显示') if hasattr(页, 名)]
    阻断 = [QtCore.QSignalBlocker(项) for 项 in 控件]
    try:
        阶段_按名称恢复复选框(页.附图开关, 保存值.get('附图'))
        阶段_按名称恢复复选框(getattr(页, '研究曲线开关', getattr(页, '开关', {})), 保存值.get('曲线'))
        口径 = 保存值.get('口径', {})
        if isinstance(口径, dict):
            for 名 in 阶段_偏好组合框:
                if hasattr(页, 名) and 名 in 口径:
                    选择 = getattr(页, 名)
                    已存 = 口径[名]
                    序号 = 选择.findText(已存['文字']) if isinstance(已存, dict) and isinstance(已存.get('文字'), str) else (
                        -1 if 已存 is None else 选择.findData(已存))
                    if 序号 >= 0:
                        选择.setCurrentIndex(序号)
        显示 = 保存值.get('显示', {})
        if isinstance(显示, dict):
            for 名 in ('读数显示', '明细显示'):
                if hasattr(页, 名) and isinstance(显示.get(名), bool):
                    getattr(页, 名).setChecked(显示[名])
    finally:
        del 阻断
        页.正在恢复偏好 = False
    阶段_刷新偏好对应显示(页)
    return True


def 阶段_安装页面偏好(页, 页面名称, 保存启用=True):
    页.偏好名称 = 页面名称
    页.偏好保存启用 = 保存启用
    if not 保存启用:
        return
    阶段_恢复页面偏好(页)
    控件 = [*页.附图开关.values(), *getattr(页, '研究曲线开关', getattr(页, '开关', {})).values()]
    控件 += [getattr(页, 名) for 名 in ('读数显示', '明细显示') if hasattr(页, 名)]
    for 项 in 控件:
        项.toggled.connect(lambda _值, 当前页=页: 阶段_保存页面偏好(当前页))
    for 名 in 阶段_偏好组合框:
        if hasattr(页, 名):
            getattr(页, 名).currentIndexChanged.connect(lambda _值, 当前页=页: 阶段_保存页面偏好(当前页))


def 阶段_多选按钮(页, 名称, 开关):
    按钮 = QtWidgets.QToolButton(页)
    按钮.setObjectName(名称 + '按钮')
    按钮.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
    菜单 = QtWidgets.QMenu(按钮)
    面板 = QtWidgets.QWidget()
    布局 = QtWidgets.QVBoxLayout(面板)
    布局.setContentsMargins(12, 8, 12, 8)
    for 项 in 开关.values():
        布局.addWidget(项)
    动作 = QtWidgets.QWidgetAction(菜单)
    动作.setDefaultWidget(面板)
    菜单.addAction(动作)
    按钮.setMenu(菜单)
    def 更新文字():
        数量 = sum(项.isChecked() and 项.isEnabled() for 项 in 开关.values())
        按钮.setText(f'{名称}（{数量}）' if 名称 == '附图' else 名称)
    for 项 in 开关.values():
        项.toggled.connect(lambda _值: 更新文字())
    更新文字()
    按钮.更新文字 = 更新文字
    return 按钮


def 阶段_详情窗口(页, 标题, 控件, 宽=860, 高=400):
    窗口 = QtWidgets.QDialog(页)
    窗口.setWindowTitle(标题)
    窗口.resize(宽, 高)
    布局 = QtWidgets.QVBoxLayout(窗口)
    控件.setMinimumHeight(0)
    控件.setMaximumHeight(16777215)
    布局.addWidget(控件)
    return 窗口


class 阶段_视口布局(QtCore.QObject):
    def __init__(self, 页):
        super().__init__(页)
        self.页 = 页
        self.待更新 = False
        self.待重绘 = False
        页.滚动区.viewport().installEventFilter(self)
        页.installEventFilter(self)
        页.axs[0].vb.sigXRangeChanged.connect(lambda *_参数: self.请求蜡烛重绘())

    def eventFilter(self, 对象, 事件):
        if 事件.type() in (QtCore.QEvent.Type.Resize, QtCore.QEvent.Type.Show):
            self.请求更新()
        return False

    def 请求更新(self):
        if not self.待更新:
            self.待更新 = True
            QtCore.QTimer.singleShot(0, lambda: self.更新())

    def 请求蜡烛重绘(self):
        if not self.待重绘:
            self.待重绘 = True
            QtCore.QTimer.singleShot(0, lambda: self.重绘蜡烛())

    def 重绘蜡烛(self):
        self.待重绘 = False
        蜡烛 = getattr(self.页, '蜡烛', None)
        if 蜡烛 is not None and 蜡烛.scene() is not None:
            # 日期跳出旧缓存范围时，先刷新包围盒，避免场景裁剪后不再调用paint。
            蜡烛.prepareGeometryChange()
            蜡烛.repaint()
            蜡烛.update()

    def 更新(self):
        self.待更新 = False
        页 = self.页
        if getattr(页, 'closing', False):
            return
        可见 = [序号 for 序号, 项 in 页.附图开关.items() if 项.isChecked() and 项.isEnabled()]
        数量 = len(可见)
        需滚动 = 数量 >= 5
        页.滚动区.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAsNeeded if 需滚动 else QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        页.滚动区.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for 容器 in 页.附图容器:
            容器.setMinimumHeight(0)
            容器.setMaximumHeight(16777215)
        for 轴 in 页.axs:
            轴.ax_widget.setMinimumHeight(0)
        if 需滚动:
            高度 = [240] + [170 if 序号 in 可见 else 0 for 序号 in range(1, len(页.axs))]
            页.分隔.setMinimumHeight(sum(高度) + 页.分隔.handleWidth() * 数量)
        else:
            页.分隔.setMinimumHeight(0)
            总高 = max(1, 页.滚动区.viewport().height() - 页.分隔.handleWidth() * 数量)
            主图权重 = 1.65 if 数量 >= 3 else 1.4
            单份 = 总高 / (主图权重 + 数量)
            高度 = [round(单份 * 主图权重)] + [round(单份) if 序号 in 可见 else 0 for 序号 in range(1, len(页.axs))]
            页.滚动区.verticalScrollBar().setValue(0)
        页.分隔.setSizes(高度)
        最后 = 可见[-1] if 可见 else 0
        for 序号, 轴 in enumerate(页.axs):
            轴.showAxis('bottom', 序号 == 最后)
        if hasattr(页, '附图按钮'):
            页.附图按钮.更新文字()
        阶段_更新图形装饰(页)
        self.请求蜡烛重绘()


def 阶段_更新图形装饰(页):
    for 序号, 轴 in enumerate(页.axs):
        页.附图标题[序号].setText(轴.titleLabel.text)
        轴.titleLabel.hide()
        轴.titleLabel.setMaximumHeight(0)
        轴.layout.setRowMaximumHeight(0, 0)
        图例 = getattr(轴, 'legend', None)
        if 图例 is None:
            continue
        项目 = [(线, 线.opts['name']) for 线 in 轴.items
            if isinstance(线, 图形.PlotDataItem) and 线.opts.get('name') and 线.isVisible()]
        列数 = min(len(项目), 6 if 序号 == 6 else 4 if 页.width() >= 1100 else 3)
        身份 = (tuple(id(线) for 线, _ in 项目), 列数)
        if getattr(图例, '紧凑身份', None) != 身份:
            图例.clear()
            图例.setColumnCount(max(1, 列数))
            图例.opts['labelTextSize'] = '8pt'
            图例.layout.setHorizontalSpacing(6)
            图例.layout.setVerticalSpacing(0)
            for 线, 名 in 项目:
                图例.addItem(线, 名)
            图例.紧凑身份 = 身份
            图例.setOffset((5, 3))


def 阶段_刷新页面(页):
    if hasattr(页, '布局控制器'):
        页.布局控制器.请求更新()


def 阶段_建立口径控制条(页):
    """把所有可点击口径控件移出附图标题，避免控件与绘图区重叠。"""
    控制条 = QtWidgets.QFrame(页)
    控制条.setObjectName('研究口径控制条')
    控制条.setFixedHeight(34)
    控制条.setStyleSheet('QFrame#研究口径控制条 { background:#f6f8fa; border:1px solid #e1e6eb; border-radius:4px; }')
    布局 = QtWidgets.QHBoxLayout(控制条)
    布局.setContentsMargins(7, 2, 7, 2)
    布局.setSpacing(4)
    标题 = QtWidgets.QLabel('动量周期')
    标题.setStyleSheet('border:0; color:#425b6d;')
    布局.addWidget(标题)
    页.动量周期按钮组 = QtWidgets.QButtonGroup(页)
    页.动量周期按钮组.setExclusive(True)
    页.动量周期按钮 = {}
    for 周期 in (20, 25, 60):
        按钮 = QtWidgets.QToolButton()
        按钮.setText(str(周期) + '日')
        按钮.setCheckable(True)
        按钮.setFixedSize(42, 25)
        按钮.setStyleSheet(
            'QToolButton { border:1px solid #cfd8df; background:white; padding:1px; }'
            'QToolButton:checked { color:white; background:#376a9f; border-color:#376a9f; font-weight:600; }'
            'QToolButton:hover:!checked { background:#eaf1f8; }')
        页.动量周期按钮组.addButton(按钮, 周期)
        页.动量周期按钮[周期] = 按钮
        按钮.clicked.connect(lambda _选中, 值=周期: 页.动量选择.setCurrentIndex(页.动量选择.findData(值)))
        布局.addWidget(按钮)
    def 同步按钮():
        当前 = 页.动量选择.currentData()
        for 周期, 按钮 in 页.动量周期按钮.items():
            按钮.setChecked(周期 == 当前)
    页.动量选择.currentIndexChanged.connect(lambda _值: 同步按钮())
    同步按钮()

    布局.addSpacing(5)
    其他按钮 = QtWidgets.QToolButton()
    其他按钮.setText('其他图层口径 ▾')
    其他按钮.setPopupMode(QtWidgets.QToolButton.ToolButtonPopupMode.InstantPopup)
    其他按钮.setStyleSheet('QToolButton { padding:3px 8px; border:1px solid #d5dde4; border-radius:3px; background:white; }')
    菜单 = QtWidgets.QMenu(其他按钮)
    面板 = QtWidgets.QWidget()
    表单 = QtWidgets.QFormLayout(面板)
    表单.setContentsMargins(10, 8, 10, 8)
    表单.setHorizontalSpacing(8)
    表单.setVerticalSpacing(7)
    for 名称, 控件 in [('乖离显示', 页.乖离选择), ('共同上方口径', 页.连续选择), ('涨幅排名显示', 页.排名趋势选择)]:
        控件.setMinimumWidth(190)
        控件.setStyleSheet('QComboBox { padding:3px 5px; }')
        表单.addRow(名称, 控件)
    动作 = QtWidgets.QWidgetAction(菜单)
    动作.setDefaultWidget(面板)
    菜单.addAction(动作)
    其他按钮.setMenu(菜单)
    页.其他口径按钮 = 其他按钮
    页.其他口径菜单 = 菜单
    布局.addWidget(其他按钮)
    布局.addStretch()
    return 控制条


def 阶段_设置侧栏折叠(页, 折叠):
    页.侧栏已折叠 = bool(折叠)
    if 折叠:
        页.侧栏展开宽度 = max(180, 页.光标侧栏.width())
        页.侧栏正文.hide()
        页.侧栏标题.hide()
        页.侧栏折叠按钮.setText('‹')
        页.侧栏折叠按钮.setToolTip('展开光标读数侧栏')
        页.光标侧栏.setMinimumWidth(28)
        页.光标侧栏.setMaximumWidth(28)
        页.图表侧栏分隔.setSizes([max(1, 页.图表侧栏分隔.width() - 28), 28])
    else:
        页.光标侧栏.setMinimumWidth(180)
        页.光标侧栏.setMaximumWidth(240)
        页.侧栏正文.show()
        页.侧栏标题.show()
        页.侧栏折叠按钮.setText('›')
        页.侧栏折叠按钮.setToolTip('收起光标读数侧栏')
        宽 = min(240, max(180, getattr(页, '侧栏展开宽度', 205)))
        页.图表侧栏分隔.setSizes([max(1, 页.图表侧栏分隔.width() - 宽), 宽])


def 阶段_嵌入光标侧栏(页, 页面布局, 读数控件):
    """在图表右侧建立窄侧栏；内容内部滚动，不侵占图表高度。"""
    原位置 = 页面布局.indexOf(页.滚动区)
    页面布局.removeWidget(页.滚动区)
    页.图表侧栏分隔 = QtWidgets.QSplitter(QtCore.Qt.Orientation.Horizontal)
    页.图表侧栏分隔.setObjectName('图表与光标侧栏分隔')
    页.图表侧栏分隔.setHandleWidth(3)
    页.图表侧栏分隔.setChildrenCollapsible(False)
    页.图表侧栏分隔.addWidget(页.滚动区)
    页.光标侧栏 = QtWidgets.QFrame()
    页.光标侧栏.setObjectName('光标读数侧栏')
    页.光标侧栏.setStyleSheet('QFrame#光标读数侧栏 { background:#f8fafb; border:1px solid #dce3e8; border-radius:4px; }')
    侧栏布局 = QtWidgets.QVBoxLayout(页.光标侧栏)
    侧栏布局.setContentsMargins(3, 4, 3, 4)
    侧栏布局.setSpacing(3)
    标题栏 = QtWidgets.QHBoxLayout()
    页.侧栏标题 = QtWidgets.QLabel('当前光标读数')
    页.侧栏标题.setStyleSheet('border:0; color:#36566d; font-weight:600;')
    标题栏.addWidget(页.侧栏标题, 1)
    页.侧栏折叠按钮 = QtWidgets.QToolButton()
    页.侧栏折叠按钮.setFixedSize(22, 22)
    页.侧栏折叠按钮.clicked.connect(lambda: 阶段_设置侧栏折叠(页, not 页.侧栏已折叠))
    标题栏.addWidget(页.侧栏折叠按钮)
    侧栏布局.addLayout(标题栏)
    页.侧栏正文 = QtWidgets.QScrollArea()
    页.侧栏正文.setWidgetResizable(True)
    页.侧栏正文.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
    页.侧栏正文.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    页.侧栏正文.setWidget(读数控件)
    侧栏布局.addWidget(页.侧栏正文, 1)
    页.图表侧栏分隔.addWidget(页.光标侧栏)
    页面布局.insertWidget(max(0, 原位置), 页.图表侧栏分隔, 1)
    页.侧栏已折叠 = False
    页.侧栏展开宽度 = 205
    阶段_设置侧栏折叠(页, False)
    QtCore.QTimer.singleShot(0, lambda: 阶段_设置侧栏折叠(页, False))


def 阶段_应用指标摘要展开(页):
    有内容 = bool(页.EMA摘要.text())
    展开 = 页.指标摘要按钮.isChecked() and 有内容
    页.EMA摘要.setVisible(展开)
    页.指标摘要按钮.setVisible(有内容)
    页.指标摘要按钮.setText(('收起' if 展开 else '展开') + '已选指标')


def 阶段_安装紧凑页面(页, 布局, 工具栏):
    布局.setContentsMargins(8, 5, 8, 5)
    布局.setSpacing(4)
    页.行业选择.setMinimumWidth(150)
    页.行业选择.setMaximumWidth(320)
    if not hasattr(页, '全年'):
        页.全年 = QtWidgets.QPushButton('查看全期')
        页.全年.clicked.connect(lambda: 页.axs[0].vb.setXRange(-.5, len(页.日期) - .5, padding=0))
        工具栏.addWidget(页.全年)
    页.附图按钮 = 阶段_多选按钮(页, '附图', 页.附图开关)
    页.曲线按钮 = 阶段_多选按钮(页, '曲线设置', getattr(页, '研究曲线开关', getattr(页, '开关', {})))
    工具栏.addWidget(页.附图按钮)
    工具栏.addWidget(页.曲线按钮)
    if not hasattr(页, '读数显示'):
        页.读数显示 = QtWidgets.QCheckBox('显示光标读数')
        页.读数显示.setChecked(True)
    显示项 = {'读数': 页.读数显示}
    if hasattr(页, '明细显示'):
        显示项['明细'] = 页.明细显示
        页.明细窗口 = 阶段_详情窗口(页, '成交明细与完整绩效', 页.明细页, 1000, 560)
        页.明细窗口.finished.connect(lambda _结果: 页.明细显示.setChecked(False))
    页.显示按钮 = 阶段_多选按钮(页, '显示设置', 显示项)
    工具栏.addWidget(页.显示按钮)
    页.说明按钮 = QtWidgets.QToolButton()
    页.说明按钮.setText('说明')
    工具栏.addWidget(页.说明按钮)
    说明面板 = QtWidgets.QWidget()
    说明布局 = QtWidgets.QVBoxLayout(说明面板)
    for 名 in ['提示', '口径提示', '规则说明']:
        if hasattr(页, 名):
            控件 = getattr(页, 名)
            控件.setWordWrap(True)
            说明布局.addWidget(控件)
    帮助 = QtWidgets.QLabel('滚轮缩放，拖动平移；各图光标日期同步。附图少于5张时适应窗口，5张起允许滚动。\n所有曲线和周期通过图表设置侧面板选择；回归动量行业排名附图同时显示原始排名与EMA5、EMA20、EMA60，第1名在上。图内只保留十字线与吸附点，数值显示在右侧窄栏。回归动量、风险调整趋势质量分数与EMA均使用相邻交易日数值；排名EMA图形斜率正值表示向上和名次改善。\n波动状态：5日看近期变化，20日看阶段状态，60日看背景。三线为每日收益率标准差的EMA3平滑，单位%，不年化。曲线上升表示波动扩大，不表示行业上涨。\n排名路径使用两个并列附图：日均改善速度回答名次每天平均改善或退步多少，持续性分数回答变化是否同向且均匀。两图均显示3/4/5/6日窗口，读数仅列已显示曲线的当前值和斜率。指标在T日收盘后可用，不改变策略信号。')
    帮助.setWordWrap(True)
    说明布局.addWidget(帮助)
    说明布局.addStretch()
    页.说明窗口 = 阶段_详情窗口(页, '图表说明与固定规则', 说明面板, 800, 300)
    页.说明按钮.clicked.connect(lambda: 页.说明窗口.show())
    页.口径控制条 = 阶段_建立口径控制条(页)
    布局.insertWidget(max(0, 布局.indexOf(页.滚动区)), 页.口径控制条)
    页.底部读数 = QtWidgets.QWidget()
    底部布局 = QtWidgets.QVBoxLayout(页.底部读数)
    底部布局.setContentsMargins(0, 0, 0, 0)
    底部布局.setSpacing(2)
    摘要栏 = QtWidgets.QHBoxLayout()
    页.日期摘要 = QtWidgets.QLabel()
    页.日期摘要.setWordWrap(True)
    页.日期摘要.setStyleSheet('color:#263e50; font-weight:600;')
    页.日期摘要.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Preferred)
    页.日期摘要.setMinimumWidth(0)
    摘要栏.addWidget(页.日期摘要, 1)
    页.完整读数按钮 = QtWidgets.QToolButton()
    页.完整读数按钮.setText('完整读数')
    摘要栏.addWidget(页.完整读数按钮)
    底部布局.addLayout(摘要栏)
    页.吸附摘要 = QtWidgets.QLabel('移动光标查看当前曲线数值。')
    页.吸附摘要.setWordWrap(True)
    页.吸附摘要.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
    页.吸附摘要.setStyleSheet('color:#314f65; background:#eef3f7; padding:5px; border-radius:3px;')
    底部布局.addWidget(页.吸附摘要)
    页.指标摘要按钮 = QtWidgets.QToolButton()
    页.指标摘要按钮.setCheckable(True)
    页.指标摘要按钮.setChecked(False)
    页.指标摘要按钮.setStyleSheet('QToolButton { color:#45677e; border:0; text-align:left; padding:2px; }')
    页.指标摘要按钮.clicked.connect(lambda: 阶段_应用指标摘要展开(页))
    底部布局.addWidget(页.指标摘要按钮)
    页.EMA摘要 = QtWidgets.QLabel()
    页.EMA摘要.setWordWrap(True)
    页.EMA摘要.setStyleSheet('color:#35566e; font-size:11px;')
    底部布局.addWidget(页.EMA摘要)
    阶段_应用指标摘要展开(页)
    底部布局.addStretch()
    阶段_嵌入光标侧栏(页, 布局, 页.底部读数)
    原读数 = getattr(页, '读数', getattr(页, '详情', None))
    原读数.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
    详情滚动 = QtWidgets.QScrollArea()
    详情滚动.setWidgetResizable(True)
    详情滚动.setWidget(原读数)
    页.读数窗口 = 阶段_详情窗口(页, '当前日期完整读数', 详情滚动)
    页.完整读数按钮.clicked.connect(lambda: 页.读数窗口.show())
    页.读数显示.toggled.connect(lambda 显示: 页.光标侧栏.setVisible(显示))
    页.光标侧栏.setVisible(页.读数显示.isChecked())
    页.布局控制器 = 阶段_视口布局(页)
    for 项 in [*页.附图开关.values(), *getattr(页, '研究曲线开关', getattr(页, '开关', {})).values()]:
        项.toggled.connect(lambda _值: 阶段_刷新页面(页))
    for 名 in ['乖离选择', '连续选择', '动量选择', '排名趋势选择']:
        getattr(页, 名).currentIndexChanged.connect(lambda _值: 阶段_刷新页面(页))
    页.分隔.setHandleWidth(3)
    页.分隔.setStyleSheet('QSplitter::handle { background:#e5eaf0; }')
    for 按钮 in [页.附图按钮, 页.曲线按钮, 页.显示按钮, 页.说明按钮, 页.完整读数按钮]:
        按钮.setStyleSheet('QToolButton { padding:4px 9px; border:1px solid #dce3ea; border-radius:4px; background:#f7f9fb; } QToolButton:hover { background:#eaf1f8; }')
    阶段_安装页面偏好(页, getattr(页, '偏好名称', 页.__class__.__name__), getattr(页, '偏好保存启用', True))
    阶段_更新紧凑读数(页, getattr(页, '读数序号', getattr(页, '详情序号', len(页.日期) - 1)))
    页.布局控制器.请求更新()


def 阶段_EMA项目(页):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据 or '日记录' not in 数据:
        return {}
    日 = 数据['日记录']
    项目 = {}
    for 周期, 中文 in [(20, '二十'), (60, '六十')]:
        字段 = '官方行业价格' + 中文 + '日指数移动平均值'
        if 字段 in 日:
            项目['价格EMA' + str(周期)] = (0, 字段 + '日变化', 日[字段], 1, '点/交易日', '价格EMA' + str(周期), False)
    if 页.乖离选择.currentData() == '平滑':
        for 周期, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
            字段 = '全成分研究价格' + 中文 + '日乖离率三日指数平滑值'
            项目[str(周期) + '日乖离率'] = (2, 字段 + '日变化', 数据['序列']['官方行业'][字段], 100, '百分点/交易日', str(周期) + '日乖离EMA3', False)
    for 周期, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
        字段 = '全成分研究价格' + 中文 + '日乖离率' + 中文 + '日指数平滑值'
        名 = str(周期) + '日乖离率EMA' + str(周期)
        项目[名] = (2, 字段 + '日变化', 数据['序列']['官方行业'][字段], 100, '百分点/交易日', 名, False)
    周期 = 页.连续选择.currentData()
    字段 = ('全成分研究二十日均线共同上方已连续日数二十日指数平滑趋势值' if 周期 == 20
        else '全成分研究五日均线共同上方已连续日数五日指数平滑趋势值')
    项目['连续日数EMA趋势'] = (3, 字段 + '日变化', 日[字段], 1, '日/交易日', '连续日数EMA' + str(周期), False)
    if 页.排名趋势选择.currentIndex() != 0:
        for 周期, 中文 in [(10, '十'), (20, '二十'), (60, '六十')]:
            字段 = '官方行业' + 中文 + '日累计涨幅行业排名' + 中文 + '日指数平滑趋势值'
            项目['EMA' + str(周期)] = (6, 字段 + '图形方向斜率', 日[字段], 1, '名/交易日', '排名EMA' + str(周期), True)
    return {名: 内容 for 名, 内容 in 项目.items()
        if (内容[0] == 0 or (页.附图开关[内容[0]].isChecked() and 页.附图开关[内容[0]].isEnabled()))
        and any(isinstance(线, 图形.PlotDataItem) and 线.opts.get('name') == 名 and 线.isVisible() for 线 in 页.axs[内容[0]].items)}


def 阶段_EMA日变化(序列, 位, 倍数=1):
    if 位 < 1 or 位 >= len(序列):
        return None
    前值, 当前值 = 序列[位 - 1], 序列[位]
    if 前值 is None or 当前值 is None or not math.isfinite(前值) or not math.isfinite(当前值):
        return None
    return (当前值 - 前值) * 倍数


def 阶段_排名EMA图形斜率(序列, 位):
    排名数值日变化 = 阶段_EMA日变化(序列, 位)
    return None if 排名数值日变化 is None else -排名数值日变化


def 阶段_EMA斜率文字(内容, 位, 紧凑=False):
    _, _, 序列, 倍数, 单位, 名, 排名 = 内容
    数值日变化 = 阶段_EMA日变化(序列, 位, 倍数)
    if 数值日变化 is None:
        return 名 + '斜率不可计算'
    if 排名:
        图形斜率 = -数值日变化
        图形方向 = '向上' if 图形斜率 > 0 else '向下' if 图形斜率 < 0 else '持平'
        名次方向 = '名次改善' if 图形斜率 > 0 else '名次退后' if 图形斜率 < 0 else '名次不变'
        if 紧凑:
            return f'{名}图形斜率 Δ{图形斜率:+.4g} 名（{图形方向}·{名次方向}）'
        return (f'{名}图形方向斜率 {图形斜率:+.8g} {单位}（图形{图形方向}；{名次方向}）；'
            f'排名数值日变化 {数值日变化:+.8g} {单位}')
    差 = 数值日变化
    方向 = '上升' if 差 > 0 else '下降' if 差 < 0 else '持平'
    if 紧凑:
        return f'{名} Δ{差:+.4g} {单位.split("/")[0]}（{方向}）'
    return f'{名}斜率 {差:+.8g} {单位}（{方向}）'


def 阶段_EMA吸附文字(页, 轴位, 名, 位):
    内容 = 阶段_EMA项目(页).get(名)
    return 阶段_EMA斜率文字(内容, 位) if 内容 and 内容[0] == 轴位 else ''


def 阶段_动量分数项目(页):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据 or '日记录' not in 数据 or not 页.附图开关[4].isChecked() or not 页.附图开关[4].isEnabled():
        return None
    if not any(isinstance(线, 图形.PlotDataItem) and 线.opts.get('name') == '回归动量分数×100' and 线.isVisible()
            for 线 in 页.axs[4].items):
        return None
    窗口 = 页.动量选择.currentData()
    中文 = {20: '二十', 25: '二十五', 60: '六十'}[窗口]
    字段 = '官方行业' + 中文 + '日对数价格回归动量分数'
    return (4, 字段 + '日变化', 数据['日记录'][字段], 窗口)


def 阶段_动量分数日变化(序列, 位):
    return 阶段_EMA日变化(序列, 位)


def 阶段_动量分数斜率文字(内容, 位, 紧凑=False):
    _, _, 序列, 窗口 = 内容
    差 = 阶段_动量分数日变化(序列, 位)
    名 = str(窗口) + '日回归动量分数'
    if 差 is None:
        return 名 + '斜率不可计算'
    方向 = '上升' if 差 > 0 else '下降' if 差 < 0 else '持平'
    图面差 = 差 * 100
    if 紧凑:
        return f'{名}斜率 Δ{图面差:+.4g} 图面分数（{方向}）'
    return f'{名}斜率 {差:+.8g} 分数/交易日；图面日变化×100={图面差:+.8g}（{方向}）'


def 阶段_动量分数吸附文字(页, 轴位, 名, 位):
    内容 = 阶段_动量分数项目(页)
    return 阶段_动量分数斜率文字(内容, 位) if 内容 and 内容[0] == 轴位 and 名 == '回归动量分数×100' else ''


def 阶段_质量分数项目(页):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据 or '日记录' not in 数据 or len(页.axs) <= 7 or not 页.附图开关[7].isChecked() or not 页.附图开关[7].isEnabled():
        return {}
    日 = 数据['日记录']
    项目 = {}
    for 周期, 中文 in [(20, '二十'), (24, '二十四'), (25, '二十五'), (60, '六十')]:
        名 = str(周期) + '日质量分'
        if any(isinstance(线, 图形.PlotDataItem) and 线.opts.get('name') == 名 and 线.isVisible() for 线 in 页.axs[7].items):
            前缀 = '官方行业' + 中文 + '交易日'
            项目[名] = (7, 前缀, 日[前缀 + '风险调整趋势质量分数'], 周期)
    return 项目


def 阶段_质量分数斜率文字(内容, 位, 紧凑=False):
    _, _前缀, 序列, 周期 = 内容
    差 = 阶段_EMA日变化(序列, 位)
    名 = str(周期) + '日质量分'
    if 差 is None:
        return 名 + '斜率不可计算'
    方向 = '上升' if 差 > 0 else '下降' if 差 < 0 else '持平'
    if 紧凑:
        return f'{名} Δ{差:+.4g}（{方向}）'
    return f'{名}斜率 {差:+.8g} 分数/交易日（{方向}）'


def 阶段_质量分数详情文字(页, 位, 只显示=None):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据:
        return ''
    日 = 数据['日记录']
    文 = []
    for 名, 内容 in 阶段_质量分数项目(页).items():
        if 只显示 is not None and 名 != 只显示:
            continue
        _, 前缀, 序列, 周期 = 内容
        def 数值(字段, 百分比=False):
            值 = 日[前缀 + 字段][位]
            if 值 is None or not math.isfinite(值):
                return '缺失'
            return f'{值:.4%}' if 百分比 else f'{值:.8g}'
        文.append(f'{周期}日：分数 {数值("风险调整趋势质量分数")}；区间年化收益率 {数值("区间年化收益率", True)}；'
            f'R² {数值("对数价格回归拟合优度")}；年化波动率 {数值("日收益率年化波动率", True)}；'
            + 阶段_质量分数斜率文字(内容, 位))
    return '风险调整趋势质量 ｜ ' + ' ｜ '.join(文) if 文 else ''


def 阶段_质量分数吸附文字(页, 轴位, 名, 位):
    if 轴位 != 7 or 名 not in 阶段_质量分数项目(页):
        return ''
    return 阶段_质量分数详情文字(页, 位, 名)


def 阶段_异常数据与开关(页):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据 or '日记录' not in 数据 or len(页.axs) <= 8:
        return None, {}
    if not 页.附图开关[8].isChecked() or not 页.附图开关[8].isEnabled():
        return None, {}
    开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
    有效开关 = {名: 开关[名].isChecked() and 开关[名].isEnabled()
              for 名 in ['5日波动趋势', '20日波动趋势', '60日波动趋势'] if 名 in 开关}
    return (数据 if any(有效开关.values()) else None), 有效开关


def 阶段_异常详情文字(页, 位, 只显示=None):
    """兼容共用读数接口，V33仅呈现连续波动状态。"""
    数据, 开关 = 阶段_异常数据与开关(页)
    if 数据 is None:
        return ''
    日 = 数据['日记录']
    def 数值(字段):
        值 = 日[字段][位]
        if 值 is None or not math.isfinite(值):
            return '窗口不足或数据缺失'
        return f'{值:.3%}'
    项 = []
    for n, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
        名 = str(n) + '日波动趋势'
        if not 开关.get(名) or (只显示 is not None and 只显示 != 名):
            continue
        字段 = '官方行业' + 中文 + '交易日日收益率非年化波动率'
        项.append(f'{n}日：图面 {数值(字段 + "三日指数平滑值")}；未平滑 {数值(字段)}')
    return ('波动状态（EMA3平滑，日收益波动）\n' + '\n'.join(项)
        + '\n数值越高表示波动越大，不代表涨跌方向。') if 项 else ''


def 阶段_异常摘要文字(页, 位):
    数据, 开关 = 阶段_异常数据与开关(页)
    if 数据 is None:
        return ''
    日 = 数据['日记录']
    def 简值(字段):
        值 = 日[字段][位]
        return '—' if 值 is None or not math.isfinite(值) else f'{值:.2%}'
    项 = []
    for n, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
        if 开关.get(str(n) + '日波动趋势'):
            项.append(f'{n}日 ' + 简值('官方行业' + 中文 + '交易日日收益率非年化波动率三日指数平滑值'))
    return '波动趋势  ｜  ' + '  ｜  '.join(项) if 项 else ''


def 阶段_异常吸附文字(页, 轴位, 名, 位):
    if 轴位 != 8 or 名 not in ('5日波动趋势', '20日波动趋势', '60日波动趋势'):
        return ''
    return 阶段_异常详情文字(页, 位, 名)


def 阶段_排名路径数据与开关(页):
    数据 = getattr(页, '研究数据', getattr(页, '数据', None))
    if not 数据 or '日记录' not in 数据 or len(页.axs) <= 11:
        return None, {}
    持续显示 = 页.附图开关[10].isChecked() and 页.附图开关[10].isEnabled()
    速度显示 = 页.附图开关[11].isChecked() and 页.附图开关[11].isEnabled()
    if not 持续显示 and not 速度显示:
        return None, {}
    开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
    有效开关 = {}
    for 窗口 in (3, 4, 5, 6):
        持续名, 速度名 = str(窗口) + '日持续性', str(窗口) + '日改善速度'
        if 持续名 in 开关:
            有效开关[持续名] = 持续显示 and 开关[持续名].isChecked()
        if 速度名 in 开关:
            有效开关[速度名] = 速度显示 and 开关[速度名].isChecked()
    return (数据 if any(有效开关.values()) else None), 有效开关


def 阶段_排名路径详情文字(页, 位, 只显示=None):
    数据, 开关 = 阶段_排名路径数据与开关(页)
    if 数据 is None:
        return ''
    日 = 数据['日记录']
    前缀 = '日行业排名路径窗口'
    项 = []
    for 窗口 in (3, 4, 5, 6):
        持续名, 速度名 = str(窗口) + '日持续性', str(窗口) + '日改善速度'
        if not (开关.get(持续名) or 开关.get(速度名)):
            continue
        if 只显示 is not None and not str(只显示).startswith(str(窗口) + '日'):
            continue
        def 值(字段):
            数 = 日[str(窗口) + 前缀 + 字段][位]
            return None if 数 is None or not math.isfinite(数) else float(数)
        分数, 速度 = 值('持续性分数'), 值('日均改善速度')
        改善, 持平, 退步 = 值('改善日数'), 值('持平日数'), 值('退步日数')
        if 分数 is None:
            项.append(f'{窗口}日：窗口不足或排名缺失')
        else:
            方向 = '总体改善' if 分数 > 0 else '总体退步' if 分数 < 0 else '总体持平或正负抵消'
            项.append(f'{窗口}日：持续性 {分数:+.2f}（{方向}）；日均改善速度 {速度:+.2f} 名/交易日；'
                    f'升/平/降 {int(改善)}/{int(持平)}/{int(退步)}')
    return '60日涨幅排名路径\n' + '\n'.join(项) if 项 else ''


def 阶段_排名路径摘要文字(页, 位):
    数据, 开关 = 阶段_排名路径数据与开关(页)
    if 数据 is None:
        return ''
    日 = 数据['日记录']
    项 = []
    for 窗口 in (3, 4, 5, 6):
        持续名, 速度名 = str(窗口) + '日持续性', str(窗口) + '日改善速度'
        if not (开关.get(持续名) or 开关.get(速度名)):
            continue
        分数 = 日[f'{窗口}日行业排名路径窗口持续性分数'][位]
        速度 = 日[f'{窗口}日行业排名路径窗口日均改善速度'][位]
        文字 = f'{窗口}日'
        if 开关.get(速度名):
            文字 += ' 速度' + ('—' if 速度 is None or not math.isfinite(速度) else f'{速度:+.2f}')
        if 开关.get(持续名):
            文字 += ' 持续' + ('—' if 分数 is None or not math.isfinite(分数) else f'{分数:+.1f}')
        项.append(文字)
    return '排名路径  ｜  ' + '  ｜  '.join(项) if 项 else ''


def 阶段_排名路径吸附文字(页, 轴位, 名, 位):
    持续名 = ('3日持续性', '4日持续性', '5日持续性', '6日持续性')
    速度名 = ('3日改善速度', '4日改善速度', '5日改善速度', '6日改善速度')
    if not ((轴位 == 10 and 名 in 持续名) or (轴位 == 11 and 名 in 速度名)):
        return ''
    return 阶段_排名路径详情文字(页, 位, 名)


def 阶段_更新紧凑读数(页, 位):
    if not hasattr(页, '底部读数') or not getattr(页, '数据', None):
        return
    数据 = 页.数据
    摘要 = 数据['日期'][位]
    if 'OHLC' in 数据:
        开, 高, 低, 收 = 数据['OHLC'][位]
        摘要 += f'  ｜  开 {开:.2f}  高 {高:.2f}  低 {低:.2f}  收 {收:.2f}'
    if hasattr(页, '当前'):
        摘要 += f"  ｜  净值 {页.当前['净值'][位]:.4f}  回撤 {页.当前['回撤'][位]:.2%}"
    页.日期摘要.setText(摘要)
    页.日期摘要.setToolTip(摘要)
    if hasattr(页, '吸附摘要'):
        页.吸附摘要.setText(getattr(页, '光标侧栏吸附文字', '移动光标查看当前曲线数值。'))
    动量项目 = 阶段_动量分数项目(页)
    质量项目 = 阶段_质量分数项目(页)
    EMA项目 = 阶段_EMA项目(页)
    斜率摘要 = ([阶段_动量分数斜率文字(动量项目, 位, True)] if 动量项目 else [])
    斜率摘要.extend(阶段_质量分数斜率文字(内容, 位, True) for 内容 in 质量项目.values())
    斜率摘要.extend(阶段_EMA斜率文字(内容, 位, True) for 内容 in EMA项目.values())
    文 = '指标日斜率  ｜  ' + '  ｜  '.join(斜率摘要) if 斜率摘要 else ''
    异常摘要 = 阶段_异常摘要文字(页, 位)
    if 异常摘要:
        文 = 异常摘要 + ('\n' + 文 if 文 else '')
    排名路径摘要 = 阶段_排名路径摘要文字(页, 位)
    if 排名路径摘要:
        文 = 排名路径摘要 + ('\n' + 文 if 文 else '')
    累计涨幅详情 = 阶段_累计涨幅动量排名详情(页, 位) or 阶段_累计涨幅动量详情(页, 位)
    if 累计涨幅详情:
        文 = 累计涨幅详情 + ('\n' + 文 if 文 else '')
    页.EMA摘要.setText(文)
    斜率明细 = ([阶段_动量分数斜率文字(动量项目, 位)] if 动量项目 else [])
    斜率明细.extend(阶段_质量分数斜率文字(内容, 位) for 内容 in 质量项目.values())
    斜率明细.extend(阶段_EMA斜率文字(内容, 位) for 内容 in EMA项目.values())
    详情 = 阶段_异常详情文字(页, 位)
    排名路径详情 = 阶段_排名路径详情文字(页, 位)
    页.EMA摘要.setToolTip('\n'.join(([详情] if 详情 else []) + ([排名路径详情] if 排名路径详情 else []) + 斜率明细))
    阶段_应用指标摘要展开(页)
    完整读数 = getattr(页, '读数', getattr(页, '详情', None))
    原文 = 完整读数.text().split('\nEMA斜率明细：\n', 1)[0].split('\n指标斜率明细：\n', 1)[0]
    完整明细 = ([详情] if 详情 else []) + ([排名路径详情] if 排名路径详情 else []) + 斜率明细
    if 累计涨幅详情:
        完整明细.append(累计涨幅详情)
    完整读数.setText(原文 + ('\n指标斜率明细：\n' + '\n'.join(完整明细) if 完整明细 else ''))


# V43统一交互入口；业务计算与冻结策略继续由原模块提供。
阶段_统一交互 = runpy.run_path(str(Path(__file__).parent / '90_辅助工具_统一图表交互_V43.py'))
阶段_安装紧凑基础 = 阶段_安装紧凑页面

def 阶段_安装紧凑页面(页, 布局, 工具栏):
    阶段_安装紧凑基础(页, 布局, 工具栏)
    阶段_统一交互['阶段_安装'](页, 工具栏, globals())

def 阶段_更新图形装饰(页):
    阶段_统一交互['阶段_图形装饰'](页)

def 阶段_更新紧凑读数(页, 位):
    阶段_统一交互['阶段_更新读数'](页, 位)

def 阶段_统一吸附文字(页, 轴位, 名, 位):
    return 阶段_统一交互['阶段_吸附文字'](页, 轴位, 名, 位)
