"""V07经济确认不同步：仅增加跨入较强区域后一天的机会。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'资金价格响应探索结果_V11'


def 阶段_运行():
    方法=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_15_V10.py'))
    元,x,选择,准备,标签,旧区间=方法['阶段_载入']()
    with np.load(阶段_目录/'入场验证结果_V07b/入场特征与事件_V07.npz') as f:a={k:f[k] for k in f.files}
    with np.load(阶段_目录/'入场验证结果_V03/入场特征与事件_V03.npz') as f:r=f['既有/官方行业二十日累计涨幅行业排名']
    lag=准备['阶段_滞后'];prev=lag(r);prev2=lag(r,2)
    强=(r>=7)&(r<=15);前强=(prev>=7)&(prev<=15)
    完整=np.isfinite(r).all(axis=0)&np.isfinite(prev).all(axis=0)&np.isfinite(prev2).all(axis=0)
    两日=强&((prev>15)|(前强&(prev2>15)))&完整[None,:]
    其他=(a['行业入场研究排名二十日指数平滑图面方向斜率']>0)&a['行业入场研究二十五日回归动量零至三条件']
    q=a['官方行业二十四交易日风险调整趋势质量分数'];p=a['行业入场研究二十四日质量分历史第九十百分位值']
    其他&=np.isfinite(q)&np.isfinite(p)&(q<=p)&a['行业入场研究最近历史高质量价格正向关系条件']
    其他&=(a['官方行业价格六十日指数移动平均值日变化']>0)&a['行业入场研究连续三日不低于价格六十日指数均线条件']
    np.testing.assert_array_equal(其他&a['行业入场研究二十日累计涨幅排名进入较强区域条件'],x['基线原始'])
    原始=两日&其他;保留=准备['阶段_去重'](原始)
    for i,t in zip(*np.where(原始)):
        assert 7<=r[i,t]<=15 and (r[i,t-1]>15 or (7<=r[i,t-1]<=15 and r[i,t-2]>15))
    np.savez_compressed(阶段_输出/'两日进入窗口特征_V11.npz',行业入场机制较强区域两日进入窗口条件=两日,候选原始=原始,候选保留=保留)
    日期=np.asarray(元['日期']);完整=np.arange(len(日期))+20<len(日期)
    区间={'原主评价2018至2022':(日期>='2018-01-01')&完整,'全部历史2014至2022':完整,**旧区间}
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    评价['阶段_标签'].__globals__['阶段_费用']=[.001,.002];标签=评价['阶段_标签'](x['OHLC'])
    表=[];集合=[]
    for (h,f),l in 标签.items():
        for 区,时间 in 区间.items():
            for 名,信号 in [('冻结V07',x['基线保留']),('两日进入窗口',保留)]:
                表.append({'经济假设':名,'区间':区,'观察期':h,'每边费用':f,
                    **选择['阶段_汇总'](l['行业入场研究观察期扣费收益率'],l['行业入场研究观察期最大不利幅度'],l['行业入场研究观察期最大有利幅度'],信号,时间)})
        if h in [5,10] and f==.001:
            for 名,信号 in [('共同事件',保留&x['基线保留']),('原V07被新去重替代',x['基线保留']&~保留),('候选新增',保留&~x['基线保留'])]:
                集合.append({'类别':名,'观察期':h,**选择['阶段_汇总'](l['行业入场研究观察期扣费收益率'],l['行业入场研究观察期最大不利幅度'],l['行业入场研究观察期最大有利幅度'],信号,区间['原主评价2018至2022'])})
    表=pd.DataFrame(表);表.to_csv(阶段_输出/'两日进入窗口概率比较_V11.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(集合).to_csv(阶段_输出/'两日进入窗口集合解释_V11.csv',index=False,encoding='utf-8-sig')
    主=表[(表['区间']=='原主评价2018至2022')&表['观察期'].isin([5,10])&(表['每边费用']==.001)]
    print(主.to_string(index=False));print(pd.DataFrame(集合).to_string(index=False))


if __name__=='__main__':阶段_运行()
