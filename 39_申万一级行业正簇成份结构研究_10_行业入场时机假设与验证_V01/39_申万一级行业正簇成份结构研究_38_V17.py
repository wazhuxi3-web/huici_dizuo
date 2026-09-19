"""窗口与速度交互补充：冻结事件的同日联合重抽与组成核查。"""
from pathlib import Path
import json,runpy,hashlib
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'窗口与速度交互补充研究_V17'
阶段_输出.mkdir(exist_ok=True)
阶段_工具=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_35_V16.py'))
阶段_范围=阶段_工具['阶段_范围'];阶段_统计=阶段_工具['阶段_统计']
阶段_前缀='行业排名路径窗口'
阶段_源=阶段_目录/'排名路径联合区域研究_V16/全部买点联合区域明细_V16.csv.gz'
阶段_表=pd.read_csv(阶段_源)
阶段_表['事件']=阶段_表['行业代码']+'|'+阶段_表['信号日期']
阶段_元=json.loads((阶段_目录/'排名路径研究结果_V12/研究启动记录_V12.json').read_text(encoding='utf-8'))
阶段_指纹=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_22_V12.py'))['阶段_指纹']
assert 阶段_指纹()==阶段_元['冻结文件指纹']
阶段_层=['全部正改善','P25—50','P50—75','P≥50']
阶段_缓存={}

def 阶段_秩相关(a,b):
    z=pd.concat([a,b],axis=1).dropna()
    return z.iloc[:,0].rank().corr(z.iloc[:,1].rank())

def 阶段_筛选(z,层,速度):
    p=z[阶段_前缀+'持续性分数'];v=z[阶段_前缀+'日均改善速度']
    m=(v>0)&z.H90.notna()
    if 层=='P25—50':m&=(p>=25)&(p<50)
    elif 层=='P50—75':m&=(p>=50)&(p<75)
    elif 层=='P≥50':m&=p>=50
    if 速度=='中段':m&=(v>z.H50)&(v<=z.H90)
    elif 速度=='高速':m&=v>z.H90
    elif 速度=='非常高速':m&=v>z.H95
    return m.to_numpy()

def 阶段_共同(z):
    ok=z.groupby('事件').H90.apply(lambda s:len(s)==4 and s.notna().all())
    return z[z['事件'].isin(ok.index[ok])].copy()

def 阶段_权重(z,段,长):
    if (段,长) in 阶段_缓存:return 阶段_缓存[(段,长)]
    lo,hi=阶段_工具['阶段_区间'][段]
    dates=np.asarray(阶段_元['日期']);dates=dates[(dates>=lo)&(dates<hi)]
    rng=np.random.default_rng(39);years=np.asarray([d[:4] for d in dates]);parts=[]
    for y in np.unique(years):
        ix=np.flatnonzero(years==y);block=min(长,len(ix))
        start=rng.integers(0,len(ix)-block+1,size=(2000,int(np.ceil(len(ix)/block))))
        parts.append(ix[(start[...,None]+np.arange(block)).reshape(2000,-1)[:,:len(ix)]])
    draws=np.concatenate(parts,axis=1)
    weights=np.zeros((2000,len(dates)),dtype=np.int16)
    np.add.at(weights,(np.arange(2000)[:,None],draws),1)
    阶段_缓存[(段,长)]=weights[:,pd.Index(dates).get_indexer(z['信号日期'])]
    return 阶段_缓存[(段,长)]

def 阶段_区间记录(差,点,信息):
    a=差[np.isfinite(差)];qs=np.quantile(a,[.025,.975]) if len(a) else [np.nan,np.nan]
    return {**信息,'点估计差':点,'下界95%':qs[0],'上界95%':qs[1],'重抽为负比例':np.mean(a<0) if len(a) else np.nan,'有效次数':len(a)}

统计=[];分布=[];相关=[];迁移=[];区间=[];交互=[];分段差=[];稳定=[];年等权=[]
for 段 in 阶段_工具['阶段_区间']:
    原=阶段_范围(阶段_表,段);共同=阶段_共同(原)
    for 口径,z in [('各窗有效',原),('四窗共同',共同)]:
        for n,子 in z.groupby('窗口'):
            p=子[阶段_前缀+'持续性分数'];v=子[阶段_前缀+'日均改善速度']
            分布.append({'区间':段,'口径':口径,'窗口':n,'总笔数':len(子),'H缺失':子.H90.isna().sum(),'P中位':p.median(),'V中位':v.median(),'H90中位':子.H90.median(),'P≥50':(p>=50).sum(),'V大于H90':((v>0)&(v>子.H90)).sum(),'P与V相关':阶段_秩相关(p,v),'P与H90相关':阶段_秩相关(p,子.H90)})
            for 层 in 阶段_层:
                for 速度 in ['中段','高速','非常高速']:
                    组=子[阶段_筛选(子,层,速度)]
                    统计.append({'区间':段,'口径':口径,'窗口':n,'P分层':层,'速度':速度,**阶段_统计(组)})
    z3=共同[共同['窗口']==3].sort_values('事件').reset_index(drop=True)
    for n in [4,5,6]:
        zn=共同[共同['窗口']==n].sort_values('事件').reset_index(drop=True);assert z3['事件'].equals(zn['事件'])
        for col in [阶段_前缀+'持续性分数',阶段_前缀+'日均改善速度','H90']:
            相关.append({'区间':段,'窗口':n,'变量':col,'相对3日秩相关':阶段_秩相关(z3[col],zn[col]),'上升比例':(zn[col]>z3[col]).mean(),'下降比例':(zn[col]<z3[col]).mean()})
        for i,r in z3.iterrows():
            rr=zn.iloc[i]
            迁移.append({'区间':段,'事件':r['事件'],'行业名称':r['行业名称'],'窗口':n,'三日P':r[阶段_前缀+'持续性分数'],'长窗P':rr[阶段_前缀+'持续性分数'],'三日V':r[阶段_前缀+'日均改善速度'],'长窗V':rr[阶段_前缀+'日均改善速度'],'三日H90':r.H90,'长窗H90':rr.H90,'三日组':str(r['持续性区间'])+'/'+str(r['历史速度区间']),'长窗组':str(rr['持续性区间'])+'/'+str(rr['历史速度区间']),'三日路径':r['排名路径'],'长窗路径':rr['排名路径'],'收益10':r['收益10'],'收益20':r['收益20']})
    组表={n:共同[共同['窗口']==n].sort_values('事件').reset_index(drop=True) for n in [3,4,5,6]}
    for 层 in 阶段_层:
        for 快 in ['高速','非常高速']:
            for n,z in 组表.items():
                a=z[阶段_筛选(z,层,快)];b=z[阶段_筛选(z,层,'中段')]
                for h in [5,10,20]:
                    分段差.append({'区间':段,'窗口':n,'P分层':层,'高速定义':快,'期限':h,'高速笔数':len(a),'中段笔数':len(b),'均收差':a[f'收益{h}'].mean()-b[f'收益{h}'].mean(),'胜率差':(a[f'收益{h}']>0).mean()-(b[f'收益{h}']>0).mean()})
            if 段 not in ['全期','历史主评价2018—2022']:continue
            for 长 in [20,40]:
                w=阶段_权重(z3,段,长);dif={};point={};sizes={}
                for n,z in 组表.items():
                    masks=[阶段_筛选(z,层,x) for x in [快,'中段']];sizes[n]=[int(m.sum()) for m in masks]
                    for h in [5,10,20]:
                        for metric in ['均收','胜率']:
                            val=z[f'收益{h}'].to_numpy();val=(val>0).astype(float) if metric=='胜率' else val
                            arr=[];pt=[]
                            for m in masks:
                                den=w@m.astype(float)
                                with np.errstate(invalid='ignore',divide='ignore'):arr.append((w@(val*m))/den)
                                pt.append(val[m].mean() if m.any() else np.nan)
                            key=(n,h,metric);dif[key]=arr[0]-arr[1];point[key]=pt[0]-pt[1]
                            info={'区间':段,'窗口':n,'P分层':层,'高速定义':快,'区块':长,'期限':h,'指标':metric,'高速笔数':sizes[n][0],'中段笔数':sizes[n][1]}
                            区间.append(阶段_区间记录(dif[key],point[key],info))
                for n in [4,5,6]:
                    for h in [5,10,20]:
                        for metric in ['均收','胜率']:
                            key=(n,h,metric);base=(3,h,metric)
                            info={'区间':段,'长窗':n,'短窗':3,'P分层':层,'高速定义':快,'区块':长,'期限':h,'指标':metric,'最小单元笔数':min(sizes[n]+sizes[3])}
                            交互.append(阶段_区间记录(dif[key]-dif[base],point[key]-point[base],info))
    if 段 not in ['全期','历史主评价2018—2022']:continue
    for 层 in ['P25—50','P50—75']:
        for n in [5,6]:
            for h in [10,20]:
                for 列 in ['年份','行业代码']:
                    for drop in sorted(z3['信号日期'].str[:4].unique() if 列=='年份' else z3['行业代码'].unique()):
                        vals=[];ns=[]
                        for nn in [3,n]:
                            z=组表[nn];keep=z['信号日期'].str[:4]!=drop if 列=='年份' else z['行业代码']!=drop;z=z[keep]
                            for speed in ['高速','中段']:
                                a=z[阶段_筛选(z,层,speed)];vals.append(a[f'收益{h}'].mean());ns.append(len(a))
                        稳定.append({'区间':段,'长窗':n,'P分层':层,'期限':h,'删除类别':列,'删除':drop,'交互差':(vals[2]-vals[3])-(vals[0]-vals[1]),'最小单元笔数':min(ns)})
                # 四组均有事件的年份，以同样的年份等权去除构成差异。
                arrays=[]
                for nn in [3,n]:
                    z=组表[nn]
                    for speed in ['高速','中段']:
                        a=z[阶段_筛选(z,层,speed)].copy();a['年份']=a['信号日期'].str[:4];arrays.append(a.groupby('年份')[f'收益{h}'].mean())
                joined=pd.concat(arrays,axis=1).dropna()
                年等权.append({'区间':段,'长窗':n,'P分层':层,'期限':h,'共同年份数':len(joined),'共同年份':','.join(joined.index),'年份等权交互差':((joined.iloc[:,2]-joined.iloc[:,3])-(joined.iloc[:,0]-joined.iloc[:,1])).mean()})

for name,rows in [('窗口分布',分布),('分层速度收益',统计),('跨窗口相关',相关),('同买点迁移',迁移),('高速相对中段分段差',分段差),('分组差不确定性',区间),('窗口交互不确定性',交互),('删除年份行业交互',稳定),('共同年份等权交互',年等权)]:
    pd.DataFrame(rows).to_csv(阶段_输出/(name+'_V17.csv'),index=False,encoding='utf-8-sig')
assert 阶段_指纹()==阶段_元['冻结文件指纹']
(阶段_输出/'研究验收_V17.json').write_text(json.dumps({'冻结资产未变':True,'数据库连接':0,'输入SHA256':hashlib.sha256(阶段_源.read_bytes()).hexdigest(),'四窗共同全期买点':len(阶段_共同(阶段_范围(阶段_表,'全期')))//4,'重抽次数':2000,'同次重抽跨窗口日期权重相同':True},ensure_ascii=False,indent=2),encoding='utf-8')
print(pd.DataFrame(分布).query("区间=='全期' and 口径=='四窗共同'").to_string(index=False))
z=pd.DataFrame(统计);print(z[(z['区间']=='全期')&(z['口径']=='四窗共同')&z['速度'].isin(['中段','高速'])][['窗口','P分层','速度','事件数','胜率10','胜率20','均值10','均值20']].to_string(index=False))
z=pd.DataFrame(交互);print(z[(z['区间']=='全期')&(z['高速定义']=='高速')&(z['指标']=='均收')&(z['期限'].isin([10,20]))&(z['区块']==20)].to_string(index=False))
