"""验收60日涨幅排名严格小于20的新V11及底座集成。"""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from PyQt6 import QtCore


def 阶段_验收(窗口, 应用):
    目录 = Path(__file__).resolve().parent
    输出 = 目录 / '验收结果_V40'
    输出.mkdir(exist_ok=True)
    根 = 目录.parent / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01'
    研究 = 根 / '入场验证结果_策略V11前十九名双EMA改善与温和动量'
    废弃研究 = 根 / '入场验证结果_策略V11排名大于二十双EMA改善_废弃'
    决策 = json.loads((研究 / 'V11回测结果.json').read_text(encoding='utf-8'))
    条件 = pd.read_csv(研究 / '入场信号当时条件_V11.csv')
    事件 = pd.read_csv(研究 / '全部入场事件与评价_V11.csv.gz', low_memory=False)
    页 = 窗口.回测页

    assert 窗口.currentIndex() == 1 and 窗口.windowTitle().endswith('V40')
    assert 页.轮次选择.currentData() == '第十一轮' and 页.轮次选择.count() == 11
    assert 页.配置['规格'] == '前十九名六十日涨幅排名双EMA改善与温和六十日动量V11入场规则'
    assert 页.配置['冻结状态'].startswith('回测候选，未冻结')
    assert 废弃研究.is_dir() and (废弃研究 / 'V11回测结果.json').is_file()
    assert len(条件) == 决策['原始信号数'] == 8195
    assert 条件['主评价保留'].astype(bool).sum() == 决策['事件数'] == 966
    assert len(事件) == len(条件) * 10
    assert (条件['官方行业六十日累计涨幅行业排名'] < 20).all()
    assert not (条件['官方行业六十日累计涨幅行业排名'] == 20).any()
    assert (条件['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0).all()
    assert (条件['行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'] > 0).all()
    assert (条件['行业入场研究六十日回归动量原始日变化'] <= .2 + 1e-12).all()
    assert (条件['官方行业二十四交易日风险调整趋势质量分数'] <= 条件['行业入场研究二十四日质量分历史第九十百分位值']).all()
    assert (条件['官方行业价格六十日指数移动平均值日变化'] > 0).all()
    for 滞后 in [0, 1, 2]:
        assert (条件[f'前{滞后}日收盘价'] >= 条件[f'前{滞后}日价格EMA60']).all()

    主 = 事件[(事件['观察期'] == 10) & np.isclose(事件['每边费用'], .001)
             & 事件['主评价保留'].astype(bool) & 事件['二十日观察完整'].astype(bool)
             & (事件['信号日期'] >= '2018-01-01')]
    assert len(主) == 决策['主评价有效事件数'] == 567
    assert f'主评价全行业 {len(主)} 次' in 页.指标.text()
    assert '10日正收益 45.86%' in 页.指标.text()
    assert '平均扣费收益 -0.18%' in 页.指标.text()
    assert '相对匹配 —' in 页.指标.text() and '已冻结' not in 页.指标.text()
    assert 页.对比表.columnCount() == 22 and 页.对比表.rowCount() == 5

    首 = 条件.loc[条件['主评价保留'].astype(bool)].iloc[0]
    页.行业选择.setCurrentIndex(页.行业选择.findData(首['行业代码']))
    应用.processEvents()
    笔 = next(x for x in 页.成交 if x['信号日期'] == 首['信号日期'])
    页.更新读数(笔['成交序号'])
    文字 = 页.吸附摘要.text()
    assert '60日涨幅排名' in 文字 and '要求<20' in 文字 and '要求>20' not in 文字
    assert '60日涨幅排名EMA60' in 文字 and '图面方向斜率' in 文字
    assert '60日动量排名EMA60' in 文字 and 文字.count('要求>0') >= 2
    assert '60日动量原始日变化' in 文字 and '没有下限' in 文字
    assert '24日质量分' in 文字 and '价格EMA60' in 文字
    页.axs[0].crosshair.update(QtCore.QPointF(笔['成交序号'], 笔['成交价格']))
    应用.processEvents()
    窗口.grab().save(str(输出 / '第十一轮排名前十九V11入场标记与条件读数_V40.png'))

    for 轮次 in ['第九轮', '第十轮', '第十一轮']:
        页.轮次选择.setCurrentIndex(页.轮次选择.findData(轮次))
        应用.processEvents()
    结果 = {
        '通过': True, '排名大于二十V11已留档': True, 'V11原始信号数': 8195,
        'V11去重入场数': 966, '主评价10日有效事件数': 567,
        '涨幅排名严格小于二十逐笔通过': True, '第二十名逐笔排除': True,
        '双排名EMA60图面方向斜率逐笔通过': True,
        'K线入场标记': True, '右侧条件读数': True,
        '十一轮兼容': True, '数据库连接次数': 0,
    }
    (输出 / '第十一轮排名前十九验收_V40.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
