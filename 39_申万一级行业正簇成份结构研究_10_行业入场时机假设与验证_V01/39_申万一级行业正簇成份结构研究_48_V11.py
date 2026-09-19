"""策略V11三日高速持续改善独立复核。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / '入场验证结果_策略V11三日高速持续改善'


def 运行():
    元 = json.loads((目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    with np.load(目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        V09原始 = f['规格/六十日排名与六十日质量V09入场规则/原始'].astype(bool)
        V09保留 = f['规格/六十日排名与六十日质量V09入场规则/保留'].astype(bool)
    with np.load(目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        排名, OHLC = f['排名'], f['OHLC']
    with np.load(输出 / '策略V11原始与去重_V11.npz') as f:
        已存 = {k: f[k] for k in f.files}
    去重 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))['阶段_去重']
    评价 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))

    delta = np.full_like(排名, np.nan, dtype=float)
    delta[:, 1:] = 排名[:, :-1] - 排名[:, 1:]
    D = np.full_like(排名, np.nan, dtype=float)
    A = np.full_like(排名, np.nan, dtype=float)
    Q = np.full_like(排名, np.nan, dtype=float)
    for t in range(3, 排名.shape[1]):
        z = delta[:, t-2:t+1]
        ok = np.isfinite(z).all(axis=1)
        D[ok, t] = z[ok].sum(axis=1)
        A[ok, t] = abs(z[ok]).sum(axis=1)
        Q[ok, t] = (z[ok] ** 2).sum(axis=1)
    V = D / 3
    with np.errstate(divide='ignore', invalid='ignore'):
        P = np.where(Q > 0, 100 * D * A / (3 * Q), 0.)
    P[~np.isfinite(D)] = np.nan
    H = np.full_like(V, np.nan)
    for i in range(V.shape[0]):
        for t in range(V.shape[1]):
            hist = abs(V[i, max(0, t-252):t])
            hist = hist[np.isfinite(hist)]
            if len(hist) >= 200:
                H[i, t] = np.quantile(hist, .9)
    条件 = np.isfinite(H) & (V > 0) & (P >= 50) & (V > H)
    原始 = V09原始 & 条件
    保留 = 去重(原始)
    np.testing.assert_array_equal(条件, 已存['三日高速持续改善条件'])
    np.testing.assert_array_equal(原始, 已存['V11原始'])
    np.testing.assert_array_equal(保留, 已存['V11保留'])
    np.testing.assert_allclose(V, 已存['三日日均改善速度V'], equal_nan=True)
    np.testing.assert_allclose(P, 已存['三日持续性分数P'], equal_nan=True)
    np.testing.assert_allclose(H, 已存['历史速度H90'], equal_nan=True)

    # 独立核对T+1开盘至T+h收盘收益，与结果表全期数据一致。
    完整20 = np.arange(len(日期)) + 20 < len(日期)
    全期 = (日期 >= '2014-01-01') & (日期 < '2023-01-01') & 完整20
    表 = pd.read_csv(输出 / '同口径收益比较_V11.csv')
    核对 = []
    for h in [5, 10, 20]:
        收益 = np.full_like(排名, np.nan, dtype=float)
        收益[:, :-h] = OHLC[:, h:, 3] * .999 / (OHLC[:, 1:, 0][:, :OHLC.shape[1]-h] * 1.001) - 1
        valid = 保留 & 全期[None, :] & np.isfinite(收益)
        z = 收益[valid]
        r = 表[(表['策略'] == '策略V11重新去重') & (表['区间'] == '全期2014—2022') & (表['观察期'] == h)].iloc[0]
        assert len(z) == int(r['事件数'])
        np.testing.assert_allclose(z.mean(), r['平均扣费收益率'], atol=1e-12)
        np.testing.assert_allclose((z > 0).mean(), r['正收益比例'], atol=1e-12)
        核对.append({'观察期': h, '事件数': len(z), '胜率': float((z > 0).mean()), '平均扣费收益率': float(z.mean())})
    冻结 = runpy.run_path(str(目录 / '39_申万一级行业正簇成份结构研究_40_V17.py'))['阶段_核验']()
    assert 冻结['冻结总指纹SHA256'] == '4d3588ab460fadc6c8e48f25ef6aaa874b9cd873657485e353f890baf7eff89d'
    结果 = {'通过': True, '独立逐日重算V_P_H90': True, '独立重算原始及去重信号': True,
            '独立OHLC收益核对': 核对, 'V09原始信号数': int(V09原始.sum()), 'V09去重信号数': int(V09保留.sum()),
            'V11原始信号数': int(原始.sum()), 'V11去重信号数': int(保留.sum()),
            'V16V17冻结总指纹': 冻结['冻结总指纹SHA256'], '数据库连接次数': 0}
    (输出 / '独立复核_V11.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False))


if __name__ == '__main__':
    运行()
