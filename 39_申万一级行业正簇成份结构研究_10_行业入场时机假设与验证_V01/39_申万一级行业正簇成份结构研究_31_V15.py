"""固定V09买点的速度、持续性与前瞻收益联合诊断，不生成新交易规则。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录 / '买点路径收益联合研究_V15'
前缀 = '行业排名路径窗口'
收益名 = '行业入场研究观察期扣费收益率'
组名 = ['持续·非高速', '持续·高速', '低持续·非高速', '低持续·高速', '净退步或持平', '历史阈值缺失']

def 统计(表):
    收 = 表[收益名].dropna()
    return {'事件数':len(收), '行业数':表['行业代码'].nunique(), '胜率':float((收>0).mean()),
            '平均扣费收益':float(收.mean()), '中位扣费收益':float(收.median()),
            '日期等权平均收益':float(表.groupby('信号日期')[收益名].mean().mean())}

def 分组(特):
    速,分,高 = [特[前缀+名] for 名 in ['日均改善速度','持续性分数','历史速度第九十百分位']]
    return np.where(~np.isfinite(高),'历史阈值缺失',np.where(速<=0,'净退步或持平',
        np.where(分>=50,np.where(速>高,'持续·高速','持续·非高速'),np.where(速>高,'低持续·高速','低持续·非高速'))))

def 范围(表,段):
    有效=表['二十日观察完整'].astype(bool)
    if 段=='主区间2018—2022': 有效 &= 表['信号日期'].ge('2018-01-01')
    elif 段=='早期2014—2017': 有效 &= 表['评价终点20'].lt('2018-01-01')
    elif 段=='后期2021—2022': 有效 &= 表['信号日期'].ge('2021-01-01')
    elif len(段)==4: 有效 &= 表['信号日期'].str.startswith(段) & 表['评价终点20'].str.startswith(段)
    return 表[有效].copy()

def 运行():
    输出.mkdir(exist_ok=True)
    工具=runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_28_V14.py'))
    区块工具=runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_23_V12.py'))
    指纹前=工具['工具']['阶段_指纹']()
    元=json.loads((目录/'排名路径研究结果_V12/研究启动记录_V12.json').read_text(encoding='utf-8'))
    assert 指纹前==元['冻结文件指纹']
    日期=元['日期']
    with np.load(目录/'排名路径研究结果_V12/排名路径特征与事件_V12.npz') as 文件:
        排名,行情,保留=文件['排名'],文件['OHLC'],文件['保留/冻结V09']
    with np.load(目录/'排名持续性研究结果_V14/持续性特征与事件_V14.npz') as 文件:
        原特={k:文件[k] for k in 文件.files}
    事件=pd.read_csv(目录/'入场验证结果_V09b/全部入场事件与评价_V09.csv.gz')
    事件=事件[事件['主评价保留'].astype(bool)&np.isclose(事件['每边费用'],.001)].copy()
    清单=pd.read_csv(目录/'入场验证结果_V09b/冻结入场清单_V09.csv')
    assert len(清单)==202
    assert set(map(tuple,事件[['行业代码','信号日期']].drop_duplicates().to_numpy()))==set(map(tuple,清单[['行业代码','信号日期']].to_numpy()))
    事件['评价终点20']=[日期[t+20] if t+20<len(日期) else '' for t in 事件['日期索引']]
    集=[]; 核对=0
    for n in [3,4,5,6]:
        特=工具['阶段_指标'](排名,n)
        for 名,值 in 特.items(): np.testing.assert_equal(值,原特[f'{n}/{名}'])
        for 行 in 清单.itertuples(index=False):
            i,t=行.行业索引,行.日期索引
            d=-np.diff(排名[i,t-n:t+1]);D=d.sum();A=abs(d).sum();Q=(d*d).sum()
            np.testing.assert_allclose(特[前缀+'持续性分数'][i,t],100*D*A/(n*Q) if Q else 0,atol=1e-10)
            np.testing.assert_allclose(特[前缀+'日均改善速度'][i,t],D/n)
            历=abs(特[前缀+'日均改善速度'][i,max(0,t-252):t]);历=历[np.isfinite(历)]
            if len(历)>=200: np.testing.assert_allclose(特[前缀+'历史速度第九十百分位'][i,t],np.quantile(历,.9))
            核对+=1
        子=事件.copy();子['窗口']=n
        ii,tt=子['行业索引'].to_numpy(),子['日期索引'].to_numpy()
        for 名,值 in 特.items(): 子[名]=值[ii,tt]
        子['联合分组']=分组(特)[ii,tt]
        子['排名路径']=[' → '.join(str(int(x)) for x in 排名[i,t-n:t+1]) for i,t in zip(ii,tt)]
        for 行 in 子.itertuples(index=False):
            i,t,h=行.行业索引,行.日期索引,行.观察期
            if t+h<len(日期):
                实值=行情[i,t+h,3]*.999/(行情[i,t+1,0]*1.001)-1
                np.testing.assert_allclose(getattr(行,收益名),实值,atol=1e-12)
        集.append(子)
    表=pd.concat(集,ignore_index=True)
    表.to_csv(输出/'V09全部买点指标与收益_V15.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    简列=['行业代码','行业名称','信号日期','模拟入场日期','窗口','观察期','二十日观察完整','排名路径','联合分组',前缀+'持续性分数',前缀+'日均改善速度',前缀+'历史速度第九十百分位',收益名]
    表[简列].to_csv(输出/'买点速查表_V15.csv',index=False,encoding='utf-8-sig')
    汇总=[];关联=[];条件关联=[];敏感=[];区块=[]
    for 段 in ['全期','主区间2018—2022','早期2014—2017','后期2021—2022',*map(str,range(2014,2023))]:
        基=范围(表,段)
        for (n,h),子 in 基.groupby(['窗口','观察期']):
            for 名 in ['全部买点',*组名]:
                a=子 if 名=='全部买点' else 子[子['联合分组']==名]
                汇总.append({'区间':段,'窗口':n,'观察期':h,'联合分组':名,**统计(a)})
            if 段 not in ['全期','主区间2018—2022']:continue
            for 名 in ['持续性分数','日均改善速度','方向一致度','变化均匀度']:
                关联.append({'区间':段,'窗口':n,'观察期':h,'指标':前缀+名,'事件数':len(子),
                    'Spearman相关':子[前缀+名].rank().corr(子[收益名].rank())})
            特征=子[[前缀+'持续性分数',前缀+'日均改善速度','官方行业六十日累计涨幅行业排名']].to_numpy(float)
            年=pd.get_dummies(子['信号日期'].str[:4],drop_first=True,dtype=float).to_numpy()
            for j,名 in enumerate(['持续性分数','日均改善速度']):
                x=pd.Series(特征[:,j]).rank().to_numpy();y=子[收益名].rank().to_numpy()
                控=np.column_stack([np.ones(len(子)),pd.DataFrame(特征[:,[1-j,2]]).rank().to_numpy(),年])
                xr=x-控@np.linalg.lstsq(控,x,rcond=None)[0];yr=y-控@np.linalg.lstsq(控,y,rcond=None)[0]
                条件关联.append({'区间':段,'窗口':n,'观察期':h,'指标':前缀+名,'偏秩相关':np.corrcoef(xr,yr)[0,1],'事件数':len(子)})
            if h not in [5,10]:continue
            a=子[子['联合分组']=='持续·非高速']
            对照={'其余可判定买点':子[~子['联合分组'].isin(['持续·非高速','历史阈值缺失'])],
                  '同非高速低持续':子[子['联合分组']=='低持续·非高速'],
                  '同持续高速':子[子['联合分组']=='持续·高速']}
            日=np.asarray(日期);日=日[(日>='2018-01-01') if 段.startswith('主') else (日>='2014-01-01')]
            for 对照名,b in 对照.items():
                if len(a) and len(b):
                    结果=区块工具['阶段_区块比较'](a,b,日,'稳步减'+对照名,段)
                    区块.extend([{'窗口':n,'观察期':h,**x} for x in 结果])
            b=对照['其余可判定买点']
            for 类型 in ['原样','删除稳步组最大盈利',*['删除行业:'+c for c in 子['行业代码'].unique()],*['删除年份:'+y for y in 子['信号日期'].str[:4].unique()]]:
                aa,bb=a,b
                if 类型=='删除稳步组最大盈利' and len(a):aa=a.drop(a[收益名].idxmax())
                elif 类型.startswith('删除行业:'):
                    c=类型.split(':')[1];aa=a[a['行业代码']!=c];bb=b[b['行业代码']!=c]
                elif 类型.startswith('删除年份:'):
                    y=类型.split(':')[1];aa=a[~a['信号日期'].str.startswith(y)];bb=b[~b['信号日期'].str.startswith(y)]
                sa,sb=统计(aa),统计(bb)
                敏感.append({'区间':段,'窗口':n,'观察期':h,'处理':类型,'稳步笔数':len(aa),'对照笔数':len(bb),
                    '胜率差':sa['胜率']-sb['胜率'],'平均收益差':sa['平均扣费收益']-sb['平均扣费收益'],
                    '日期等权收益差':sa['日期等权平均收益']-sb['日期等权平均收益']})
    for 名,记录 in [('联合分组收益',汇总),('连续指标关联',关联),('控制后关联',条件关联),('日期区块区间',区块),('删点稳健性',敏感)]:
        pd.DataFrame(记录).to_csv(输出/(名+'_V15.csv'),index=False,encoding='utf-8-sig')
    # 交互图保留全202买点；缩减显示精度只用于展示，不用于统计。
    点=[]
    for 行 in 清单.sort_values(['信号日期','行业代码']).itertuples(index=False):
        i,t=行.行业索引,行.日期索引
        item={'code':行.行业代码,'name':行.行业名称,'date':行.信号日期,'entry':行.模拟入场日期,'complete':bool(t+20<len(日期)),
              'rank':排名[i,t-6:t+1].astype(int).tolist(),'p':[],'v':[],'q':[],'group':[],'r':{},'bars':[]}
        for n in [3,4,5,6]:
            for 短,名 in [('p','持续性分数'),('v','日均改善速度'),('q','历史速度第九十百分位')]:
                值=float(原特[f'{n}/{前缀}{名}'][i,t]);item[短].append(round(值,5) if np.isfinite(值) else None)
            item['group'].append(表[(表['行业索引']==i)&(表['日期索引']==t)&(表['窗口']==n)]['联合分组'].iloc[0])
        for h in [1,3,5,10,20]:
            item['r'][str(h)]=round(float(行情[i,t+h,3]*.999/(行情[i,t+1,0]*1.001)-1)*100,6) if t+h<len(日期) else None
        for k in range(max(0,t-20),min(t+21,len(日期))):
            item['bars'].append([k-t,日期[k],*[round(float(v),3) for v in 行情[i,k]]])
        点.append(item)
    显示={'events':点,'groups':组名,'stats':[{k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in x.items()} for x in 汇总 if x['区间'] in ['全期','主区间2018—2022']]}
    (输出/'交互数据_V15.json').write_text(json.dumps(显示,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf-8')
    assert 指纹前==工具['工具']['阶段_指纹']()
    记录={'通过':True,'固定买点':202,'完整20日买点':int(清单['日期索引'].lt(len(日期)-20).sum()),
          '公式独立核对':核对,'收益直接OHLC核对':len(表),'冻结资产未变':True,'数据库连接':0,
          '输入SHA256':指纹前,'协议SHA256':hashlib.sha256((目录/'39_申万一级行业正簇成份结构研究_10_买点路径收益联合诊断协议_V15.md').read_bytes()).hexdigest()}
    (输出/'研究验收_V15.json').write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    主=pd.DataFrame(汇总)
    print(主[(主['区间'].isin(['全期','主区间2018—2022']))&(主['观察期']==10)].to_string(index=False))

if __name__=='__main__':运行()
