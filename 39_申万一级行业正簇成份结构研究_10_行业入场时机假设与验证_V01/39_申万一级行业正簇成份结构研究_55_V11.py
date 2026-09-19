"""独立复核V11候选的新条件、去重和逐笔收益。"""
from pathlib import Path
import json
import runpy

import numpy as np
import pandas as pd


目录 = Path(__file__).resolve().parent
输出 = 目录 / '入场验证结果_策略V11前十九名双EMA改善与温和动量'
前缀 = '行业入场研究'


def 运行():
    准备 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    with np.load(目录 / '入场验证结果_V03/入场特征与事件_V03.npz', allow_pickle=False) as f:
        输入 = {k: f[k] for k in f.files}
    with np.load(目录 / '入场验证结果_V10/入场特征与事件_V10.npz', allow_pickle=False) as f:
        V10 = {k: f[k] for k in f.files}
    with np.load(输出 / '入场特征与事件_V11.npz', allow_pickle=False) as f:
        已存 = {k: f[k] for k in f.files}

    涨幅排名 = 输入['既有/官方行业六十日累计涨幅行业排名']
    涨幅EMA = pd.DataFrame(涨幅排名.T).ewm(span=60, adjust=False).mean().to_numpy().T
    涨幅EMA斜率 = 准备['阶段_滞后'](涨幅EMA) - 涨幅EMA
    动量排名 = 输入['既有/官方行业六十日对数价格回归动量行业排名']
    动量排名EMA = pd.DataFrame(动量排名.T).ewm(span=60, adjust=False).mean().to_numpy().T
    动量排名斜率 = 准备['阶段_滞后'](动量排名EMA) - 动量排名EMA
    动量 = 输入['既有/官方行业六十日对数价格回归动量分数']
    动量变化 = 动量 - 准备['阶段_滞后'](动量)
    质量 = 输入['既有/官方行业二十四交易日风险调整趋势质量分数']
    质量P90 = V10['行业入场研究二十四日质量分历史第九十百分位值']
    质量条件 = np.isfinite(质量) & np.isfinite(质量P90) & (质量 <= 质量P90)
    关系 = V10['行业入场研究二十四日质量最近历史高质量价格正向关系条件'].astype(bool)
    价格升 = np.isfinite(V10['官方行业价格六十日指数移动平均值日变化']) & (V10['官方行业价格六十日指数移动平均值日变化'] > 0)
    三日站线 = V10['行业入场研究连续三日不低于价格六十日指数均线条件'].astype(bool)
    原始 = ((涨幅排名 < 20) & np.isfinite(涨幅排名) & (涨幅EMA斜率 > 0) & np.isfinite(涨幅EMA斜率)
          & (动量排名斜率 > 0) & np.isfinite(动量排名斜率)
          & (动量变化 <= .2) & np.isfinite(动量变化)
          & 质量条件 & 关系 & 价格升 & 三日站线)
    保留 = 准备['阶段_去重'](原始)
    规格 = '前十九名六十日涨幅排名双EMA改善与温和六十日动量V11入场规则'
    np.testing.assert_array_equal(原始, 已存['规格/' + 规格 + '/原始'])
    np.testing.assert_array_equal(保留, 已存['规格/' + 规格 + '/保留'])

    信号 = pd.read_csv(输出 / '入场信号当时条件_V11.csv')
    清单 = pd.read_csv(输出 / '入场清单_V11.csv')
    事件 = pd.read_csv(输出 / '全部入场事件与评价_V11.csv.gz', low_memory=False)
    结果 = json.loads((输出 / 'V11回测结果.json').read_text(encoding='utf-8'))
    assert len(信号) == int(原始.sum()) == 结果['原始信号数']
    assert len(清单) == int(保留.sum()) == 结果['二十交易日去重后信号数']
    assert (信号['官方行业六十日累计涨幅行业排名'] < 20).all()
    assert (信号['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0).all()
    assert (信号['行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'] > 0).all()
    assert (信号['行业入场研究六十日回归动量原始日变化'] <= .2 + 1e-12).all()
    assert (信号['官方行业二十四交易日风险调整趋势质量分数'] <= 信号['行业入场研究二十四日质量分历史第九十百分位值']).all()
    assert (信号['官方行业价格六十日指数移动平均值日变化'] > 0).all()
    assert signal_bool_all(信号['行业入场研究连续三日不低于价格六十日指数均线条件'])
    for lag in [0, 1, 2]:
        assert (信号[f'前{lag}日收盘价'] >= 信号[f'前{lag}日价格EMA60']).all()
    for _, g in 清单.sort_values(['行业代码', '日期索引']).groupby('行业代码'):
        assert len(g) < 2 or (np.diff(g['日期索引'].to_numpy()) > 20).all()

    样本 = 事件[事件['主评价保留'].astype(bool) & np.isclose(事件['每边费用'], .001)]
    抽查 = 样本.dropna(subset=[前缀 + '观察期扣费收益率'])
    数据 = 准备['阶段_读取']()
    代码 = [x['行业代码'] for x in 元['行业']]
    行情 = np.asarray([数据['数据'][c]['OHLC'] for c in 代码], dtype=float)
    for r in 抽查.itertuples(index=False):
        i, t, h = int(r.行业索引), int(r.日期索引), int(r.观察期)
        期望 = 行情[i, t+h, 3] * .999 / (行情[i, t+1, 0] * 1.001) - 1
        实际 = getattr(r, 前缀 + '观察期扣费收益率')
        assert np.isclose(实际, 期望)

    复核 = {
        '通过': True, '原始信号数': int(原始.sum()), '二十交易日去重后信号数': int(保留.sum()),
        '逐点重算条件通过': True, '逐笔收益复算数': len(抽查),
        '负动量日变化仍按规则允许的原始信号数': int((原始 & (动量变化 < 0)).sum()),
        '第1.2项在第1.1项后新增淘汰行业日数': int(((涨幅排名 < 20) & np.isfinite(涨幅排名) & ~(涨幅EMA斜率 > 0)).sum()),
        '数据库写入次数': 0, '图形底座接入状态': 'V40界面验收已通过',
    }
    (输出 / 'V11独立复核.json').write_text(json.dumps(复核, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(复核, ensure_ascii=False), flush=True)


def signal_bool_all(series):
    return series.astype(bool).all()


if __name__ == '__main__':
    运行()
