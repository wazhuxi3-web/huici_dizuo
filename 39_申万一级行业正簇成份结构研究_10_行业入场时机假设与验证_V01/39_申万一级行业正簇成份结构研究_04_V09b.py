"""V09逐笔规则、既有公式复用、评价结果和冻结V07不变验收。"""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


目录 = Path(__file__).resolve().parent
结果 = 目录 / '入场验证结果_V09b'

with np.load(目录 / '入场验证结果_V03/入场特征与事件_V03.npz', allow_pickle=False) as 文件:
    输入 = {名: 文件[名] for 名 in 文件.files}
with np.load(结果 / '入场特征与事件_V09.npz', allow_pickle=False) as 文件:
    特征 = {名: 文件[名] for 名 in 文件.files}

np.testing.assert_allclose(
    特征['官方行业六十日累计涨幅行业排名六十日指数平滑趋势值'],
    输入['既有/官方行业六十日累计涨幅行业排名六十日指数平滑趋势值'],
    rtol=0, atol=1e-12, equal_nan=True,
)
np.testing.assert_allclose(
    特征['行业入场研究六十日质量分历史第九十百分位值'],
    输入['60/行业入场研究质量分历史第九十百分位值'],
    rtol=0, atol=1e-12, equal_nan=True,
)

信号 = pd.read_csv(结果 / '入场信号当时条件_V09.csv')
assert len(信号) == 275
assert 信号['官方行业六十日累计涨幅行业排名'].between(7, 15).all()
assert (信号['前一交易日官方行业六十日累计涨幅行业排名'] > 15).all()
assert (信号['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0).all()
assert 信号['行业入场研究二十五日回归动量原始日变化'].between(0, 3).all()
assert (信号['官方行业六十交易日风险调整趋势质量分数'] <= 信号['行业入场研究六十日质量分历史第九十百分位值']).all()
assert信号关系 = 信号['行业入场研究六十日质量最近历史高质量价格正向关系条件'].astype(bool)
assert assert信号关系.all()
assert (信号['官方行业价格六十日指数移动平均值日变化'] > 0).all()
for 滞后 in [0, 1, 2]:
    assert (信号[f'前{滞后}日收盘价'] >= 信号[f'前{滞后}日价格EMA60']).all()

比较 = pd.read_csv(结果 / 'V07与V09同口径比较_V09.csv')
主 = 比较[(比较['时间区间'] == '2018—2022') & np.isclose(比较['每边费用'], .001)]
assert set(主['版本']) == {'V07', 'V09'} and set(主['观察期']) == {1, 3, 5, 10, 20}
决策 = json.loads((结果 / 'V09选择与验收.json').read_text(encoding='utf-8'))
assert 决策['主评价5日有效事件数'] == 115 and 决策['主评价10日有效事件数'] == 115
assert 决策['状态'] == '用户已确认冻结' and 决策['冻结日期'] == '2026-09-15'
V09冻结表 = pd.read_csv(结果 / '冻结入场清单_V09.csv', dtype=str)
V09规范文本 = ''.join(f'{行.行业代码},{行.信号日期},{行.模拟入场日期}\n' for 行 in V09冻结表.itertuples(index=False)).encode('utf-8')
V09冻结核对 = json.loads((结果 / '冻结入场清单核对_V09.json').read_text(encoding='utf-8'))
assert len(V09冻结表) == 202
assert hashlib.sha256(V09规范文本).hexdigest() == V09冻结核对['规范文本SHA256'] == 决策['冻结入场清单SHA256']

冻结表 = pd.read_csv(目录 / '入场验证结果_V07b/冻结入场清单_V07.csv', dtype=str)
规范文本 = ''.join(f'{行.行业代码},{行.信号日期},{行.模拟入场日期}\n' for 行 in 冻结表.itertuples(index=False)).encode('utf-8')
冻结核对 = json.loads((目录 / '入场验证结果_V07b/冻结入场清单核对_V07.json').read_text(encoding='utf-8'))
assert hashlib.sha256(规范文本).hexdigest() == 冻结核对['规范文本SHA256']

验收 = {
    '通过': True, 'V09原始信号数': len(信号), 'V09去重入场数': 决策['事件数'],
    '主评价事件数': 115, '60日排名EMA与既有图层一致': True,
    '60日质量历史P90与既有公式一致': True, '逐笔六组条件成立': True,
    '收益评价沿用V07': True, '冻结V09清单与哈希': True,
    '冻结V07清单未变': True, '数据库连接次数': 0,
}
(结果 / 'V09逐笔验收.json').write_text(json.dumps(验收, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(验收, ensure_ascii=False))
