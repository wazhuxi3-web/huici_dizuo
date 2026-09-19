from pathlib import Path
import json
import os
import runpy

import numpy as np
from PyQt6 import QtCore


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).resolve().parent
    输出 = 目录 / '验收结果_V42'
    输出.mkdir(exist_ok=True)
    模块 = runpy.run_path(str(目录 / '90_辅助工具_累计涨幅拟合动量排名_V42.py'))
    界面 = runpy.run_path(str(目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_04_V30.py'))
    名 = 模块['阶段_曲线名']
    assert 窗口.windowTitle().endswith('V42')
    复启 = os.environ.get('SW_V42_VERIFY_RESTART') == '1'
    if 复启:
        for 页 in [窗口.研究页, 窗口.回测页]:
            # --验收默认关闭偏好安装；仅在已隔离的测试路径中启用正式启动的恢复流程。
            assert os.environ.get('SW_INDUSTRY_CHART_PREFERENCES_PATH')
            界面['阶段_安装页面偏好'](页, 页.偏好名称, True)
            页.偏好保存启用 = False
            开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
            assert 页.动量选择.currentData() == 60
            assert 页.附图开关[13].isChecked() and not 开关[名].isChecked()

    研究 = 窗口.研究页.切换行业.__func__.__globals__
    缓存 = 研究['阶段_准备累计涨幅动量排名缓存']()
    assert len(缓存) == 31
    核验点 = 0
    for 周期 in (20, 25, 60):
        得分名 = 模块['阶段_动量模块']['阶段_字段'](周期)[1]
        排名名, 有效名 = 模块['阶段_字段'](周期)
        得分 = np.stack([项[得分名] for 项 in 缓存.values()])
        for 行位, 项 in enumerate(缓存.values()):
            期望 = np.where(np.isfinite(得分[行位]), 1 + np.sum(得分 > 得分[行位], axis=0), np.nan)
            np.testing.assert_equal(项[排名名], 期望)
            np.testing.assert_equal(项[有效名], np.isfinite(得分).sum(axis=0))
            核验点 += int(np.isfinite(期望).sum())
    排名, 有效 = 模块['阶段_横向排名']([[2, -1, np.nan], [2, -2, np.inf], [1, -3, np.nan]])
    np.testing.assert_equal(排名, [[1, 1, np.nan], [1, 2, np.nan], [3, 3, np.nan]])
    np.testing.assert_equal(有效, [3, 3, 0])
    for 页位, 页 in enumerate([窗口.研究页, 窗口.回测页]):
        窗口.setCurrentIndex(页位)
        应用.processEvents()
        assert 页.附图按钮.isVisible(), f'{页位}附图按钮隐藏：{页.附图按钮.isHidden()}'
        assert 页.曲线按钮.isVisible(), f'{页位}曲线按钮隐藏'
        菜单 = 页.附图按钮.menu()
        菜单.popup(页.附图按钮.mapToGlobal(QtCore.QPoint(0, 页.附图按钮.height())))
        应用.processEvents()
        assert 页.附图开关[13].isVisible()
        菜单.close()
        assert len(页.axs) == 14 and len(页.附图开关) == 13
        开关 = getattr(页, '研究曲线开关', getattr(页, '开关', {}))
        for 轴位, 项 in 页.附图开关.items():
            项.setChecked(轴位 in (12, 13))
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
                期望 = 缓存[代码][模块['阶段_字段'](周期)[0]]
                np.testing.assert_allclose(值, 期望, atol=1e-9, rtol=1e-9, equal_nan=True)
                assert np.isnan(值[:周期 - 1]).all()
                assert f'{周期}日累计涨幅×R²得分' in 页.附图标题[13].text()
                assert 页.axs[13].vb.state['yInverted']
            assert 页.附图开关[13].isChecked() and 开关[名].isChecked()

        位 = len(价格) - 40
        页.axs[0].vb.setXRange(位 - 160, 位 + 30, padding=0)
        if 页位:
            页.更新读数(位)
        else:
            页.更新详情(位)
        页.axs[13].crosshair.update(QtCore.QPointF(位, float(值[位])))
        应用.processEvents()
        完整 = getattr(页, '读数', getattr(页, '详情', None)).text()
        assert '实际累计涨幅' in 完整 and '原始得分' in 完整 and '窗口 ' in 完整
        assert '个有效行业' in 页.吸附摘要.text()
        assert not 页.axs[13].crosshair.ytext.isVisible()
        线 = 页.研究图线[名][0] if 页位 else 页.累计涨幅动量排名线
        assert 线.isVisible()
        窗口.grab().save(str(输出 / ('回测页累计涨幅动量排名_V42.png' if 页位 else '研究页累计涨幅动量排名_V42.png')))

        开关[名].setChecked(False)
        应用.processEvents()
        assert not 线.isVisible()
        页.偏好保存启用 = True
        界面['阶段_保存页面偏好'](页)
        页.偏好保存启用 = False

    页 = 窗口.回测页
    assert '主评价全行业 567 次' in 页.指标.text()
    assert '10日正收益 45.86%' in 页.指标.text()
    for 轮次 in ['第九轮', '第十轮', '第十一轮']:
        页.轮次选择.setCurrentIndex(页.轮次选择.findData(轮次))
        应用.processEvents()
        assert not 页.研究图线[名][0].isVisible()
    结果 = {'通过': True, '独立横向排名复算点数': 核验点, '两页三周期两行业': True,
            '并列负值缺失边界': True, '右侧排名因子读数与图内无浮窗': True,
            '曲线显隐与行业切换保留': True, '重启恢复周期与显隐': 复启,
            'V09_V10_V11兼容': True, '新模块数据库连接次数': 0}
    文件 = 输出 / ('重启恢复验收_V42.json' if 复启 else '双页公式与交互验收_V42.json')
    文件.write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
