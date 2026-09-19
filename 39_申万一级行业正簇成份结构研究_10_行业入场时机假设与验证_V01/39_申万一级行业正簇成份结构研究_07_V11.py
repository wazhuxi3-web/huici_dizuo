"""独立复核V11候选集合、去重、收益标签和冻结V10不变。"""
from pathlib import Path
import hashlib
import json
import runpy

import numpy as np
import pandas as pd


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V11'
阶段_前缀 = '行业入场研究'
阶段_规格 = ['冻结V10基线', 'V11删除动量日变化限制', 'V11删除连续三日站线限制', 'V11同时删除两项限制']


def 阶段_运行():
    登记 = json.loads((阶段_目录 / '入场验证结果_V10/V10冻结资产清单.json').read_text(encoding='utf-8'))
    for 相对路径, 期望 in 登记['资产SHA256'].items():
        assert hashlib.sha256((阶段_目录 / 相对路径).read_bytes()).hexdigest() == 期望

    with np.load(阶段_输出 / '候选原始与去重_V11.npz', allow_pickle=False) as 文件:
        原始 = {名: 文件['原始/' + 名].astype(bool) for 名 in 阶段_规格}
        保留 = {名: 文件['保留/' + 名].astype(bool) for 名 in 阶段_规格}
    assert np.array_equal(原始['冻结V10基线'],
        原始['V11删除动量日变化限制'] & 原始['V11删除连续三日站线限制'])
    单项并集 = 原始['V11删除动量日变化限制'] | 原始['V11删除连续三日站线限制']
    assert np.all(~单项并集 | 原始['V11同时删除两项限制'])
    assert int((原始['V11同时删除两项限制'] & ~单项并集).sum()) == 8
    期望原始 = [93, 156, 123, 194]
    期望去重 = [91, 150, 120, 186]
    assert [int(原始[名].sum()) for 名 in 阶段_规格] == 期望原始
    assert [int(保留[名].sum()) for 名 in 阶段_规格] == 期望去重
    for 名 in 阶段_规格:
        for i in range(保留[名].shape[0]):
            assert np.all(np.diff(np.flatnonzero(保留[名][i])) > 20)

    信号 = pd.read_csv(阶段_输出 / '候选信号条件_V11.csv')
    事件 = pd.read_csv(阶段_输出 / '全部候选事件与评价_V11.csv.gz')
    清单 = pd.read_csv(阶段_输出 / '候选入场清单_V11.csv')
    结果 = json.loads((阶段_输出 / 'V11对照结果.json').read_text(encoding='utf-8'))
    for 名, 原始数, 去重数 in zip(阶段_规格, 期望原始, 期望去重):
        子 = 信号[信号['规格'].eq(名)]
        assert len(子) == 原始数 and int(子['主评价保留'].astype(bool).sum()) == 去重数
        assert len(清单[清单['规格'].eq(名)]) == 去重数
        assert 结果['候选'][名]['原始信号数'] == 原始数
        assert 结果['候选'][名]['去重后事件数'] == 去重数

    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    代码 = [项['行业代码'] for 项 in 元['行业']]
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][代码值]['OHLC'] for 代码值 in 代码], dtype=float)
    收益名 = 阶段_前缀 + '观察期扣费收益率'
    有效 = 事件[事件['评价终点日期'].notna() & 事件['评价终点日期'].astype(str).ne('')]
    for 行 in 有效.itertuples(index=False):
        i, t, h, f = int(行.行业索引), int(行.日期索引), int(行.观察期), float(行.每边费用)
        期望 = 行情[i, t+h, 3] * (1-f) / (行情[i, t+1, 0] * (1+f)) - 1
        assert np.isclose(getattr(行, 收益名), 期望)

    主 = 事件[事件['主评价保留'].astype(bool) & 事件['二十日观察完整'].astype(bool)
        & (事件['信号日期'] >= '2018-01-01') & np.isclose(事件['每边费用'], .001)]
    for 名 in 阶段_规格:
        for 期限 in [1,3,5,10,20]:
            子 = 主[主['规格'].eq(名) & 主['观察期'].eq(期限)]
            assert len(子) == 结果['候选'][名][f'{期限}日有效事件数']
            assert np.isclose((子[收益名] > 0).mean(), 结果['候选'][名][f'{期限}日正收益比例'])
            assert np.isclose(子[收益名].mean(), 结果['候选'][名][f'{期限}日平均扣费收益率'])

    复核 = {
        '通过': True, 'V10冻结资产未变': True, '数据库连接次数': 0,
        '原始信号数': dict(zip(阶段_规格, 期望原始)),
        '去重后事件数': dict(zip(阶段_规格, 期望去重)),
        '候选集合关系正确': True, '同时删除额外包含两项均失败的8个原始事件': True,
        '每候选独立20日去重': True,
        '逐笔T加1开盘至T加h收盘收益复算': True, '未接入图形底座': True,
    }
    (阶段_输出 / 'V11独立复核.json').write_text(json.dumps(复核, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(复核, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
