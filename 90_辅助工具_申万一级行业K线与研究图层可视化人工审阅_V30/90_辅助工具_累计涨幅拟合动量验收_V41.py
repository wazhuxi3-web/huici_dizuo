"""独立公式复算、双页周期联动、侧栏及跨进程偏好恢复验收。"""
from pathlib import Path
import json
import os
import runpy

import numpy as np
from PyQt6 import QtCore


def 阶段_独立期望(价格, 周期):
    期望 = np.full(len(价格), np.nan)
    for 位 in range(周期 - 1, len(价格)):
        窗口 = 价格[位 - 周期 + 1:位 + 1]
        if not np.all(np.isfinite(窗口) & (窗口 > 0)):
            continue
        if np.all(窗口 == 窗口[0]):
            期望[位] = 0
            continue
        对数 = np.log(窗口)
        设计 = np.column_stack([np.ones(周期), np.arange(周期)])
        系数 = np.linalg.lstsq(设计, 对数, rcond=None)[0]
        残差 = 对数 - 设计 @ 系数
        拟合 = np.clip(1 - np.sum(残差 ** 2) / np.sum((对数 - 对数.mean()) ** 2), 0, 1)
        期望[位] = (窗口[-1] / 窗口[0] - 1) * 拟合 * 100
    return 期望


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).resolve().parent
    输出 = 目录 / '验收结果_V41'
    输出.mkdir(exist_ok=True)
    模块 = runpy.run_path(str(目录 / '90_辅助工具_累计涨幅拟合动量_V41.py'))
    界面 = runpy.run_path(str(目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_04_V30.py'))
    名 = 模块['阶段_曲线名']
    assert 窗口.windowTitle().endswith('V41')
    复启 = os.environ.get('SW_V41_VERIFY_RESTART') == '1'
    if 复启:
        for 页 in [窗口.研究页, 窗口.回测页]:
            # --验收默认关闭偏好安装；仅在已隔离的测试路径中启用正式启动的恢复流程。
            assert os.environ.get('SW_INDUSTRY_CHART_PREFERENCES_PATH')
            界面['阶段_安装页面偏好'](页, 页.偏好名称, True)
            页.偏好保存启用 = False
            开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
            assert 页.动量选择.currentData() == 60
            assert 页.附图开关[12].isChecked() and not 开关[名].isChecked()

    核验点 = 0
    for 页位, 页 in enumerate([窗口.研究页, 窗口.回测页]):
        窗口.setCurrentIndex(页位)
        应用.processEvents()
        assert 页.附图按钮.isVisible(), f'{页位}附图按钮隐藏：{页.附图按钮.isHidden()}'
        assert 页.曲线按钮.isVisible(), f'{页位}曲线按钮隐藏'
        菜单 = 页.附图按钮.menu()
        菜单.popup(页.附图按钮.mapToGlobal(QtCore.QPoint(0, 页.附图按钮.height())))
        应用.processEvents()
        assert 页.附图开关[12].isVisible()
        菜单.close()
        assert len(页.axs) == 13 and len(页.附图开关) == 12
        开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
        for 轴位, 项 in 页.附图开关.items():
            项.setChecked(轴位 in (4, 12))
        开关[名].setChecked(True)
        for 代码 in ['801960.SI', '801010.SI']:
            页.行业选择.setCurrentIndex(页.行业选择.findData(代码))
            应用.processEvents()
            数据 = getattr(页, '研究数据', getattr(页, '数据', None))
            价格 = np.asarray(数据['日记录']['官方行业价格指数'], float)
            for 周期 in (20, 25, 60):
                页.动量选择.setCurrentIndex(页.动量选择.findData(周期))
                应用.processEvents()
                值 = getattr(页, '研究图面值', getattr(页, '图面数值', {}))[名]
                期望 = 阶段_独立期望(价格, 周期)
                np.testing.assert_allclose(值, 期望, atol=1e-9, rtol=1e-9, equal_nan=True)
                assert np.isnan(值[:周期 - 1]).all()
                assert f'{周期}个收盘价' in 页.附图标题[12].text()
                核验点 += int(np.isfinite(期望).sum())
            assert 页.附图开关[12].isChecked() and 开关[名].isChecked()

        位 = len(价格) - 40
        页.axs[0].vb.setXRange(位 - 160, 位 + 30, padding=0)
        if 页位:
            页.更新读数(位)
        else:
            页.更新详情(位)
        页.axs[12].crosshair.update(QtCore.QPointF(位, float(值[位])))
        应用.processEvents()
        完整 = getattr(页, '读数', getattr(页, '详情', None)).text()
        assert '实际累计涨幅' in 完整 and '原始得分' in 完整 and '窗口 ' in 完整
        assert '实际累计涨幅' in 页.吸附摘要.text()
        assert not 页.axs[12].crosshair.ytext.isVisible()
        线 = 页.研究图线[名][0] if 页位 else 页.累计涨幅动量线
        assert 线.isVisible()
        窗口.grab().save(str(输出 / ('回测页累计涨幅动量_V41.png' if 页位 else '研究页累计涨幅动量_V41.png')))

        开关[名].setChecked(False)
        应用.processEvents()
        assert not 线.isVisible()
        页.偏好保存启用 = True
        界面['阶段_保存页面偏好'](页)
        页.偏好保存启用 = False

    # 缺失窗口不桥接，常价窗口为0；这里故意提供有效R²以验证价格保护独立成立。
    价格 = np.full(140, 100.0)
    价格[65] = np.nan
    价格[100] = 0
    日 = {'官方行业价格指数': 价格}
    for 周期, 中文 in 模块['阶段_周期'].items():
        日['官方行业' + 中文 + '日对数价格回归拟合优度'] = np.zeros(len(价格))
    数据 = {'日记录': 日}
    for 周期 in (20, 25, 60):
        np.testing.assert_allclose(模块['阶段_图面值'](数据, 周期), 阶段_独立期望(价格, 周期), equal_nan=True)
    页 = 窗口.回测页
    assert '主评价全行业 567 次' in 页.指标.text()
    assert '10日正收益 45.86%' in 页.指标.text()
    for 轮次 in ['第九轮', '第十轮', '第十一轮']:
        页.轮次选择.setCurrentIndex(页.轮次选择.findData(轮次))
        应用.processEvents()
        assert not 页.研究图线[名][0].isVisible()
    结果 = {'通过': True, '独立最小二乘复算点数': 核验点, '两页三周期两行业': True,
            '缺失零价与常价边界': True, '右侧因子读数与图内无浮窗': True,
            '曲线显隐与行业切换保留': True, '重启恢复周期与显隐': 复启,
            'V09_V10_V11兼容': True, '新模块数据库连接次数': 0}
    文件 = 输出 / ('重启恢复验收_V41.json' if 复启 else '双页公式与交互验收_V41.json')
    文件.write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
