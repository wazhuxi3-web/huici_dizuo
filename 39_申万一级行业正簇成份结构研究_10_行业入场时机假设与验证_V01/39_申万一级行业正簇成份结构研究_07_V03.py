"""整理已登记评价的证据附件与事后解释图；不新增交易筛选。"""
from __future__ import annotations
import gzip
import json
from pathlib import Path
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录/'入场验证结果_V03'
阶段_前缀='行业入场研究'


def 阶段_主程序():
    表=pd.read_csv(阶段_输出/'全部入场事件与评价_V03.csv.gz')
    元=json.loads((阶段_输出/'事件准备记录_V03.json').read_text(encoding='utf-8'))
    with np.load(阶段_输出/'入场特征与事件_V03.npz',allow_pickle=False) as 档:
        输入={名:档[名] for 名 in 档.files}
    筛=(表['观察期']==10)&(表['每边费用']==.001)&表['主评价保留']&表['二十日观察完整']&(表['信号日期']>='2018-01-01')
    主表=表[筛&表['规格'].isin(['质量启动候选','排名转强候选'])]
    主表.to_csv(阶段_输出/'两候选主期限逐事件审阅_V03.csv',index=False,encoding='utf-8-sig')
    图例=[]
    for 案 in 元['遮蔽图例清单']:
        行=表[(表['规格']=='质量启动候选')&(表['行业代码']==案['行业代码'])&(表['信号日期']==案['信号日期'])&(表['每边费用']==.001)]
        图例.extend([{**案,'观察期':int(r['观察期']), **{名:float(r[名]) for 名 in [阶段_前缀+'观察期扣费收益率',阶段_前缀+'观察期最大不利幅度',阶段_前缀+'观察期最大有利幅度',阶段_前缀+'相对匹配对照收益差']}} for _,r in 行.iterrows()])
    pd.DataFrame(图例).to_csv(阶段_输出/'遮蔽案例揭示评价_V03.csv',index=False,encoding='utf-8-sig')
    候选=主表[主表['规格']=='质量启动候选'].sort_values([阶段_前缀+'观察期扣费收益率','信号日期','行业代码'])
    事后=[]
    for 名,子 in [('失败',候选.head(3)),('中间',候选.iloc[len(候选)//2-1:len(候选)//2+2]),('最好',候选.tail(3))]:
        for _,行 in 子.iterrows():
            事后.append({'行业名称':行['行业名称'],'行业代码':行['行业代码'],'信号日期':行['信号日期'],'行业索引':int(行['行业索引']),'日期索引':int(行['日期索引']),'选图身份':'按后续10日收益选取的'+名+'例；不作预测证据','10日扣费收益率':float(行[阶段_前缀+'观察期扣费收益率'])})
    (阶段_输出/'事后图例清单_V03.json').write_text(json.dumps(事后,ensure_ascii=False,indent=2),encoding='utf-8')
    绘图=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_05_V03.py'))
    绘图['阶段_绘制'](True,事后)
    # 报告匹配复用和特征平衡。对照在T选定；此处只读取既有配对。
    代码=[x['行业代码'] for x in 元['行业']]
    诊断={}
    for 名,组 in 主表.groupby('规格'):
        有配=组[组['对照个数']>=3]
        配对=[]; 特征核对=[]
        特征名=['25/官方行业二十五交易日区间年化收益率','25/官方行业二十五交易日日收益率年化波动率','既有/官方行业二十日累计涨幅行业排名']
        for _,r in 有配.iterrows():
            i,t=int(r['行业索引']),int(r['日期索引'])
            控制=[代码.index(c) for c in r['对照行业代码'].split('|')]
            配对.extend((r['信号日期'],代码[j]) for j in 控制)
            for k in 特征名:
                当日=输入[k][:,t]
                尺度=np.quantile(当日,.75)-np.quantile(当日,.25)
                池=(输入['既有/官方行业二十五日对数价格回归斜率'][:,t]>0)&~输入[f'规格/{名}/原始'][:,t]
                池[i]=False
                特征核对.append({'规格':名,'行业代码':r['行业代码'],'信号日期':r['信号日期'],'既有特征名称':k.split('/',1)[1],'事件值':float(当日[i]),'匹配行业平均值':float(np.mean(当日[控制])),'未作距离限制的对照池平均值':float(np.mean(当日[池])),'同日四分位距':float(尺度)})
        pd.DataFrame(特征核对).to_csv(阶段_输出/(名+'匹配特征核对_V03.csv'),index=False,encoding='utf-8-sig')
        复用=pd.Series(配对).value_counts()
        行业=组.groupby('行业名称')[阶段_前缀+'相对匹配对照收益差'].agg(['count','mean'])
        诊断[名]={'事件数':len(组),'覆盖行业数':int(组['行业代码'].nunique()),'不同日期数':int(组['信号日期'].nunique()),'有效匹配数':int(组[阶段_前缀+'相对匹配对照收益差'].notna().sum()),'匹配收益差为正行业数':int((行业['mean']>0).sum()),'各行业事件数最少':int(组.groupby('行业名称').size().min()),'各行业事件数最多':int(组.groupby('行业名称').size().max()),'对照使用总次数':len(配对),'不同对照行业日数':len(复用),'单一对照行业日最多被复用次数':int(复用.max()),'样本不足三对照事件数':int((组['对照个数']<3).sum())}
    (阶段_输出/'匹配覆盖与复用核对_V03.json').write_text(json.dumps(诊断,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'覆盖核对':诊断,'遮蔽图例十日揭示':[x for x in 图例 if x['观察期']==10],'事后图例':事后},ensure_ascii=False),flush=True)


if __name__=='__main__':
    阶段_主程序()
