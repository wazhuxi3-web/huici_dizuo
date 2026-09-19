"""价格EMA四候选预登记验证；只读既有文件，不连接数据库。"""
from pathlib import Path
import json,runpy,hashlib
import numpy as np
import pandas as pd
阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'入场验证结果_V06'
阶段_前缀='行业入场研究'


def 阶段_价格EMA(价格,周期):
    结果=np.full_like(价格,np.nan);成熟=np.zeros_like(价格,dtype=bool)
    for i in range(len(价格)):
        前值=np.nan;计数=0
        for t,值 in enumerate(价格[i]):
            if np.isfinite(值) and 值>0:
                前值=值 if not np.isfinite(前值) else 2/(周期+1)*值+(1-2/(周期+1))*前值
                计数+=1;结果[i,t]=前值;成熟[i,t]=计数>=周期
            else:前值=np.nan;计数=0
    return 结果,成熟


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    协议=阶段_目录/'39_申万一级行业正簇成份结构研究_10_公式与验证协议_V06.md'
    准备=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    元=json.loads((阶段_目录/'入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期,行业=元['日期'],元['行业'];代码=[x['行业代码'] for x in 行业]
    assert 日期==sorted(set(日期))
    with np.load(阶段_目录/'入场验证结果_V03/入场特征与事件_V03.npz',allow_pickle=False) as f:输入={k:f[k] for k in f.files}
    with np.load(阶段_目录/'入场验证结果_V05/入场特征与事件_V05.npz',allow_pickle=False) as f:基线=f['行业入场研究排名转强与指数平滑方向确认候选事件'].copy();基线保留=f['主评价保留'].copy()
    数据=准备['阶段_读取']();行情=np.asarray([数据['数据'][c]['OHLC'] for c in 代码],float);价格=行情[:,:,3]
    for i,c in enumerate(代码):
        原图=json.loads((阶段_目录.parent/'39_申万一级行业正簇成份结构研究_06_全成分大小权重分组与正簇位置研究_V01/图表数据_V07/data'/(c+'.json')).read_text(encoding='utf-8'))
        assert 原图['日期']==日期
        np.testing.assert_allclose(价格[i],np.asarray(原图['序列']['官方行业']['全成分研究当前价格'],float),equal_nan=True)
    平滑={};成熟={};变化={};站上={};候选={};保留={};特征={}
    for 周期,中文 in [(20,'二十'),(60,'六十')]:
        平滑[周期],成熟[周期]=阶段_价格EMA(价格,周期)
        # 无缺口区间由另一实现验证；真实数据若有缺口，分别验证各有限连续段。
        for i in range(len(代码)):
            有效=np.isfinite(价格[i]) & (价格[i]>0)
            for 段 in np.split(np.flatnonzero(有效),np.flatnonzero(np.diff(np.flatnonzero(有效))>1)+1):
                if len(段):np.testing.assert_allclose(平滑[周期][i,段],pd.Series(价格[i,段]).ewm(span=周期,adjust=False).mean(),rtol=1e-12)
        变化[周期]=平滑[周期]-准备['阶段_滞后'](平滑[周期])
        当日站上=(价格>平滑[周期]) & 成熟[周期]
        站上[周期]=当日站上 & np.roll(当日站上,1,axis=1) & np.roll(当日站上,2,axis=1);站上[周期][:,:2]=False
        方向=成熟[周期] & np.isfinite(变化[周期]) & (变化[周期]>=0)
        for 三日 in [False,True]:
            名='价格EMA'+str(周期)+('三日站上候选' if 三日 else '方向候选')
            原始=基线 & 方向 & (站上[周期] if 三日 else True)
            独立=np.zeros_like(原始)
            for i,t in zip(*np.where(基线)):
                独立[i,t]=bool(t>=2 and 成熟[周期][i,t] and np.isfinite(变化[周期][i,t]) and 变化[周期][i,t]>=0 and (not 三日 or all(成熟[周期][i,k] and 价格[i,k]>平滑[周期][i,k] for k in [t-2,t-1,t])))
            assert np.array_equal(独立,原始)
            候选[名]=原始;保留[名]=准备['阶段_去重'](原始)
            特征['规格/'+名+'/原始']=原始;特征['规格/'+名+'/保留']=保留[名]
            for i in range(len(代码)):assert np.all(np.diff(np.flatnonzero(保留[名][i]))>20)
        特征['官方行业价格'+中文+'日指数移动平均值']=平滑[周期]
        特征['官方行业价格'+中文+'日指数移动平均值日变化']=变化[周期]
        特征['行业入场研究连续三日站上价格'+中文+'日指数均线条件']=站上[周期]
    条件旧=pd.read_csv(阶段_目录/'入场验证结果_V05/入场信号当时条件_V05.csv').set_index(['行业索引','日期索引'])
    信号=[]
    for 名,原始 in 候选.items():
        for i,t in zip(*np.where(原始)):
            行={**条件旧.loc[i,t].to_dict(),'规格':名,'行业索引':int(i),'日期索引':int(t),'主评价保留':bool(保留[名][i,t])}
            for 周期,中文 in [(20,'二十'),(60,'六十')]:
                字段='官方行业价格'+中文+'日指数移动平均值'
                行[字段]=平滑[周期][i,t];行[字段+'日变化']=变化[周期][i,t]
                行['行业入场研究连续三日站上价格'+中文+'日指数均线条件']=bool(站上[周期][i,t])
                for 滞后 in [0,1,2]:行[f'前{滞后}日收盘价']=价格[i,t-滞后];行[f'前{滞后}日价格EMA{周期}']=平滑[周期][i,t-滞后]
            信号.append(行)
    信号表=pd.DataFrame(信号);信号表.to_csv(阶段_输出/'四候选信号条件_V06.csv',index=False,encoding='utf-8-sig')
    np.savez_compressed(阶段_输出/'入场特征与事件_V06.npz',**特征)
    print('信号已锁定：'+str({n:(int(x.sum()),int(保留[n].sum())) for n,x in 候选.items()}),flush=True)
    标签=评价['阶段_标签'](行情);评价['阶段_匹配'].__globals__['阶段_代码']=代码
    事件=[];匹配=[]
    for 项 in 信号:
        i,t,名=项['行业索引'],项['日期索引'],项['规格']
        对照,距离,_=评价['阶段_匹配'](输入,25,'官方行业二十日累计涨幅行业排名',候选[名],i,t)
        匹配.append({'规格':名,'行业代码':代码[i],'信号日期':日期[t],'对照行业代码':[代码[j] for j in 对照],'行业入场研究匹配距离':距离})
        for h in [1,3,5,10,20]:
            for f in [0.,.001]:
                行={**项,'观察期':h,'每边费用':f,'模拟入场日期':日期[t+1] if t+1<len(日期) else '', '评价终点日期':日期[t+h] if t+h<len(日期) else '', '对照个数':len(对照)}
                行.update({n:float(v[i,t]) for n,v in 标签[h,f].items()})
                对照值=标签[h,f]['行业入场研究观察期扣费收益率'][对照,t]
                均值=float(np.mean(对照值)) if len(对照)>=3 and np.isfinite(对照值).all() else np.nan
                收益=行['行业入场研究观察期扣费收益率'];行['行业入场研究匹配对照平均收益率']=均值
                行['行业入场研究相对匹配对照收益差']=收益-均值;行['行业入场研究观察期正收益标记']=float(收益>0) if np.isfinite(收益) else np.nan
                if t+h<len(日期):assert np.isclose(收益,行情[i,t+h,3]*(1-f)/(行情[i,t+1,0]*(1+f))-1)
                事件.append(行)
    表=pd.DataFrame(事件);表.to_csv(阶段_输出/'四候选全部事件评价_V06.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    (阶段_输出/'匹配对照明细_V06.json').write_text(json.dumps(匹配,ensure_ascii=False,indent=2),encoding='utf-8')
    旧=pd.read_csv(阶段_目录/'入场验证结果_V05/全部入场事件与评价_V05.csv.gz')
    比较=pd.concat([旧.assign(方案='V05'),表.assign(方案=表['规格'])],ignore_index=True)
    汇总=[]
    for (名,h,f),组 in 比较[比较['主评价保留'] & 比较['二十日观察完整']].groupby(['方案','观察期','每边费用']):
        for 时间 in ['2014—2017','2018—2022',*map(str,range(2014,2023))]:
            子=组[(组['信号日期']<'2018-01-01') & (组['评价终点日期']<'2018-01-01')] if 时间=='2014—2017' else (组[组['信号日期']>='2018-01-01'] if 时间=='2018—2022' else 组[组['信号日期'].str.startswith(时间)])
            汇总.append(评价['阶段_汇总'](子,{'方案':名,'观察期':h,'每边费用':f,'时间区间':时间}))
    汇总=pd.DataFrame(汇总);汇总.to_csv(阶段_输出/'四候选与V05比较_V06.csv',index=False,encoding='utf-8-sig')
    主=汇总[(汇总['时间区间']=='2018—2022') & (汇总['观察期']==10) & (汇总['每边费用']==.001)]
    合格=主[(主['方案']!='V05') & (主[阶段_前缀+'有效事件数']>=50) & (主['覆盖行业数']>=15)].copy()
    if 合格.empty:合格=主[主['方案']!='V05'].sort_values(阶段_前缀+'有效事件数',ascending=False).head(1)
    合格['周期']=合格['方案'].str.extract('(20|60)').astype(int);合格['三日']=合格['方案'].str.contains('三日')
    选中=合格.sort_values([阶段_前缀+'平均扣费收益率',阶段_前缀+'扣费收益率中位数',阶段_前缀+'有效事件数','周期','三日'],ascending=[False,False,False,True,True]).iloc[0]['方案']
    正式=表[表['规格']==选中];正式.to_csv(阶段_输出/'全部入场事件与评价_V06.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    信号表[信号表['规格']==选中].to_csv(阶段_输出/'入场信号当时条件_V06.csv',index=False,encoding='utf-8-sig')
    旧比较=pd.read_csv(阶段_目录/'入场验证结果_V05/V03至V05同口径比较_V05.csv')
    pd.concat([旧比较,汇总[汇总['方案']==选中].drop(columns='方案').assign(版本='V06')],ignore_index=True).to_csv(阶段_输出/'V03至V06同口径比较_V06.csv',index=False,encoding='utf-8-sig')
    评价['阶段_区块'].__globals__['阶段_候选']=[旧['规格'].iloc[0],*候选]
    评价['阶段_区块'](比较,日期).to_csv(阶段_输出/'日期区块统计区间_V06.csv',index=False,encoding='utf-8-sig')
    主表=比较[比较['主评价保留'] & 比较['二十日观察完整'] & 比较['观察期'].eq(10) & 比较['每边费用'].eq(.001) & 比较['信号日期'].ge('2018-01-01')]
    行业汇总=[评价['阶段_汇总'](子,{'方案':名,'行业代码':c}) for (名,c),子 in 主表.groupby(['方案','行业代码'])]
    pd.DataFrame(行业汇总).to_csv(阶段_输出/'逐行业比较_V06.csv',index=False,encoding='utf-8-sig')
    诊断=[]
    for 名 in 候选:
        子=主表[主表['方案']=='V05'].copy();通过=[bool(候选[名][int(x['行业索引']),int(x['日期索引'])]) for x in 子.to_dict('records')]
        子['通过过滤']=通过
        for 通过,组 in 子.groupby('通过过滤'):诊断.append(评价['阶段_汇总'](组,{'方案':名,'V05固定事件通过过滤':bool(通过)}))
    pd.DataFrame(诊断).to_csv(阶段_输出/'V05固定入场过滤诊断_V06.csv',index=False,encoding='utf-8-sig')
    决策={'版本':'V06','规格':选中,'事件数':int(保留[选中].sum()),'主评价事件数':int(主[主['方案']==选中][阶段_前缀+'有效事件数'].iloc[0]),'规则':'V05原始条件＋'+选中.replace('候选','')+'；信号次日开盘入场','协议SHA256':hashlib.sha256(协议.read_bytes()).hexdigest(),'四候选逐日标量核对':True,'EMA独立复核':True,'价格标签核对':True,'数据库连接次数':0}
    (阶段_输出/'V06选择与验收.json').write_text(json.dumps(决策,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(决策,ensure_ascii=False),flush=True)
    print(主[['方案',阶段_前缀+'有效事件数',阶段_前缀+'平均扣费收益率',阶段_前缀+'正收益事件比例',阶段_前缀+'扣费收益率中位数']].to_string(index=False),flush=True)

if __name__=='__main__':阶段_运行()
