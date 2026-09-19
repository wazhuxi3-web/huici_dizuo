from pathlib import Path
import json
import numpy as np
import pandas as pd
from PyQt6 import QtCore


def 阶段_验收(窗口, 应用):
    输出 = Path(__file__).resolve().parent / '验收结果_V30'
    输出.mkdir(exist_ok=True)
    根 = 输出.parent.parent
    研究 = 根 / '39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V09b'
    页 = 窗口.回测页
    决策 = json.loads((研究 / 'V09选择与验收.json').read_text(encoding='utf-8'))
    事件数 = int(决策['事件数'])
    主评价数 = int(决策['主评价10日有效事件数'])
    assert 窗口.currentIndex() == 1 and 页.轮次选择.currentData() == '第九轮' and 页.轮次选择.count() == 9
    assert f'主评价全行业 {主评价数} 次' in 页.指标.text()
    总数 = 0
    有参照数 = 0
    无参照数 = 0
    for 序号, 行业 in enumerate(页.清单['行业']):
        页.行业选择.setCurrentIndex(页.行业选择.findData(行业['行业代码']))
        for 笔 in 页.成交:
            t = 笔['成交序号']
            s = t - 1
            条件 = 页.入场条件[笔['信号日期']]
            assert 页.数据['日期'][s] == 笔['信号日期'] and 页.数据['OHLC'][t][0] == 笔['成交价格']
            assert 条件['前一交易日官方行业六十日累计涨幅行业排名'] > 15
            assert 7 <= 条件['官方行业六十日累计涨幅行业排名'] <= 15
            assert 条件['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0
            assert 0 <= 条件['行业入场研究二十五日回归动量原始日变化'] <= 3
            assert 条件['官方行业六十交易日风险调整趋势质量分数'] <= 条件['行业入场研究六十日质量分历史第九十百分位值']
            assert 条件['官方行业价格六十日指数移动平均值日变化'] > 0
            for k in [0, 1, 2]:
                assert 条件[f'前{k}日收盘价'] >= 条件[f'前{k}日价格EMA60']
            q = np.asarray(页.研究数据['日记录']['官方行业六十交易日风险调整趋势质量分数'], float)
            c = np.asarray(页.数据['OHLC'], float)[:, 3]
            符合 = np.flatnonzero(q[s-30:s] > 10)
            参照日 = 条件.get('行业入场研究六十日质量最近历史高质量参照日期', '')
            if len(符合):
                k = int(s - 30 + 符合[-1])
                assert isinstance(参照日, str) and 参照日 == 页.数据['日期'][k]
                assert np.isclose(条件['行业入场研究六十日质量最近历史高质量参照质量分'], q[k])
                assert np.isclose(条件['行业入场研究六十日质量最近历史高质量参照收盘价'], c[k])
                assert (q[s] - q[k]) * (c[s] - c[k]) > 0
                有参照数 += 1
            else:
                assert not isinstance(参照日, str) or not 参照日
                无参照数 += 1
        总数 += len(页.成交)
        价格 = np.asarray(页.数据['OHLC'], float)[:, 3]
        for n in [20, 60]:
            np.testing.assert_allclose(页.研究图面值['价格EMA' + str(n)], pd.Series(价格).ewm(span=n, adjust=False).mean(), rtol=1e-12)
        if (序号 + 1) % 10 == 0:
            print(f'V09已核对{序号+1}行业', flush=True)
    assert 总数 == 事件数
    assert 有参照数 + 无参照数 == 总数 and 总数 == 事件数

    for 轮次 in ['首轮', '第二轮', '第三轮', '第四轮', '第五轮', '第六轮', '第七轮', '第八轮', '第九轮']:
        页.轮次选择.setCurrentIndex(页.轮次选择.findData(轮次))
        应用.processEvents()
        assert '价格EMA60' in 页.研究图面值
    页.轮次选择.setCurrentIndex(页.轮次选择.findData('第九轮'))
    应用.processEvents()

    for 行业 in 页.清单['行业']:
        页.行业选择.setCurrentIndex(页.行业选择.findData(行业['行业代码']))
        if 页.成交:
            break
    笔 = 页.成交[0]
    t = 笔['成交序号']
    for 轴位, 控件 in 页.附图开关.items():
        控件.setChecked(轴位 in (4, 7))
    页.动量选择.setCurrentIndex(页.动量选择.findData(25))
    左 = max(0, t-70)
    右 = min(len(页.日期)-1, t+35)
    页.axs[0].vb.setXRange(左, 右, padding=0)
    应用.processEvents()
    可见行情 = np.asarray(页.数据['OHLC'], float)[左:右+1]
    页.axs[0].vb.setYRange(float(可见行情[:, 2].min()) * .97, float(可见行情[:, 1].max()) * 1.03, padding=0)
    页.axs[0].crosshair.update(QtCore.QPointF(t + .1, 笔['成交价格']))
    页.更新读数(t)
    assert '要求0—3' in 页.吸附摘要.text()
    assert ('质量×价格方向乘积' in 页.吸附摘要.text() or '没有60日质量分>10' in 页.吸附摘要.text())
    应用.processEvents()
    assert '排名EMA60' in 页.吸附摘要.text()
    窗口.grab().save(str(输出 / 'V09六十日排名质量入场_V34.png'))

    页.明细显示.setChecked(True)
    页.明细页.setCurrentIndex(3)
    页.明细窗口.resize(1420, 550)
    assert 页.对比表.columnCount() == 16 and 页.对比表.rowCount() == 5
    应用.processEvents()
    页.明细窗口.grab().save(str(输出 / 'V05至V09对比_V34.png'))
    页.明细显示.setChecked(False)

    assert 决策['规格'] == '六十日排名与六十日质量V09入场规则' and 决策['状态'] == '用户已确认冻结'
    结果 = {
        '通过': True, '第九轮31行业事件数': 总数, '主评价事件数': 主评价数,
        '逐笔60日排名与排名EMA60': True, '逐笔动量零至三': True,
        '逐笔60日质量分位与最近参照关系': True,
        'V09实际有参照事件数': 有参照数, 'V09实际无参照事件数': 无参照数,
        '界面兼容无历史高质量参照允许通过': True,
        '逐笔三日不低于EMA60且EMA60上升': True, '两页价格EMA': True,
        '九轮兼容': True, '五版本比较': True, 'V09冻结状态展示': True,
    }
    (输出 / '第九轮验收_V34.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)
