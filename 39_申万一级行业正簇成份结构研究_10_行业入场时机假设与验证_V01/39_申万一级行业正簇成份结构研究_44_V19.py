"""V19独立复核：独立去重并用OHLC逐笔重算收益。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / 'V09删除连续三日站线对照_V19'


def 运行():
    工具 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_43_V19.py'))
    冻结前 = 工具['阶段_V09指纹']()
    with np.load(目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        x = {k: f[k] for k in f.files}
    with np.load(目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        ohlc = f['OHLC']
    cand = (
        x['行业入场研究六十日累计涨幅排名进入较强区域条件'].astype(bool)
        & (x['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0)
        & (x['行业入场研究二十五日回归动量原始日变化'] >= 0)
        & (x['行业入场研究二十五日回归动量原始日变化'] <= 3)
        & (x['官方行业六十交易日风险调整趋势质量分数'] <= x['行业入场研究六十日质量分历史第九十百分位值'])
        & x['行业入场研究六十日质量最近历史高质量价格正向关系条件'].astype(bool)
        & (x['官方行业价格六十日指数移动平均值日变化'] > 0)
    )
    base_raw = x['规格/六十日排名与六十日质量V09入场规则/原始'].astype(bool)
    stand = x['行业入场研究连续三日不低于价格六十日指数均线条件'].astype(bool)
    np.testing.assert_array_equal(base_raw, cand & stand)
    keep = np.zeros_like(cand)
    for i in range(cand.shape[0]):
        last = -21
        for t in np.flatnonzero(cand[i]):
            if t - last > 20:
                keep[i, t] = True
                last = t
    assert int(cand.sum()) == 371 and int(keep.sum()) == 263
    明细 = pd.read_csv(输出 / '入场清单与集合身份_V19.csv')
    文件候选 = np.zeros_like(keep)
    for r in 明细[明细['策略'] == '删除连续三日站线'].itertuples(index=False):
        文件候选[int(r.行业索引), int(r.日期索引)] = True
    np.testing.assert_array_equal(keep, 文件候选)

    元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    表 = pd.read_csv(输出 / '同口径收益比较_V19.csv')
    核对 = 0
    for r in 表.itertuples(index=False):
        信号 = x['规格/六十日排名与六十日质量V09入场规则/保留'].astype(bool) if r.策略 == '冻结V09' else keep
        if r.区间 == '全期2014—2022':
            日期掩码 = 日期 >= '2014-01-01'
        elif r.区间 == '主评价2018—2022':
            日期掩码 = 日期 >= '2018-01-01'
        else:
            日期掩码 = 日期 >= '2021-01-01'
        日期掩码 &= np.arange(len(日期)) + 20 < len(日期)
        ii, tt = np.where(信号 & 日期掩码[None, :])
        h = int(r.观察期)
        值 = ohlc[ii, tt + h, 3] * .999 / (ohlc[ii, tt + 1, 0] * 1.001) - 1
        assert len(值) == int(r.事件数)
        np.testing.assert_allclose(值.mean(), r.平均扣费收益率, atol=1e-14)
        np.testing.assert_allclose((值 > 0).mean(), r.正收益比例, atol=1e-14)
        核对 += len(值)
    assert 冻结前 == 工具['阶段_V09指纹']()
    结果 = {
        '通过': True,
        '独立重算候选原始信号': int(cand.sum()),
        '独立重算候选去重信号': int(keep.sum()),
        '逐项OHLC收益核对数': 核对,
        '全部汇总胜率与均值一致': True,
        'V09冻结资产未变': True,
        '数据库连接次数': 0,
        '收益比较SHA256': hashlib.sha256((输出 / '同口径收益比较_V19.csv').read_bytes()).hexdigest(),
    }
    (输出 / '独立复核_V19.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False))


if __name__ == '__main__':
    运行()
