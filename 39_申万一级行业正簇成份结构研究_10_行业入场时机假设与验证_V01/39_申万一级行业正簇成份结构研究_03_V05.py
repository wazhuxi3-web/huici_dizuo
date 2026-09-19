"""V05已授权排名EMA20入场检验；复用V03数据和固定窗口评价，不访问数据库。"""
from pathlib import Path
import json
import hashlib
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V05'
阶段_规格 = '排名转强与指数平滑方向确认候选'
阶段_排名名 = '官方行业二十日累计涨幅行业排名'
阶段_平滑名 = 阶段_排名名 + '二十日指数平滑趋势值'


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_公式与验证协议_V05.md'
    assert 协议.exists()
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V03.py'))
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz', allow_pickle=False) as 文件:
        输入 = {名: 文件[名] for 名 in 文件.files}
    日期, 行业 = 元['日期'], 元['行业']
    代码 = [项['行业代码'] for 项 in 行业]
    平滑 = 输入['既有/' + 阶段_平滑名]
    昨平滑 = 准备['阶段_滞后'](平滑)
    排名 = 输入['既有/' + 阶段_排名名]
    完整 = np.isfinite(平滑).all(axis=0) & np.isfinite(昨平滑).all(axis=0) & np.isfinite(排名).all(axis=0) & np.isfinite(准备['阶段_滞后'](排名)).all(axis=0)
    原始 = 输入['规格/排名转强候选/原始'] & (平滑 < 昨平滑) & 完整
    for 名 in ['行业入场研究自身正向趋势条件', '行业入场研究质量分正向改善条件', '行业入场研究质量分尚未极高条件']:
        原始 &= 输入['25/' + 名]
    保留 = 准备['阶段_去重'](原始)
    # 先保存信号及当时条件，再读取OHLC计算未来评价。
    信号 = []
    for i, t in zip(*np.where(原始)):
        信号.append({'规格': 阶段_规格, '行业代码': 代码[i], '行业名称': 行业[i]['行业名称'], '行业索引': int(i), '日期索引': int(t), '信号日期': 日期[t], '主评价保留': bool(保留[i,t]), '二十日观察完整': bool(t+20<len(日期)),
                     阶段_平滑名: float(平滑[i,t]), '前一交易日'+阶段_平滑名: float(昨平滑[i,t]),
                     阶段_排名名: float(排名[i,t]), '前一交易日'+阶段_排名名: float(排名[i,t-1]),
                     '官方行业二十五日对数价格回归斜率': float(输入['既有/官方行业二十五日对数价格回归斜率'][i,t]),
                     **{名: float(输入['25/'+名][i,t]) for 名 in ['官方行业二十五交易日风险调整趋势质量分数','官方行业二十五交易日风险调整趋势质量分数日变化','行业入场研究质量分历史第九十百分位值','行业入场研究质量分历史百分位位置']}})
    pd.DataFrame(信号).to_csv(阶段_输出/'入场信号当时条件_V05.csv',index=False,encoding='utf-8-sig')
    np.savez_compressed(阶段_输出/'入场特征与事件_V05.npz', **{'行业入场研究排名转强与指数平滑方向确认候选事件':原始,'主评价保留':保留})
    print(f'V05信号已锁定：原始{原始.sum()}，去重{保留.sum()}',flush=True)
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][c]['OHLC'] for c in 代码],float)
    标签 = 评价['阶段_标签'](行情)
    评价['阶段_匹配'].__globals__['阶段_代码'] = 代码
    事件, 匹配 = [], []
    for 项 in 信号:
        i,t = 项['行业索引'],项['日期索引']
        对照, 距离, _ = 评价['阶段_匹配'](输入,25,阶段_排名名,原始,i,t)
        匹配.append({'行业代码':代码[i],'信号日期':日期[t],'对照行业代码':[代码[j] for j in 对照],'行业入场研究匹配距离':距离})
        for h in [1,3,5,10,20]:
            for f in [0.,.001]:
                行 = {**项,'观察期':h,'每边费用':f,'模拟入场日期':日期[t+1] if t+1<len(日期) else '', '评价终点日期':日期[t+h] if t+h<len(日期) else '', '对照个数':len(对照)}
                行.update({名:float(值[i,t]) for 名,值 in 标签[h,f].items()})
                对照值 = 标签[h,f]['行业入场研究观察期扣费收益率'][对照,t]
                均值 = float(np.mean(对照值)) if len(对照)>=3 and np.isfinite(对照值).all() else np.nan
                收益 = 行['行业入场研究观察期扣费收益率']
                行['行业入场研究匹配对照平均收益率'] = 均值
                行['行业入场研究相对匹配对照收益差'] = 收益 - 均值
                行['行业入场研究观察期正收益标记'] = float(收益>0) if np.isfinite(收益) else np.nan
                事件.append(行)
    表 = pd.DataFrame(事件)
    表.to_csv(阶段_输出/'全部入场事件与评价_V05.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    (阶段_输出/'匹配对照明细_V05.json').write_text(json.dumps(匹配,ensure_ascii=False,indent=2),encoding='utf-8')
    旧 = pd.read_csv(阶段_目录/'入场验证结果_V03/全部入场事件与评价_V03.csv.gz')
    旧 = 旧[旧['规格'].eq('排名转强候选')]
    第四轮 = pd.read_csv(阶段_目录/'入场验证结果_V04/全部入场事件与评价_V04.csv.gz')
    比较 = pd.concat([旧.assign(版本='V03'),第四轮.assign(版本='V04'),表.assign(版本='V05')],ignore_index=True)
    汇总 = []
    for (版本,h,f),组 in 比较[比较['主评价保留'] & 比较['二十日观察完整']].groupby(['版本','观察期','每边费用']):
        for 时间 in ['2014—2017','2018—2022',*map(str,range(2014,2023))]:
            子 = 组[(组['信号日期']<'2018-01-01') & (组['评价终点日期']<'2018-01-01')] if 时间=='2014—2017' else (组[组['信号日期']>='2018-01-01'] if 时间=='2018—2022' else 组[组['信号日期'].str.startswith(时间)])
            汇总.append(评价['阶段_汇总'](子,{'版本':版本,'观察期':h,'每边费用':f,'时间区间':时间}))
    汇总 = pd.DataFrame(汇总)
    汇总.to_csv(阶段_输出/'V03至V05同口径比较_V05.csv',index=False,encoding='utf-8-sig')
    评价['阶段_区块'].__globals__['阶段_候选'] = ['排名转强候选','排名指数平滑转强候选',阶段_规格]
    评价['阶段_区块'](比较,日期).to_csv(阶段_输出/'日期区块统计区间_V05.csv',index=False,encoding='utf-8-sig')
    行业汇总 = []
    主 = 比较[比较['主评价保留'] & 比较['二十日观察完整'] & 比较['观察期'].eq(10) & 比较['每边费用'].eq(.001) & 比较['信号日期'].ge('2018-01-01')]
    for (版本,c),子 in 主.groupby(['版本','行业代码']):
        行业汇总.append(评价['阶段_汇总'](子,{'版本':版本,'行业代码':c,'行业名称':子['行业名称'].iloc[0]}))
    pd.DataFrame(行业汇总).to_csv(阶段_输出/'逐行业比较_V05.csv',index=False,encoding='utf-8-sig')
    # 独立按标量逐日复核所有触发，另核对20日去重与未来价格公式。
    独立 = np.zeros_like(原始)
    for i in range(len(代码)):
        for t in range(1,len(日期)):
            独立[i,t] = bool(完整[t] and 16<=排名[i,t-1]<=31 and 7<=排名[i,t]<=15 and 平滑[i,t]<平滑[i,t-1] and 输入['既有/官方行业二十五日对数价格回归斜率'][i,t]>0 and 输入['25/官方行业二十五交易日风险调整趋势质量分数'][i,t]>0 and 输入['25/官方行业二十五交易日风险调整趋势质量分数日变化'][i,t]>0 and 输入['25/官方行业二十五交易日风险调整趋势质量分数'][i,t]<=输入['25/行业入场研究质量分历史第九十百分位值'][i,t])
    assert np.array_equal(独立,原始)
    assert not (原始 & ~输入['规格/排名转强候选/原始']).any()
    np.testing.assert_allclose(平滑, pd.DataFrame(排名.T).ewm(span=20,adjust=False).mean().to_numpy().T,equal_nan=True)
    for i in range(len(代码)):
        assert np.all(np.diff(np.flatnonzero(保留[i]))>20)
    for 行 in 表.to_dict('records'):
        i,t,h,f = 行['行业索引'],行['日期索引'],行['观察期'],行['每边费用']
        if t+h<len(日期):
            assert np.isclose(行['行业入场研究观察期扣费收益率'],行情[i,t+h,3]*(1-f)/(行情[i,t+1,0]*(1+f))-1)
    校验 = {'通过':True,'原始事件数':int(原始.sum()),'显示事件数':int(保留.sum()),'主评价事件数':int(len(主[主['版本'].eq('V05')])),'覆盖行业数':int(pd.DataFrame(信号).loc[lambda x:x['主评价保留'],'行业代码'].nunique()),'全行业逐日标量核对':True,'逐事件未来价格核对':True,'去重核对':True,'数据库连接次数':0,'协议SHA256':hashlib.sha256(协议.read_bytes()).hexdigest()}
    (阶段_输出/'入场验证验收_V05.json').write_text(json.dumps(校验,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(校验,ensure_ascii=False),flush=True)
    print(汇总[(汇总['时间区间']=='2018—2022') & (汇总['每边费用']==.001)].to_string(index=False),flush=True)


if __name__=='__main__':
    阶段_运行()
