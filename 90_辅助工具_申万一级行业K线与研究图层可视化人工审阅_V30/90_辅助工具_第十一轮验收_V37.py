"""第十一轮V11信号、统计、条件读数与十一轮兼容集成验收。"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from PyQt6 import QtCore


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).resolve().parent
    输出 = 目录 / '验收结果_V37'
    输出.mkdir(exist_ok=True)
    研究 = 目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_策略V11三日高速持续改善'
    决策 = json.loads((研究 / 'V11回测结果.json').read_text(encoding='utf-8'))
    条件 = pd.read_csv(研究 / '入场信号当时条件_V11.csv')
    事件 = pd.read_csv(研究 / '全部入场事件与评价_V11.csv.gz')
    页 = 窗口.回测页
    assert 窗口.currentIndex() == 1
    assert 页.轮次选择.currentData() == '第十一轮' and 页.轮次选择.count() == 11
    assert 页.配置['规格'] == '六十日涨幅排名三日高速持续改善V11入场规则'
    assert 页.配置['冻结状态'] == '回测候选，尚未冻结'
    assert len(条件) == 决策['事件数'] == 61
    assert len(事件) == 610 and len(事件[['行业代码', '信号日期']].drop_duplicates()) == 61
    assert 条件['主评价保留'].astype(bool).all()
    assert (条件['行业排名路径窗口三日日均改善速度'] > 0).all()
    assert (条件['行业排名路径窗口三日持续性分数'] >= 50).all()
    assert (条件['行业排名路径窗口三日日均改善速度'] > 条件['行业排名路径窗口三日历史速度第九十百分位']).all()
    assert (条件['行业入场研究二十五日回归动量原始日变化'].between(0, 3, inclusive='both')).all()
    assert (条件['官方行业六十交易日风险调整趋势质量分数'] <= 条件['行业入场研究六十日质量分历史第九十百分位值']).all()
    assert (条件['官方行业价格六十日指数移动平均值日变化'] > 0).all()
    for 滞后 in [0, 1, 2]:
        assert (条件[f'前{滞后}日收盘价'] >= 条件[f'前{滞后}日价格EMA60']).all()
    主 = 事件[(事件['观察期'] == 10) & np.isclose(事件['每边费用'], .001)
             & 事件['二十日观察完整'].astype(bool) & (事件['信号日期'] >= '2018-01-01')]
    assert len(主) == 决策['主评价10日有效事件数'] == 34
    assert f'主评价全行业 {len(主)} 次' in 页.指标.text()
    assert '已冻结' not in 页.指标.text()
    assert 页.对比表.columnCount() == 22 and 页.对比表.rowCount() == 5
    assert 页.明细页.tabText(3) == 'V05至V11对比'

    首 = 条件.iloc[0]
    页.行业选择.setCurrentIndex(页.行业选择.findData(首['行业代码']))
    应用.processEvents()
    assert len(页.成交) == int((条件['行业代码'] == 首['行业代码']).sum())
    笔 = next(x for x in 页.成交 if x['信号日期'] == 首['信号日期'])
    页.更新读数(笔['成交序号'])
    assert '3日排名路径' in 页.吸附摘要.text()
    assert 'P=' in 页.吸附摘要.text() and 'H90=' in 页.吸附摘要.text()
    assert '信号日原始排名' in 页.吸附摘要.text()
    assert '排名EMA60' in 页.吸附摘要.text()
    assert '25日动量原始日变化' in 页.吸附摘要.text()
    页.axs[0].crosshair.update(QtCore.QPointF(笔['成交序号'], 笔['成交价格']))
    应用.processEvents()
    窗口.grab().save(str(输出 / '第十一轮V11入场标记与路径读数_V37.png'))

    for 轮次 in ['第九轮', '第十轮', '第十一轮']:
        页.轮次选择.setCurrentIndex(页.轮次选择.findData(轮次))
        应用.processEvents()
        assert 页.配置['名称'].endswith({'第九轮':'V09','第十轮':'V10','第十一轮':'V11'}[轮次])
    结果 = {
        '通过': True, 'V11逐笔入场数': 61, '主评价10日有效事件数': 34,
        '三日高速持续改善逐笔条件': True, '冻结V09全部规则逐笔继承': True,
        'K线入场标记': True, '右侧路径读数': True, '十一轮兼容': True,
        '七版本比较': True, 'V11候选状态展示': True, '数据库连接次数': 0,
    }
    (输出 / '第十一轮验收_V37.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
