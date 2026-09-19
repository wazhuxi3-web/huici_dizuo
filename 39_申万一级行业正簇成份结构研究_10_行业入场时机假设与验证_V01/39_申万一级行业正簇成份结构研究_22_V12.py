"""V09排名路径研究：先构建当时可用的特征和候选，不读取收益标签。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '排名路径研究结果_V12'
阶段_协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_排名路径假设与验证协议_V12.md'
阶段_候选名称 = ['原入区避开集中跳升', '原入区多日稳步改善', '五日入区稳步确认']
阶段_组名 = ['两日集中跳升', '多日稳步改善', '其他正向改善', '反复或净转弱', '路径缺失']


def 阶段_哈希(路径):
    return hashlib.sha256(路径.read_bytes()).hexdigest()


def 阶段_指纹():
    路径集 = [阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V09b.py',
          阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V09买入规则公式与验证协议.md']
    for 版本 in ['V07b', 'V09b']:
        路径集 += sorted((阶段_目录 / ('入场验证结果_' + 版本)).glob('*'))
    return {str(p.relative_to(阶段_目录)): 阶段_哈希(p) for p in 路径集 if p.is_file()}


def 阶段_滞后(数组, 天数=1):
    结果 = np.full_like(数组, np.nan, dtype=float)
    if 天数 < 数组.shape[1]:
        结果[:, 天数:] = 数组[:, :-天数]
    return 结果


def 阶段_路径(排名):
    日改善 = 阶段_滞后(排名) - 排名
    # 最后一维按从旧到新排列，含十个交易日的变化。
    变化 = np.stack([阶段_滞后(日改善, k) if k else 日改善 for k in range(9, -1, -1)], axis=-1)
    完整 = np.isfinite(变化).all(axis=-1)
    正 = np.maximum(变化, 0)
    正合 = 正.sum(axis=-1)
    总路程 = np.abs(变化).sum(axis=-1)
    净 = 阶段_滞后(排名, 10) - 排名
    升 = (变化 > 0).sum(axis=-1).astype(float)
    降 = (变化 < 0).sum(axis=-1).astype(float)
    with np.errstate(divide='ignore', invalid='ignore'):
        集中 = (正[..., :-1] + 正[..., 1:]).max(axis=-1) / 正合
        效率 = 净 / 总路程
    跨度 = np.full_like(排名, np.nan)
    for i, t in zip(*np.where(完整 & (正合 > 0))):
        累计 = np.cumsum(正[i, t])
        跨度[i, t] = np.searchsorted(累计, 正合[i, t] * .9) - np.searchsorted(累计, 正合[i, t] * .1)
    for 数组 in [净, 升, 降, 正合, 集中, 效率]:
        数组[~完整] = np.nan
    稳步 = 完整 & (净 > 0) & (升 >= 3) & (升 > 降) & (集中 <= .5)
    入区 = (阶段_滞后(排名) > 15) & (排名 >= 7) & (排名 <= 15)
    索引 = np.full(排名.shape, -1, dtype=int)
    确认 = np.zeros(排名.shape, dtype=bool)
    for i in range(len(排名)):
        最近, 连续在区 = -1, False
        for t in range(排名.shape[1]):
            if 入区[i, t]:
                最近, 连续在区 = t, True
            if not (7 <= 排名[i, t] <= 15):
                连续在区 = False
            索引[i, t] = 最近
            确认[i, t] = 最近 >= 0 and t - 最近 <= 4 and 连续在区 and 稳步[i, t]
    分组 = np.full(排名.shape, '路径缺失', dtype='<U16')
    分组[完整] = '其他正向改善'
    分组[完整 & (净 <= 0)] = '反复或净转弱'
    分组[完整 & (净 > 0) & (集中 > .5)] = '两日集中跳升'
    分组[稳步] = '多日稳步改善'
    return {
        '行业排名路径单日改善名次': 日改善,
        '行业排名路径十日净改善名次': 净,
        '行业排名路径十日改善日数': 升,
        '行业排名路径十日退步日数': 降,
        '行业排名路径十日正向改善合计': 正合,
        '行业排名路径十日最大两日改善占比': 集中,
        '行业排名路径十日改善效率': 效率,
        '行业排名路径十日主要改善跨度': 跨度,
        '行业排名路径稳步改善条件': 稳步,
        '行业排名路径最近入区日期索引': 索引,
        '行业排名路径五日入区确认条件': 确认,
        '路径分组': 分组,
    }


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz') as 文件:
        排名 = 文件['既有/官方行业六十日累计涨幅行业排名']
    with np.load(阶段_目录 / '入场验证结果_V09b/入场特征与事件_V09.npz') as 文件:
        固定 = {k: 文件[k] for k in 文件.files}
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期, 行业 = 元['日期'], 元['行业']
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][项['行业代码']]['OHLC'] for 项 in 行业], float)
    收盘 = 行情[..., 3]
    特征 = 阶段_路径(排名)
    with np.errstate(invalid='ignore', divide='ignore'):
        特征['行业排名路径当日价格贡献'] = np.log(收盘 / 阶段_滞后(收盘))
        特征['行业排名路径基期滚出贡献'] = -np.log(阶段_滞后(收盘, 60) / 阶段_滞后(收盘, 61))
    其他 = (
        (固定['行业入场研究六十日累计涨幅排名六十日指数平滑图面方向斜率'] > 0)
        & 固定['行业入场研究二十五日回归动量零至三条件']
        & (固定['官方行业六十交易日风险调整趋势质量分数'] <= 固定['行业入场研究六十日质量分历史第九十百分位值'])
        & 固定['行业入场研究六十日质量最近历史高质量价格正向关系条件']
        & (固定['官方行业价格六十日指数移动平均值日变化'] > 0)
        & 固定['行业入场研究连续三日不低于价格六十日指数均线条件']
    )
    原始 = 固定['规格/六十日排名与六十日质量V09入场规则/原始']
    np.testing.assert_equal(原始, 其他 & 固定['行业入场研究六十日累计涨幅排名进入较强区域条件'])
    候选 = {'冻结V09': 原始,
          阶段_候选名称[0]: 原始 & (特征['行业排名路径十日最大两日改善占比'] <= .5),
          阶段_候选名称[1]: 原始 & 特征['行业排名路径稳步改善条件'],
          阶段_候选名称[2]: 其他 & 特征['行业排名路径五日入区确认条件']}
    特征.update({'排名': 排名, 'OHLC': 行情, 'V09其他条件': 其他})
    for 名, 掩码 in 候选.items():
        特征['原始/' + 名] = 掩码
        特征['保留/' + 名] = 准备['阶段_去重'](掩码)
        assert np.all(~掩码 | 其他)
    np.testing.assert_equal(特征['保留/冻结V09'], 固定['规格/六十日排名与六十日质量V09入场规则/保留'])
    # 前缀重算验证：任意未来排名不能改变已形成的路径。
    for 截止 in [300, 1000, len(日期)-30]:
        截断 = 阶段_路径(排名[:, :截止])
        for 名, 值 in 截断.items():
            np.testing.assert_equal(值, 特征[名][:, :截止])
    np.savez_compressed(阶段_输出 / '排名路径特征与事件_V12.npz', **特征)
    记录 = {'日期': 日期, '行业': 行业, '协议SHA256': 阶段_哈希(阶段_协议),
          '冻结文件指纹': 阶段_指纹(), '候选': list(候选), '无未来数据核对': True,
          '候选数': {名: {'原始': int(掩码.sum()), '去重': int(特征['保留/' + 名].sum())} for 名, 掩码 in 候选.items()}}
    (阶段_输出 / '研究启动记录_V12.json').write_text(json.dumps(记录, ensure_ascii=False, indent=2), encoding='utf-8')
    行, 日 = np.where(特征['保留/冻结V09'])
    表 = pd.DataFrame({'行业代码': [行业[i]['行业代码'] for i in 行], '信号日期': [日期[t] for t in 日]})
    for 名, 值 in 特征.items():
        if 名.startswith('行业排名路径') or 名 == '路径分组':
            表[名] = 值[行, 日]
    表.to_csv(阶段_输出 / '冻结V09信号排名路径_V12.csv', index=False, encoding='utf-8-sig')
    print(json.dumps(记录['候选数'], ensure_ascii=False))
    print(表['路径分组'].value_counts().to_string())


if __name__ == '__main__':
    阶段_运行()
