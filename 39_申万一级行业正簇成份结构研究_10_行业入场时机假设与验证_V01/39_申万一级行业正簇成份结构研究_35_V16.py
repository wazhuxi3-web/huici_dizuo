"""冻结V09买点的有限机制候选、联合区域、历史时序与稳健性研究。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '排名路径联合区域研究_V16'
阶段_前缀 = '行业排名路径窗口'
阶段_收益 = '行业入场研究观察期扣费收益率'
阶段_协议 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_排名路径联合区域研究协议_V16.md'
阶段_窗口 = [3, 4, 5, 6]
阶段_分位 = [45, 50, 55, 65, 70, 75, 80, 85, 90, 95, 100]
阶段_模式 = ['持续改善', '中段持续改善', '宽段持续改善', '高速持续改善', '高持续改善']
阶段_区间 = {'全期': ('2014-01-01','2023-01-01'), '发现2014—2017': ('2014-01-01','2018-01-01'),
             '验证2018—2020': ('2018-01-01','2021-01-01'), '复核2021—2022': ('2021-01-01','2023-01-01'),
             '历史主评价2018—2022': ('2018-01-01','2023-01-01')}


def 阶段_保存(名, 对象):
    def 转换(x):
        if isinstance(x, dict): return {str(k): 转换(v) for k,v in x.items()}
        if isinstance(x, (list, tuple)): return [转换(v) for v in x]
        if isinstance(x, np.ndarray): return 转换(x.tolist())
        if isinstance(x, (np.integer, np.bool_)): return x.item()
        if isinstance(x, (float, np.floating)): return float(x) if np.isfinite(x) else None
        return x
    (阶段_输出/名).write_text(json.dumps(转换(对象), ensure_ascii=False, allow_nan=False, separators=(',',':')), encoding='utf-8')


def 阶段_统计(表):
    结果 = {'事件数':len(表), '行业数':表['行业代码'].nunique(), '年份数':表['信号日期'].str[:4].nunique(),
            '日期数':表['信号日期'].nunique()}
    for h in [5,10,20]:
        收 = 表[f'收益{h}']
        结果.update({f'胜率{h}':(收>0).mean() if len(收) else np.nan, f'均值{h}':收.mean(), f'中位数{h}':收.median(),
                     f'日期等权均值{h}':表.groupby('信号日期')[f'收益{h}'].mean().mean(), f'下尾5%{h}':收.quantile(.05)})
    结果['目标达标'] = bool(len(表) and max(结果[f'胜率{h}'] for h in [5,10,20]) > .60
                           and 结果['均值10'] > .01 and 结果['均值20'] > .01)
    结果['达标胜率期限'] = '/'.join(str(h) for h in [5,10,20] if 结果[f'胜率{h}']>.60)
    return 结果


def 阶段_范围(表, 名):
    起, 止 = 阶段_区间[名] if 名 in 阶段_区间 else (str(名)+'-01-01',str(int(名)+1)+'-01-01')
    return 表[表['信号日期'].ge(起)&表['信号日期'].lt(止)&表['评价终点20'].lt(止)&表['二十日观察完整']].copy()


def 阶段_筛选(表, 模式, P=50, 下=50, 上=None):
    速度, 持续 = 表[阶段_前缀+'日均改善速度'], 表[阶段_前缀+'持续性分数']
    if 模式=='高持续改善': P=75 if P==50 else P
    合格 = (速度>0)&(持续>=P)
    if 模式 in ['中段持续改善','宽段持续改善']:
        上 = 上 if 上 is not None else (90 if 模式=='中段持续改善' else 95)
        合格 &= (速度>表[f'H{下}'])&(速度<=表[f'H{上}'])
    elif 模式=='高速持续改善': 合格 &= 速度>表[f'H{上 or 90}']
    return 合格


def 阶段_候选比较(表):
    行 = []
    for n in 阶段_窗口:
        子 = 表[表['窗口']==n]
        for 模式 in 阶段_模式:
            行.append({'窗口':n,'候选':f'{n}日{模式}','机制':模式,**阶段_统计(子[阶段_筛选(子,模式)])})
    return pd.DataFrame(行)


def 阶段_选择(表):
    统计 = 阶段_候选比较(表)
    合格 = 统计[(统计['事件数']>=15)&(统计['行业数']>=8)&(统计['年份数']>=3)&统计['目标达标']]
    if 合格.empty: return None, 统计
    合格 = 合格.assign(复杂度=合格['机制'].map({m:i for i,m in enumerate(阶段_模式)})).sort_values(
        ['均值10','均值20','胜率10','复杂度','窗口'], ascending=[False,False,False,True,True])
    return 合格.iloc[0].to_dict(), 统计


def 阶段_运行():
    阶段_输出.mkdir(exist_ok=True)
    指纹工具 = runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_22_V12.py'))
    指纹前 = 指纹工具['阶段_指纹']()
    基路径 = 阶段_目录/'买点路径收益联合研究_V15/V09全部买点指标与收益_V15.csv.gz'
    源 = pd.read_csv(基路径)
    元 = json.loads((阶段_目录/'排名路径研究结果_V12/研究启动记录_V12.json').read_text(encoding='utf-8'))
    assert 指纹前==元['冻结文件指纹']
    with np.load(阶段_目录/'排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
        排名, 行情 = f['排名'], f['OHLC']
    with np.load(阶段_目录/'排名持续性研究结果_V14/持续性特征与事件_V14.npz') as f:
        特征 = {k:f[k] for k in f.files}
    事件 = 源[源['观察期']==10].copy().reset_index(drop=True)
    收宽 = 源.pivot(index=['行业代码','信号日期','窗口'], columns='观察期', values=阶段_收益)
    for h in [1,3,5,10,20]:
        事件[f'收益{h}'] = [收宽.loc[(r.行业代码,r.信号日期,r.窗口),h] for r in 事件.itertuples()]
    核对 = 0
    for n in 阶段_窗口:
        速度矩阵 = 特征[f'{n}/{阶段_前缀}日均改善速度']
        for 行号, r in 事件[事件['窗口']==n].iterrows():
            i,t = int(r['行业索引']),int(r['日期索引'])
            d=-np.diff(排名[i,t-n:t+1]); D,A,Q=d.sum(),abs(d).sum(),(d*d).sum()
            np.testing.assert_allclose([r[阶段_前缀+'日均改善速度'],r[阶段_前缀+'持续性分数']], [D/n,100*D*A/(n*Q) if Q else 0],atol=1e-10)
            历=np.abs(速度矩阵[i,max(0,t-252):t]);历=历[np.isfinite(历)]
            for q in 阶段_分位: 事件.at[行号,f'H{q}']=np.quantile(历,q/100) if len(历)>=200 else np.nan
            np.testing.assert_allclose(事件.at[行号,'H90'],r[阶段_前缀+'历史速度第九十百分位'],equal_nan=True,atol=1e-12)
            for h in [1,3,5,10,20]:
                if t+h<len(元['日期']): np.testing.assert_allclose(r[f'收益{h}'],行情[i,t+h,3]*.999/(行情[i,t+1,0]*1.001)-1,atol=1e-12)
            核对+=1
    事件['持续性区间']=np.select([事件[阶段_前缀+'持续性分数']<=0,事件[阶段_前缀+'持续性分数']<25,
        事件[阶段_前缀+'持续性分数']<50,事件[阶段_前缀+'持续性分数']<75],[0,1,2,3],default=4)
    事件['历史速度区间']=-1
    事件['绝对速度区间']=-1
    for k,r in 事件.iterrows():
        v=r[阶段_前缀+'日均改善速度']
        if v<=0: continue
        事件.at[k,'绝对速度区间']=np.searchsorted([1,2,3,4],v,side='left')
        if pd.notna(r.H50):事件.at[k,'历史速度区间']=np.searchsorted([r.H50,r.H70,r.H80,r.H90,r.H95],v,side='left')
    assert len(事件)==808 and len(事件[['行业代码','信号日期']].drop_duplicates())==202
    完整=阶段_范围(事件,'全期')
    assert len(完整)==4*199
    # 先在发现区间锁定候选，后续区间的比较不参与候选挑选。
    选,发现表=阶段_选择(阶段_范围(事件,'发现2014—2017'))
    阶段_保存('发现期候选锁定_V16.json',{'选择':选,'仅使用20日终点早于':'2018-01-01','用户目标':'max(5/10/20日胜率)>60%，10/20日均值均>1%',
                  '候选总数':20,'状态':'发现达标候选已锁定' if 选 else '发现期无合格候选','发现期比较':发现表.to_dict('records')})
    比较=[];格子=[];单维=[]
    for 段 in [*阶段_区间,*map(str,range(2015,2023))]:
        基=阶段_范围(事件,段)
        比较.append({'区间':段,'窗口':0,'候选':'冻结V09','机制':'冻结V09',**阶段_统计(基[基['窗口']==3])})
        for r in 阶段_候选比较(基).to_dict('records'):比较.append({'区间':段,**r})
        if 段 not in 阶段_区间:continue
        for n in 阶段_窗口:
            子=基[基['窗口']==n]
            for 轴,列,数 in [('历史速度分带','历史速度区间',6),('绝对速度分带','绝对速度区间',5)]:
                for p in range(1,5):
                    for v in range(数):
                        分=子[(子['持续性区间']==p)&(子[列]==v)]
                        格子.append({'区间':段,'窗口':n,'坐标':轴,'持续性区间':p,'速度区间':v,
                                     'V最小':分[阶段_前缀+'日均改善速度'].min(),'V最大':分[阶段_前缀+'日均改善速度'].max(),
                                     **阶段_统计(分)})
            for 列 in ['持续性区间','历史速度区间','绝对速度区间']:
                for 值,分 in 子.groupby(列):单维.append({'区间':段,'窗口':n,'分类':列,'组':int(值),**阶段_统计(分)})
    比较表=pd.DataFrame(比较);比较表.to_csv(阶段_输出/'有限候选与时间分段_V16.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(格子).to_csv(阶段_输出/'联合范围统计_V16.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(单维).to_csv(阶段_输出/'单维范围统计_V16.csv',index=False,encoding='utf-8-sig')
    事件.to_csv(阶段_输出/'全部买点联合区域明细_V16.csv.gz',index=False,compression='gzip',encoding='utf-8-sig')
    稳健=[];邻域=[];区块=[];覆盖=[]
    if 选:
        n,模式=int(选['窗口']),选['机制']
        for 段 in ['全期','历史主评价2018—2022','验证2018—2020','复核2021—2022']:
            基=阶段_范围(事件,段);基=基[基['窗口']==n];掩=阶段_筛选(基,模式);入=基[掩];弃=基[~掩]
            for 类,分 in [('保留',入),('排除',弃)]:稳健.append({'区间':段,'处理':类,**阶段_统计(分)})
            if 段 not in ['全期','历史主评价2018—2022']:continue
            for h in [10,20]:
                稳健.append({'区间':段,'处理':f'删除最大{h}日盈利',**阶段_统计(入.drop(入[f'收益{h}'].idxmax()))})
            for 列 in ['行业代码','年份']:
                z=入.assign(年份=入['信号日期'].str[:4])
                for v,g in z.groupby(列):
                    稳健.append({'区间':段,'处理':'删除'+str(v),**阶段_统计(z[z[列]!=v])})
                    覆盖.append({'区间':段,'分类':列,'组':str(v),**阶段_统计(g)})
            加费=入.copy()
            for h in [5,10,20]:加费[f'收益{h}']=(加费[f'收益{h}']+1)/(.999/1.001)*(.998/1.002)-1
            稳健.append({'区间':段,'处理':'每边20基点',**阶段_统计(加费)})
            for p in ([65,75,85] if 模式=='高持续改善' else [40,50,60]):
                for lo,hi in ([(45,85),(50,90),(55,95)] if 模式=='中段持续改善' else [(45,90),(50,95),(55,100)] if 模式=='宽段持续改善' else [(50,85),(50,90),(50,95)] if 模式=='高速持续改善' else [(50,None)]):
                    分=基[阶段_筛选(基,模式,P=p,下=lo,上=hi)]
                    邻域.append({'区间':段,'窗口':n,'P下限':p,'H下界分位':lo,'H上界分位':hi,**阶段_统计(分)})
            for nn in 阶段_窗口:
                分=阶段_范围(事件,段);分=分[分['窗口']==nn]
                邻域.append({'区间':段,'窗口':nn,'P下限':75 if 模式=='高持续改善' else 50,'H下界分位':np.nan,'H上界分位':np.nan,**阶段_统计(分[阶段_筛选(分,模式)])})
            区块工具=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_23_V12.py'))
            日=np.asarray(元['日期']);日=日[(日>=阶段_区间[段][0])&(日<阶段_区间[段][1])]
            for h in [5,10,20]:
                a=入.copy();b=弃.copy();a[阶段_收益]=a[f'收益{h}'];b[阶段_收益]=b[f'收益{h}']
                for r in 区块工具['阶段_区块比较'](a,b,日,'保留减排除',段):区块.append({'观察期':h,**r})
    for 名,表 in [('稳健性',稳健),('阈值邻域',邻域),('日期区块比较',区块),('行业年份覆盖',覆盖)]:
        pd.DataFrame(表).to_csv(阶段_输出/(名+'_V16.csv'),index=False,encoding='utf-8-sig')
    # 年度扩展历史选择；本轮只是固定事件集过滤，不重新去重、不模拟组合仓位。
    滚动=[];滚动事件=[]
    for y in range(2018,2023):
        训练=完整[完整['评价终点20']<f'{y}-01-01']
        当选, _=阶段_选择(训练)
        年表=阶段_范围(事件,str(y))
        if 当选:
            年表=年表[年表['窗口']==int(当选['窗口'])];年表=年表[阶段_筛选(年表,当选['机制'])];名=当选['候选']
        else:年表=年表[年表['窗口']==3];名='冻结V09（发现无合格，不附加过滤）'
        滚动.append({'年份':y,'当年事前选择':名,**阶段_统计(年表)});滚动事件.append(年表)
    滚动.append({'年份':'合计','当年事前选择':'逐年选择',**阶段_统计(pd.concat(滚动事件))})
    pd.DataFrame(滚动).to_csv(阶段_输出/'逐年扩展验证_V16.csv',index=False,encoding='utf-8-sig')
    # 可视化只保留必要数值和事件索引；决策分组始终使用未舍入数值。
    图数据=json.loads((阶段_目录/'买点路径收益联合研究_V15/交互数据_V15.json').read_text(encoding='utf-8'))
    点=[]
    for e in 图数据['events']:
        z=事件[(事件['行业代码']==e['code'])&(事件['信号日期']==e['date'])].sort_values('窗口')
        点.append({'code':e['code'],'name':e['name'],'date':e['date'],'entry':e['entry'],'end':z.iloc[0]['评价终点20'] if e['complete'] else '',
            'complete':e['complete'],'rank':e['rank'],'p':z[阶段_前缀+'持续性分数'].to_list(),'v':z[阶段_前缀+'日均改善速度'].to_list(),
            'pb':z['持续性区间'].to_list(),'hb':z['历史速度区间'].to_list(),'vb':z['绝对速度区间'].to_list(),
            'hs':z[[f'H{k}' for k in [50,70,80,90,95]]].values.tolist(),
            'r':{str(h):float(z.iloc[0][f'收益{h}'])*100 for h in [5,10,20]},'bars':e['bars']})
    阶段_保存('交互数据_V16.json',{'events':点,'stats':比较,'cells':格子,'selected':选,'periods':阶段_区间,'neighbors':邻域,'rolling':滚动})
    assert 指纹前==指纹工具['阶段_指纹']()
    阶段_保存('研究验收_V16.json',{'通过':True,'冻结买点':202,'完整可比买点':199,'独立公式及收益核验':核对,'候选':20,'数据库连接':0,
        '冻结资产未变':True,'输入SHA256':hashlib.sha256(基路径.read_bytes()).hexdigest(),'协议SHA256':hashlib.sha256(阶段_协议.read_bytes()).hexdigest()})
    print(json.dumps({'选择':选,'发现候选':发现表[['候选','事件数','胜率5','胜率10','胜率20','均值10','均值20','目标达标']].to_dict('records')},ensure_ascii=False,default=str))
    print(比较表[(比较表['区间'].isin(['全期','历史主评价2018—2022','验证2018—2020','复核2021—2022']))&比较表['候选'].isin(['冻结V09',选['候选'] if 选 else ''])].to_string(index=False))
    print(pd.DataFrame(滚动).to_string(index=False))


if __name__=='__main__':阶段_运行()
