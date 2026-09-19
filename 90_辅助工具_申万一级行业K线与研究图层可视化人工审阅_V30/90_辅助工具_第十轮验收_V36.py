"""第十轮V10逐笔条件、十轮兼容、比较表和K线标记集成验收。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from PyQt6 import QtCore


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).resolve().parent
    输出 = 目录 / '验收结果_V36'
    输出.mkdir(exist_ok=True)
    研究 = 目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V10'
    决策 = json.loads((研究 / 'V10回测结果.json').read_text(encoding='utf-8'))
    页 = 窗口.回测页
    assert 窗口.currentIndex() == 1
    assert 页.轮次选择.currentData() == '第十轮' and 页.轮次选择.count() == 10
    assert 页.配置['规格'] == '六十日回归动量排名与二十四日质量V10入场规则'
    assert 页.配置['冻结状态'] == '用户已确认冻结'
    assert f"主评价全行业 {决策['主评价10日有效事件数']} 次" in 页.指标.text()
    assert '已冻结' in 页.指标.text()

    排名 = '官方行业六十日对数价格回归动量行业排名'
    排名斜率 = '行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'
    动量变化 = '行业入场研究二十五日回归动量原始日变化'
    质量 = '官方行业二十四交易日风险调整趋势质量分数'
    质量阈值 = '行业入场研究二十四日质量分历史第九十百分位值'
    参照前缀 = '行业入场研究二十四日质量最近历史高质量'
    全条件 = pd.read_csv(研究 / '入场信号当时条件_V10.csv')
    主条件 = 全条件[全条件['主评价保留'].astype(bool)].copy()
    总数 = len(主条件)
    有参照 = 主条件[参照前缀 + '参照存在条件'].astype(bool)
    有参照数, 无参照数 = int(有参照.sum()), int((~有参照).sum())
    assert 总数 == 决策['事件数'] == 91
    assert 有参照数 + 无参照数 == 总数
    assert ((主条件[排名] >= 7) & (主条件[排名] <= 15) & (主条件['前一交易日' + 排名] > 15)).all()
    assert (主条件[排名斜率] > 0).all() and 主条件[动量变化].between(0, 3, inclusive='both').all()
    assert (主条件[质量] <= 主条件[质量阈值]).all()
    assert (主条件['官方行业价格六十日指数移动平均值日变化'] > 0).all()
    for 滞后 in [0, 1, 2]:
        assert (主条件[f'前{滞后}日收盘价'] >= 主条件[f'前{滞后}日价格EMA60']).all()
    assert (主条件.loc[有参照, '行业入场研究二十四日质量价格关系乘积'] > 0).all()
    assert 主条件.loc[~有参照, '行业入场研究二十四日质量价格关系乘积'].isna().all()

    首个行业 = 主条件.iloc[0]['行业代码']
    页.行业选择.setCurrentIndex(页.行业选择.findData(首个行业))
    应用.processEvents()
    笔 = 页.成交[0]
    页.更新读数(笔['成交序号'])
    assert '信号日原始排名' in 页.吸附摘要.text()
    assert '排名EMA60' in 页.吸附摘要.text()
    assert '25日动量原始日变化' in 页.吸附摘要.text()
    assert ('质量×价格方向乘积' in 页.吸附摘要.text() or '没有24日质量分>10' in 页.吸附摘要.text())
    assert 页.对比表.columnCount() == 19 and 页.对比表.rowCount() == 5
    assert 页.明细页.tabText(3) == 'V05至V10对比'
    页.axs[0].crosshair.update(QtCore.QPointF(笔['成交序号'], 笔['成交价格']))
    应用.processEvents()
    窗口.grab().save(str(输出 / '第十轮V10入场标记_V36.png'))

    结果 = {
        '通过': True,
        'V10逐笔入场数': 总数,
        '主评价10日有效事件数': int(决策['主评价10日有效事件数']),
        '有历史高质量参照买点数': 有参照数,
        '无参照放行买点数': 无参照数,
        '60日动量排名与排名EMA60': True,
        '25日动量日变化零至三': True,
        '24日质量分位和质量价格关系': True,
        '价格EMA60上升且连续三日站线': True,
        '十轮兼容': True,
        '六版本比较': True,
        'K线入场标记': True,
        'V10冻结状态展示': True,
    }
    (输出 / '第十轮验收_V36.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
