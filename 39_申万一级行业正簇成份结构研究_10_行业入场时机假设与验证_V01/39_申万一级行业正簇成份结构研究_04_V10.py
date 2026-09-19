"""独立复核V10逐笔条件、去重、评价样本和V09比较结果。"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V10'
阶段_前缀 = '行业入场研究'


def 阶段_运行():
    信号 = pd.read_csv(阶段_输出 / '入场信号当时条件_V10.csv')
    清单 = pd.read_csv(阶段_输出 / '入场清单_V10.csv')
    事件 = pd.read_csv(阶段_输出 / '全部入场事件与评价_V10.csv.gz')
    比较 = pd.read_csv(阶段_输出 / 'V09与V10同口径比较_V10.csv')

    排名 = '官方行业六十日对数价格回归动量行业排名'
    排名斜率 = '行业入场研究六十日回归动量排名六十日指数平滑图面方向斜率'
    动量变化 = '行业入场研究二十五日回归动量原始日变化'
    质量 = '官方行业二十四交易日风险调整趋势质量分数'
    质量P90 = '行业入场研究二十四日质量分历史第九十百分位值'
    参照存在 = '行业入场研究二十四日质量最近历史高质量参照存在条件'
    关系乘积 = '行业入场研究二十四日质量价格关系乘积'
    关系合格 = '行业入场研究二十四日质量最近历史高质量价格正向关系条件'

    结果登记 = json.loads((阶段_输出 / 'V10回测结果.json').read_text(encoding='utf-8'))
    assert 结果登记['状态'] == '用户已确认冻结' and 结果登记['冻结日期'] == '2026-09-17'
    assert len(信号) == 结果登记['原始信号数']
    assert len(清单) == 结果登记['事件数']
    assert 清单[['行业代码', '信号日期']].duplicated().sum() == 0
    冻结清单 = pd.read_csv(阶段_输出 / '冻结入场清单_V10.csv', dtype=str)
    pd.testing.assert_frame_equal(冻结清单, pd.read_csv(阶段_输出 / '入场清单_V10.csv', dtype=str))
    规范文本 = ''.join(f'{行.行业代码},{行.信号日期},{行.模拟入场日期}\n' for 行 in 冻结清单.itertuples(index=False)).encode('utf-8')
    assert hashlib.sha256(规范文本).hexdigest() == 结果登记['冻结入场清单SHA256'] == 结果登记['入场清单SHA256']
    assert ((信号[排名] >= 7) & (信号[排名] <= 15)).all()
    assert (信号['前一交易日' + 排名] > 15).all()
    assert (信号[排名斜率] > 0).all()
    assert ((信号[动量变化] >= 0) & (信号[动量变化] <= 3)).all()
    assert (信号[质量] <= 信号[质量P90]).all()
    assert 信号[关系合格].astype(bool).all()
    有参照 = 信号[参照存在].astype(bool)
    assert (信号.loc[有参照, 关系乘积] > 0).all()
    assert 信号.loc[~有参照, 关系乘积].isna().all()
    assert (信号['官方行业价格六十日指数移动平均值日变化'] > 0).all()
    assert 信号['行业入场研究连续三日不低于价格六十日指数均线条件'].astype(bool).all()
    for 滞后 in [0, 1, 2]:
        assert (信号[f'前{滞后}日收盘价'] >= 信号[f'前{滞后}日价格EMA60']).all()

    保留 = 信号.loc[信号['主评价保留'].astype(bool), ['行业代码', '信号日期']]
    assert set(map(tuple, 保留.to_numpy())) == set(map(tuple, 清单[['行业代码', '信号日期']].to_numpy()))
    for _, 分组 in 清单.sort_values(['行业代码', '日期索引']).groupby('行业代码'):
        if len(分组) > 1:
            assert (np.diff(分组['日期索引'].to_numpy()) > 20).all()

    主评价事件 = 事件[
        事件['主评价保留'].astype(bool)
        & (事件['信号日期'].str[:4].astype(int).between(2018, 2022))
        & (事件['二十日观察完整'].astype(bool))
        & np.isclose(事件['每边费用'], .001)
    ]
    主评价数 = None
    for 期限 in [1, 3, 5, 10, 20]:
        当前数 = len(主评价事件[主评价事件['观察期'] == 期限])
        主评价数 = 当前数 if 主评价数 is None else 主评价数
        assert 当前数 == 主评价数

    主比较 = 比较[
        (比较['时间区间'] == '2018—2022')
        & np.isclose(比较['每边费用'], .001)
        & 比较['观察期'].isin([5, 10])
    ].copy()
    assert len(主比较) == 4
    透视 = 主比较.pivot(index='观察期', columns='版本', values=阶段_前缀 + '正收益事件比例')
    assert np.isclose(透视.loc[5, 'V09'], 0.4782608695652174)
    assert np.isclose(透视.loc[5, 'V10'], 结果登记['主评价5日正收益比例'])
    assert np.isclose(透视.loc[10, 'V09'], 0.5478260869565217)
    assert np.isclose(透视.loc[10, 'V10'], 结果登记['主评价10日正收益比例'])

    结果 = {
        '通过': True,
        '原始信号数': len(信号),
        '二十交易日去重后信号数': len(清单),
        '无高质量参照日而按规则放行数': int((~有参照).sum()),
        '存在参照日且正向关系通过数': int(有参照.sum()),
        '主评价有效事件数': 主评价数,
        'V10五日正收益比例': float(透视.loc[5, 'V10']),
        'V10十日正收益比例': float(透视.loc[10, 'V10']),
        '冻结状态': '用户已确认冻结',
        '冻结入场清单SHA256': 结果登记['冻结入场清单SHA256'],
        '结论': '冻结V10逐笔条件、去重、评价样本、冻结清单和V09比较结果复核通过',
    }
    (阶段_输出 / 'V10独立复核.json').write_text(
        json.dumps(结果, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
