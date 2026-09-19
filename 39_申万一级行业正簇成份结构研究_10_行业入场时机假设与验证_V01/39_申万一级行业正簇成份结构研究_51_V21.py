"""独立复核V21：标量重建窗口规则，直接复算收益与统计，冻结资产核对。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / 'V09排名门槛合理性研究_V21'


def 阶段_运行():
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = np.asarray(元['日期'])
    with np.load(阶段_目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as f:
        x = {k: f[k] for k in f.files}
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz') as f:
        排名 = f['既有/官方行业六十日累计涨幅行业排名']
        动量 = f['既有/官方行业二十五日对数价格回归动量分数']
    with np.load(阶段_目录 / '排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        行情 = f['OHLC']
    with np.load(阶段_输出 / '排名门槛信号与诊断_V21.npz') as f:
        存 = {k: f[k] for k in f.files}
    收盘 = 行情[:, :, 3]
    平滑排名 = pd.DataFrame(排名.T).ewm(span=60, adjust=False).mean().to_numpy().T
    质量 = x['官方行业六十交易日风险调整趋势质量分数']
    历史分位 = pd.DataFrame(质量.T).shift(1).rolling(252, min_periods=200).quantile(.9).to_numpy().T
    np.testing.assert_allclose(历史分位, x['行业入场研究六十日质量分历史第九十百分位值'], equal_nan=True)
    平滑价格 = np.full_like(收盘, np.nan)
    成熟 = np.zeros_like(收盘, dtype=bool)
    for i in range(len(排名)):
        值, 连续 = np.nan, 0
        for t, c in enumerate(收盘[i]):
            if np.isfinite(c) and c > 0:
                值 = c if not np.isfinite(值) else c * (2/61) + 值 * (59/61)
                连续 += 1
                平滑价格[i, t], 成熟[i, t] = 值, 连续 >= 60
            else:
                值, 连续 = np.nan, 0
    np.testing.assert_allclose(平滑价格, x['官方行业价格六十日指数移动平均值'], equal_nan=True, rtol=1e-12)
    有效日 = np.isfinite(排名).all(axis=0)
    其他 = np.zeros_like(排名, dtype=bool)
    名称 = [k[3:] for k in 存 if k.startswith('原始/')]
    原始 = {k: np.zeros_like(其他) for k in 名称}
    等待 = np.full(排名.shape, -1, dtype=int)
    for i in range(len(排名)):
        for t in range(1, len(日期)):
            r, pr = 排名[i, t], 排名[i, t-1]
            # 从T向过去扫描，独立于主程序的顺序状态机，扫描绝不越过T。
            if 7 <= r <= 15 and 有效日[t] and 有效日[t-1]:
                s = t
                while s >= 1 and 7 <= 排名[i, s] <= 15 and 有效日[s] and 有效日[s-1]:
                    if 排名[i, s-1] > 15:
                        等待[i, t] = t-s
                        break
                    s -= 1
            if t < 30 or not (有效日[t] and 有效日[t-1]):
                continue
            if not (平滑排名[i, t] < 平滑排名[i, t-1] and 0 <= 动量[i, t]-动量[i, t-1] <= 3
                    and np.isfinite(质量[i, t]) and 质量[i, t] <= 历史分位[i, t]
                    and 平滑价格[i, t] > 平滑价格[i, t-1]
                    and 成熟[i, t-2:t+1].all() and (收盘[i, t-2:t+1] >= 平滑价格[i, t-2:t+1]).all()):
                continue
            if not (np.isfinite(质量[i, t-30:t+1]).all() and np.isfinite(收盘[i, t-30:t+1]).all()):
                continue
            参照 = next((k for k in range(t-1, t-31, -1) if 质量[i, k] > 10), None)
            if 参照 is not None and (质量[i, t]-质量[i, 参照])*(收盘[i, t]-收盘[i, 参照]) <= 0:
                continue
            其他[i, t] = True
            判 = [pr > 15 and 7 <= r <= 15, 0 <= 等待[i, t] <= 2, 0 <= 等待[i, t] <= 4,
                  7 <= r <= 15, pr > 15 and 1 <= r <= 15, 1 <= r <= 15, True,
                  pr > 15 and 5 <= r <= 15, pr > 15 and 9 <= r <= 15,
                  pr > 12 and 7 <= r <= 12, pr > 18 and 7 <= r <= 18, 16 <= r <= 31]
            for 名, 真 in zip(名称, 判):
                原始[名][i, t] = 真
    np.testing.assert_array_equal(其他, 存['其他V09条件合格'])
    np.testing.assert_array_equal(等待, 存['距最近连续入区日数'])
    for 名 in 名称:
        np.testing.assert_array_equal(原始[名], 存['原始/' + 名])
        保留 = np.zeros_like(其他)
        for i in range(len(排名)):
            t = 0
            while t < len(日期):
                if 原始[名][i, t]:
                    保留[i, t] = True
                    t += 21
                else:
                    t += 1
        np.testing.assert_array_equal(保留, 存['保留/' + 名])
    总 = pd.read_csv(阶段_输出 / '同口径收益比较_V21.csv')
    核验行数 = 0
    for h in [5, 10, 20]:
        收益 = np.full_like(排名, np.nan)
        for t in range(len(日期)-h):
            收益[:, t] = (行情[:, t+h, 3]*.999)/(行情[:, t+1, 0]*1.001)-1
        for 记录 in 总[总['观察期'] == h].to_dict('records'):
            段 = 记录['区间']
            起, 终 = {'全期2014—2022': ('2014', '2023'), '历史主评价2018—2022': ('2018', '2023'),
                     '早期2014—2017': ('2014', '2018'), '中期2018—2020': ('2018', '2021'), '近期2021—2022': ('2021', '2023')}[段]
            日 = np.array([t+20 < len(日期) and 日期[t] >= 起 and 日期[t] < 终
                           and (段 in ['全期2014—2022', '历史主评价2018—2022'] or 日期[t+20] < 终)
                           for t in range(len(日期))])
            值 = 收益[存['保留/' + 记录['策略']] & 日 & np.isfinite(收益)]
            assert len(值) == 记录['事件数']
            for 名, 数 in [('正收益比例', (值 > 0).mean()), ('平均扣费收益率', 值.mean()), ('扣费收益率中位数', np.median(值))]:
                assert np.isclose(数, 记录[名], atol=1e-12)
            核验行数 += 1
    基线 = 存['保留/冻结V09']
    for i, t in zip(*np.where(存['远离原买点遗漏诊断'])):
        assert 其他[i, t] and not 基线[i, max(0, t-20):t+21].any()
    记录 = json.loads((阶段_输出 / '研究验收_V21.json').read_text(encoding='utf-8'))
    for 文件, 指纹 in 记录['V09冻结资产指纹'].items():
        assert hashlib.sha256((阶段_目录 / 文件).read_bytes()).hexdigest() == 指纹
    冻结 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_40_V17.py'))['阶段_核验']()
    assert 冻结 == 记录['V16V17冻结核验']
    结果 = {'通过': True, '标量重建其他V09条件': True, '全部12门槛逐点一致': True,
            '独立向后扫描确认时限一致': True, '独立去重一致': True, '收益统计复算行数': 核验行数,
            '冻结资产一致': True, '数据库连接次数': 0}
    (阶段_输出 / '独立复核_V21.json').write_text(json.dumps(结果, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(结果, ensure_ascii=False))


if __name__ == '__main__':
    阶段_运行()
