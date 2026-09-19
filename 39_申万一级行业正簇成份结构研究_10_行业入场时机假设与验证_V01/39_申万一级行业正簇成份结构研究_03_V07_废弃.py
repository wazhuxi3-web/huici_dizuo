"""动量与历史高质量三候选预登记验证；只读既有文件，不连接数据库。"""
from pathlib import Path
import json,runpy,hashlib
import numpy as np
import pandas as pd
阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'入场验证结果_V07'
阶段_前缀='行业入场研究'


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    协议=阶段_目录/'39_申万一级行业正簇成份结构研究_10_公式与验证协议_V07.md'
    准备=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    元=json.loads((阶段_目录/'入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期,行业=元['日期'],元['行业'];代码=[x['行业代码'] for x in 行业]
    assert 日期==sorted(set(日期))
    with np.load(阶段_目录/'入场验证结果_V03/入场特征与事件_V03.npz',allow_pickle=False) as f:输入={k:f[k] for k in f.files}
    决策旧=json.loads((阶段_目录/'入场验证结果_V06/V06选择与验收.json').read_text(encoding='utf-8'))
    with np.load(阶段_目录/'入场验证结果_V06/入场特征与事件_V06.npz',allow_pickle=False) as f:
        基线=f['规格/'+决策旧['规格']+'/原始'].copy();基线保留=f['规格/'+决策旧['规格']+'/保留'].copy()
    数据=准备['阶段_读取']();行情=np.asarray([数据['数据'][c]['OHLC'] for c in 代码],float);价格=行情[:,:,3]
    动量=输入['既有/官方行业二十日对数价格回归动量分数']
    质量=输入['既有/官方行业二十四交易日风险调整趋势质量分数']
    图面变化=100*(动量-准备['阶段_滞后'](动量))
    条件一=图面变化>3;条件一可判=np.isfinite(图面变化)
    条件二=np.zeros_like(基线);条件二可判=np.zeros_like(基线)
    匹配数=np.zeros_like(价格,dtype=int);最近=np.full_like(价格,-1,dtype=int)
    for i in range(len(代码)):
        for t in range(30,len(日期)):
            q=质量[i,t-30:t];c=价格[i,t-30:t]
            条件二可判[i,t]=np.isfinite(q).all() and np.isfinite(c).all() and np.isfinite(质量[i,t]) and np.isfinite(价格[i,t])
            匹配=np.flatnonzero((q>10)&(c<价格[i,t]))
            匹配数[i,t]=len(匹配);条件二[i,t]=len(匹配)>0
            if len(匹配):最近[i,t]=int(t-30+匹配[-1])
    候选={
        '动量过快过滤候选':基线 & 条件一可判 & ~条件一,
        '历史高质量价格过滤候选':基线 & 条件二可判 & ~条件二,
        '动量与历史高质量双过滤候选':基线 & 条件一可判 & ~条件一 & 条件二可判 & ~条件二}
    保留={n:准备['阶段_去重'](v) for n,v in 候选.items()}
    特征={'行业入场研究二十日回归动量图面日变化':图面变化,'行业入场研究动量过快禁止入场条件':条件一,
          '行业入场研究历史高质量低价格禁止入场条件':条件二,'条件一可判定':条件一可判,'条件二可判定':条件二可判,
          '行业入场研究历史高质量低价格匹配天数':匹配数,'最近匹配日期索引':最近,
          '官方行业二十四交易日风险调整趋势质量分数':质量}
    for 名,原始 in 候选.items():
        特征['规格/'+名+'/原始']=原始;特征['规格/'+名+'/保留']=保留[名]
        assert not (原始 & ~基线).any()
        for i in range(len(代码)):assert np.all(np.diff(np.flatnonzero(保留[名][i]))>20)
    条件旧=pd.read_csv(阶段_目录/'入场验证结果_V06/入场信号当时条件_V06.csv').set_index(['行业索引','日期索引'])
    证据=[]
    for i,t in zip(*np.where(基线)):
        单一=bool(np.isfinite(动量[i,t]) and np.isfinite(动量[i,t-1]) and 100*(动量[i,t]-动量[i,t-1])>3)
        单二=any(质量[i,k]>10 and 价格[i,k]<价格[i,t] for k in range(max(0,t-30),t))
        assert 单一==条件一[i,t] and 单二==条件二[i,t]
        k=int(最近[i,t])
        行={**条件旧.loc[i,t].to_dict(),'行业索引':int(i),'日期索引':int(t),
            '行业入场研究二十日回归动量图面日变化':float(图面变化[i,t]),
            '官方行业二十四交易日风险调整趋势质量分数':float(质量[i,t]),
            '信号日收盘价':float(价格[i,t]),'行业入场研究动量过快禁止入场条件':bool(条件一[i,t]),
            '行业入场研究历史高质量低价格禁止入场条件':bool(条件二[i,t]),
            '条件一可判定':bool(条件一可判[i,t]),'条件二可判定':bool(条件二可判[i,t]),
            '行业入场研究历史高质量低价格最近日期':日期[k] if k>=0 else '',
            '行业入场研究历史高质量低价格匹配天数':int(匹配数[i,t]),
            '最近匹配日质量分':float(质量[i,k]) if k>=0 else np.nan,'最近匹配日收盘价':float(价格[i,k]) if k>=0 else np.nan}
        证据.append(行)
    pd.DataFrame(证据).to_csv(阶段_输出/'V06全部信号过滤证据_V07.csv',index=False,encoding='utf-8-sig')
    信号=[]
    for 名 in 候选:
        for 行 in 证据:
            i,t=行['行业索引'],行['日期索引']
            if 候选[名][i,t]:信号.append({**行,'规格':名,'主评价保留':bool(保留[名][i,t])})
    信号表=pd.DataFrame(信号);信号表.to_csv(阶段_输出/'三候选信号条件_V07.csv',index=False,encoding='utf-8-sig')
    np.savez_compressed(阶段_输出/'入场特征与事件_V07.npz',**特征)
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
    表=pd.DataFrame(事件);表.to_csv(阶段_输出/'三候选全部事件评价_V07.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    (阶段_输出/'匹配对照明细_V07.json').write_text(json.dumps(匹配,ensure_ascii=False,indent=2),encoding='utf-8')
    旧=pd.read_csv(阶段_目录/'入场验证结果_V05/全部入场事件与评价_V05.csv.gz')
    第六轮=pd.read_csv(阶段_目录/'入场验证结果_V06/全部入场事件与评价_V06.csv.gz')
    比较=pd.concat([旧.assign(方案='V05'),第六轮.assign(方案='V06'),表.assign(方案=表['规格'])],ignore_index=True)
    汇总=[]
    for (名,h,f),组 in 比较[比较['主评价保留'] & 比较['二十日观察完整']].groupby(['方案','观察期','每边费用']):
        for 时间 in ['2014—2017','2018—2022',*map(str,range(2014,2023))]:
            子=组[(组['信号日期']<'2018-01-01') & (组['评价终点日期']<'2018-01-01')] if 时间=='2014—2017' else (组[组['信号日期']>='2018-01-01'] if 时间=='2018—2022' else 组[组['信号日期'].str.startswith(时间)])
            汇总.append(评价['阶段_汇总'](子,{'方案':名,'观察期':h,'每边费用':f,'时间区间':时间}))
    汇总=pd.DataFrame(汇总);汇总.to_csv(阶段_输出/'三候选与V05比较_V07.csv',index=False,encoding='utf-8-sig')
    主=汇总[(汇总['时间区间']=='2018—2022') & (汇总['观察期']==10) & (汇总['每边费用']==.001)]
    合格=主[(~主['方案'].isin(['V05','V06'])) & (主[阶段_前缀+'有效事件数']>=50) & (主['覆盖行业数']>=15)].copy()
    if 合格.empty:合格=主[~主['方案'].isin(['V05','V06'])].sort_values(阶段_前缀+'有效事件数',ascending=False).head(1)
    合格['条件数量']=np.where(合格['方案'].str.contains('双过滤'),2,1)
    选中=合格.sort_values([阶段_前缀+'平均扣费收益率',阶段_前缀+'扣费收益率中位数',阶段_前缀+'有效事件数','条件数量','方案'],ascending=[False,False,False,True,True]).iloc[0]['方案']
    正式=表[表['规格']==选中];正式.to_csv(阶段_输出/'全部入场事件与评价_V07.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    信号表[信号表['规格']==选中].to_csv(阶段_输出/'入场信号当时条件_V07.csv',index=False,encoding='utf-8-sig')
    旧比较=pd.read_csv(阶段_目录/'入场验证结果_V06/V03至V06同口径比较_V06.csv')
    pd.concat([旧比较,汇总[汇总['方案']==选中].drop(columns='方案').assign(版本='V07')],ignore_index=True).to_csv(阶段_输出/'V03至V07同口径比较_V07.csv',index=False,encoding='utf-8-sig')
    评价['阶段_区块'].__globals__['阶段_候选']=[旧['规格'].iloc[0],第六轮['规格'].iloc[0],*候选]
    评价['阶段_区块'](比较,日期).to_csv(阶段_输出/'日期区块统计区间_V07.csv',index=False,encoding='utf-8-sig')
    主表=比较[比较['主评价保留'] & 比较['二十日观察完整'] & 比较['观察期'].eq(10) & 比较['每边费用'].eq(.001) & 比较['信号日期'].ge('2018-01-01')]
    行业汇总=[评价['阶段_汇总'](子,{'方案':名,'行业代码':c}) for (名,c),子 in 主表.groupby(['方案','行业代码'])]
    pd.DataFrame(行业汇总).to_csv(阶段_输出/'逐行业比较_V07.csv',index=False,encoding='utf-8-sig')
    诊断=[]
    for 名 in 候选:
        子=主表[主表['方案']=='V06'].copy();通过=[bool(候选[名][int(x['行业索引']),int(x['日期索引'])]) for x in 子.to_dict('records')]
        子['通过过滤']=通过
        for 通过,组 in 子.groupby('通过过滤'):诊断.append(评价['阶段_汇总'](组,{'方案':名,'V06固定事件通过过滤':bool(通过)}))
    pd.DataFrame(诊断).to_csv(阶段_输出/'V06固定入场过滤诊断_V07.csv',index=False,encoding='utf-8-sig')
    决策={'版本':'V07','规格':选中,'事件数':int(保留[选中].sum()),'主评价事件数':int(主[主['方案']==选中][阶段_前缀+'有效事件数'].iloc[0]),'规则':'V06原始条件＋'+选中.replace('候选','')+'；信号次日开盘入场','协议SHA256':hashlib.sha256(协议.read_bytes()).hexdigest(),'三候选逐日标量核对':True,'图面动量倍率及历史窗口核对':True,'价格标签核对':True,'数据库连接次数':0}
    (阶段_输出/'V07选择与验收.json').write_text(json.dumps(决策,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(决策,ensure_ascii=False),flush=True)
    print(主[['方案',阶段_前缀+'有效事件数',阶段_前缀+'平均扣费收益率',阶段_前缀+'正收益事件比例',阶段_前缀+'扣费收益率中位数']].to_string(index=False),flush=True)

if __name__=='__main__':阶段_运行()
