"""验证选择、重绘、重启、可见读数和实际控件点击；测试偏好与用户文件隔离。"""
from pathlib import Path
import json
import os
import runpy
import numpy as np
from PyQt6 import QtCore, QtTest


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).parent
    输出 = 目录 / '验收结果_V43'
    输出.mkdir(exist_ok=True)
    共用 = runpy.run_path(str(目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_04_V30.py'))
    新版 = 共用['阶段_统一交互']
    重启 = os.environ.get('SW_V43_VERIFY_RESTART') == '1'
    assert os.environ.get('SW_INDUSTRY_CHART_PREFERENCES_PATH')
    for 页位, 页 in enumerate((窗口.研究页, 窗口.回测页)):
        窗口.setCurrentIndex(页位)
        应用.processEvents()
        开关 = 新版['阶段_曲线开关'](页)
        if 重启:
            共用['阶段_恢复页面偏好'](页)
            应用.processEvents()
            assert 页.动量选择.currentData() == 60
            assert 开关['动量排名EMA20'].isChecked()
            assert not 开关['行业排名'].isChecked()
            assert not 开关['动量排名EMA5'].isChecked()
            assert not 开关['动量排名EMA60'].isChecked()
            assert not 开关['EMA10'].isChecked() and 开关['EMA20'].isChecked() and not 开关['EMA60'].isChecked()
        assert not 页.口径控制条.isVisible()
        assert not 页.附图按钮.isVisible() and not 页.曲线按钮.isVisible()
        for 位, 项 in 页.附图开关.items():
            项.setChecked(位 in (5, 6, 7))
        for 名 in ['行业排名', '动量排名EMA5', '动量排名EMA60', '10日涨幅排名', '20日涨幅排名', '60日涨幅排名', 'EMA10', 'EMA60', '20日质量分', '25日质量分', '60日质量分']:
            开关[名].setChecked(False)
        for 名 in ['动量排名EMA20', 'EMA20', '24日质量分']:
            开关[名].setChecked(True)
        应用.processEvents()
        QtTest.QTest.mouseClick(页.图层设置按钮[5], QtCore.Qt.MouseButton.LeftButton)
        应用.processEvents()
        assert 页.设置面板.isVisible() and 页.设置图层选择.currentIndex() == 5
        assert 开关['动量排名EMA20'].isVisible()
        # 实际控件点击两次：关闭后重开，不经过图内图例。
        for 期望 in [False, True]:
            QtTest.QTest.mouseClick(开关['动量排名EMA20'], QtCore.Qt.MouseButton.LeftButton)
            应用.processEvents()
            assert 开关['动量排名EMA20'].isChecked() == 期望
            线 = [线 for 线 in 新版['阶段_曲线清单'](页, 5) if 线.opts['name'] == '动量排名EMA20'][0]
            assert 线.isVisible() == 期望
        页.周期代理[1].setCurrentIndex(2)
        应用.processEvents()
        assert 页.动量选择.currentData() == 60
        assert all(项.currentData() == 60 for 项 in 页.周期代理)
        保存前 = 共用['阶段_当前页面偏好'](页)
        for 代码 in ['801960.SI', '801010.SI', '801780.SI', '801960.SI']:
            页.行业选择.setCurrentIndex(页.行业选择.findData(代码))
            应用.processEvents()
            assert 共用['阶段_当前页面偏好'](页) == 保存前
            assert [线.opts['name'] for 线 in 新版['阶段_曲线清单'](页, 5) if 线.isVisible()] == ['动量排名EMA20']
            assert [线.opts['name'] for 线 in 新版['阶段_曲线清单'](页, 6) if 线.isVisible()] == ['EMA20']
            assert all(not getattr(轴, 'legend', None) or not 轴.legend.isVisible() for 轴 in 页.axs)
        位 = len(页.日期) - 40
        页.当前吸附轴位, 页.当前吸附名称 = 7, '24日质量分'
        新版['阶段_更新读数'](页, 位)
        附图行 = {轴: 行 for 轴, _, 行 in 页.当前可见读数 if 轴}
        assert set(附图行) == {5, 6, 7}
        assert [行[0] for 行 in 附图行[7]] == ['24日质量分']
        原文 = getattr(页, '读数', getattr(页, '详情', None)).text()
        for 禁词 in ['区间年化收益率', '年化波动率', '原始得分', '升/平/降', '全成分', '未平滑']:
            assert 禁词 not in 原文, 禁词
        assert '斜率' in 原文 and '24日质量分' in 页.吸附摘要.text()
        assert 'R²' not in 页.吸附摘要.text()
        # 独立核对排名图形斜率、动量原始斜率和空值。
        线 = [线 for 线 in 新版['阶段_曲线清单'](页, 5) if 线.isVisible()][0]
        数组 = getattr(页, '研究图面值', getattr(页, '图面数值', {}))['动量排名EMA20']
        行 = 新版['阶段_单行读数'](页, 5, 线, 位)
        assert abs(float(行[2].split('（')[0]) - (数组[位-1] - 数组[位])) < 1e-6
        assert 新版['阶段_单行读数'](页, 5, 线, 0)[2] == '—'
        线 = 新版['阶段_曲线清单'](页, 4)[0]
        数组 = getattr(页, '研究图面值', getattr(页, '图面数值', {}))['回归动量分数×100']
        行 = 新版['阶段_单行读数'](页, 4, 线, 位)
        assert abs(float(行[2]) - (数组[位] - 数组[位-1]) / 100) < 1e-6
        页.axs[0].vb.setXRange(位 - 180, 位 + 30, padding=0)
        应用.processEvents()
        窗口.grab().save(str(输出 / f'{页位}_设置面板_V43.png'))
        页.设置按钮.setChecked(False)
        页.完整读数按钮.click()
        应用.processEvents()
        页.读数窗口.grab().save(str(输出 / f'{页位}_完整读数_V43.png'))
        页.读数窗口.hide()
        窗口.grab().save(str(输出 / f'{页位}_图表_V43.png'))
        页.偏好保存启用 = True
        共用['阶段_保存页面偏好'](页)
        页.偏好保存启用 = False
    assert '主评价全行业 567 次' in 窗口.回测页.指标.text()
    assert '10日正收益 45.86%' in 窗口.回测页.指标.text()
    结果 = {'通过': True, '两页四次行业切换选择不变': True, '控件实际点击': True,
        '曲线周期四图联动': True, '完整读数仅显示所选指标': True, '排名及原始动量斜率独立核对': True,
        '图内无可点击图例': True, '跨进程恢复': 重启, 'V11结果不变': True}
    (输出 / ('重启验收_V43.json' if 重启 else '交互验收_V43.json')).write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
