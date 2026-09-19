"""V09独立数值核验；该批筛选已归档，正式解释图使用V10输出。"""
from pathlib import Path
import json
import hashlib
import sqlite3
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录/'入场优化探索结果_V09'


def 阶段_核验():
    元 = json.loads((阶段_输出/'输入登记_V09.json').read_text(encoding='utf-8'))
    日期 = 元['日期']
    with np.load(阶段_输出/'探索输入特征_V09.npz') as f: x={k:f[k] for k in f.files}
    with np.load(阶段_输出/'候选信号集合_V09.npz') as f: 信号={k:f[k] for k in f.files}
    锁定 = json.loads((阶段_输出/'候选锁定_V09.json').read_text(encoding='utf-8'))
    事件 = pd.read_csv(阶段_输出/'锁定候选入场评价_V09.csv.gz')
    报告 = {}
    源表 = pd.read_csv(阶段_目录/'入场验证结果_V07b/全部入场事件与评价_V07.csv.gz')
    源表 = 源表[源表['主评价保留'] & 源表['二十日观察完整'] & (源表['每边费用']==.001)]
    对比 = 事件[(事件['候选']=='冻结V07')&(事件['每边费用']==.001)].merge(
        源表, on=['行业代码','信号日期','观察期'], suffixes=('_新','_旧'), validate='one_to_one')
    assert len(对比)==len(源表)
    for 字段 in ['观察期扣费收益率','观察期最大不利幅度','观察期最大有利幅度','相对同日行业收益差']:
        np.testing.assert_allclose(对比['行业入场研究'+字段+'_新'],对比['行业入场研究'+字段+'_旧'],equal_nan=True)
    报告['冻结V07原有事件评价逐笔一致'] = len(对比)
    for 行 in 事件.to_dict('records'):
        i,t,h,f=行['行业索引'],行['日期索引'],行['观察期'],行['每边费用']
        价 = x['OHLC'][i]
        assert 行['买入日期']==日期[t+1] and 行['评价日期']==日期[t+h]
        assert np.isclose(行['行业入场研究观察期扣费收益率'],价[t+h,3]*(1-f)/(价[t+1,0]*(1+f))-1)
        assert np.isclose(行['行业入场研究观察期最大不利幅度'],max(0,1-min(价[t+1:t+h+1,2])/价[t+1,0]))
    报告['所有候选标签日期费用及最不利幅度独立核验'] = len(事件)
    for 键, 值 in 信号.items():
        if not 键.startswith('保留/'): continue
        原始=信号[键.replace('保留/','原始/')]
        for i in range(len(值)):
            预期=[];前=-21
            for t in np.flatnonzero(原始[i]):
                if t-前>20:预期.append(t);前=t
            assert np.array_equal(np.flatnonzero(值[i]),预期)
        assert np.all(~原始 | x['基线原始'])
    报告['全部候选去重与基线子集核验'] = True
    收盘=x['OHLC'][:,:,3]
    for i,t in zip(*np.where(x['基线原始'])):
        for n,中文 in [(5,'五'),(20,'二十'),(60,'六十')]:
            字段=f'行业入场探索{中文}日原始价格乖离率'
            assert np.isclose(x[字段][i,t],收盘[i,t]/np.mean(收盘[i,t-n+1:t+1])-1)
            历史=x[字段][i,max(0,t-252):t];历史=历史[np.isfinite(历史)]
            if len(历史)>=200:assert np.isclose(x[字段+'历史第七十五百分位值'][i,t],np.quantile(历史,.75))
        assert np.isclose(x['行业入场探索前二十日最高收盘价'][i,t],np.max(收盘[i,t-20:t]))
        q=x['质量分'][i]
        assert np.isclose(x['行业入场探索二十四日质量分单日变化'][i,t],q[t]-q[t-1])
        # 用25个价格、24个日收益率独立核验24交易日质量公式。
        p=收盘[i,t-24:t+1]; y=np.log(p);时间=np.arange(25)
        拟合=np.polyval(np.polyfit(时间,y,1),时间)
        r2=1-np.sum((y-拟合)**2)/np.sum((y-y.mean())**2)
        期望=((p[-1]/p[0])**(252/24)-1)*r2/(np.std(p[1:]/p[:-1]-1,ddof=1)*np.sqrt(252))
        assert np.isclose(q[t],期望,rtol=1e-7,atol=1e-9)
    报告['原始信号日回看窗口分位及质量公式独立核验'] = int(x['基线原始'].sum())
    # 单独查一次原始表，Python逐成分累加，核对用户指出的停牌日。
    库=sqlite3.connect(Path(元['股票主库']).as_uri()+'?mode=ro',uri=True)
    try:
        库.execute('PRAGMA query_only=ON')
        库.execute('ATTACH DATABASE ? AS 权重库',(Path(元['成分主库']).as_uri()+'?mode=ro',))
        assert 库.execute('PRAGMA query_only').fetchone()[0]==1
        状态=库.execute('SELECT 状态 FROM 股票历史状态 WHERE 股票代码=? AND 日期=?',('600856',20190307)).fetchall()
        assert 状态==[('停牌',)]
        字段=[类+向+'金额' for 类 in ['小单','中单','大单','特大单'] for 向 in ['买入','卖出']]+['净流入金额']
        查询='SELECT w.股票代码,w.权重,s.状态,'+','.join('f."'+a+'"' for a in 字段)+' FROM 权重库.板块权重 w LEFT JOIN 股票资金流向日表 f ON f.股票代码=substr(w.股票代码,1,6) AND f.日期=CAST(w.交易日期 AS INTEGER) LEFT JOIN 股票历史状态 s ON s.股票代码=substr(w.股票代码,1,6) AND s.日期=CAST(w.交易日期 AS INTEGER) WHERE w.板块代码=? AND w.交易日期=?'
        rows=库.execute(查询,('801960.SI','20190307')).fetchall()
    finally:库.close()
    合=np.zeros(5);权和=0;停牌=[]
    for 码,权,状态,*金额 in rows:
        if 权==0:continue
        if 状态=='停牌':金额=[0]*9;停牌.append(码)
        assert np.isfinite(金额).all()
        数=np.asarray(金额);值=np.r_[数[:8:2]-数[1:8:2],数[8]]
        合+=权*值;权和+=权
    i=next(i for i,a in enumerate(元['行业']) if a['行业代码']=='801960.SI');t=日期.index('2019-03-07')
    for k,名 in enumerate(['小单净流入','中单净流入','大单净流入','特大单净流入','净流入净额']):
        assert np.isclose(x['资金/'+名][i,t],合[k]/权和)
    报告['停牌原表及行业资金加权独立核验']={'行业':'801960.SI','日期':'2019-03-07','成分数':len(rows),'停牌':停牌,'五条曲线有限':True}
    报告['主库访问']='mode=ro且query_only=ON；仅SELECT；不建立数据库'
    assert hashlib.sha256((阶段_目录/'入场验证结果_V07b/冻结入场清单_V07.csv').read_bytes()).hexdigest()==元['V07清单文件SHA256']
    报告['V07冻结清单未变']=True
    (阶段_输出/'独立核验_V09.json').write_text(json.dumps(报告,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(报告,ensure_ascii=False,indent=2))
    return 元,x,事件,锁定


def 阶段_图例(元,x,事件,锁定):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    if not 锁定['首选']:return
    plt.rcParams.update({'font.sans-serif':['Microsoft YaHei'],'axes.unicode_minus':False,'font.size':10})
    子=事件[(事件['候选']==锁定['首选'])&(事件['观察期']==10)&(事件['每边费用']==.001)&(事件['信号日期']>='2021-01-01')]
    字段='行业入场研究观察期扣费收益率';案例=[]
    for 正 in [True,False]:
        分组=子[(子[字段]>0)==正].sort_values([字段,'行业代码','信号日期'])
        案例.append(分组.iloc[len(分组)//2])
    fig,axs=plt.subplots(5,2,figsize=(17,12.5),sharex='col',gridspec_kw={'height_ratios':[2.5,1.2,1,1,1.1]},layout='constrained')
    图例=[]
    for 列,例 in enumerate(案例):
        i,t=int(例['行业索引']),int(例['日期索引']);起=max(0,t-35);止=min(len(元['日期']),t+25)
        位=np.arange(起,止);p=x['OHLC'][i,起:止];ax=axs[0,列]
        for 日,(开,高,低,收) in zip(位,p):
            色='#c9453d' if 收>=开 else '#27886d'
            ax.vlines(日,低,高,color=色,lw=.8)
            ax.add_patch(Rectangle((日-.32,min(开,收)),.64,max(abs(收-开),.1),facecolor=色,edgecolor=色,lw=.7))
        ema=pd.Series(x['OHLC'][i,:,3]).ewm(span=60,adjust=False).mean().to_numpy()
        ax.plot(位,ema[起:止],color='#d459a4',lw=1,label='价格EMA60')
        ax.scatter([t+1],[x['OHLC'][i,t+1,0]],marker='^',s=100,color='#783dc5',edgecolor='white',zorder=6,label='次日开盘入场')
        ax.set_title(f"{'成功案例' if 列==0 else '失败案例'}｜{例['行业名称']} {例['行业代码']}\n信号 {例['信号日期']} → 买入 {例['买入日期']}；10日净收益 {例[字段]:+.2%}",loc='left',fontsize=12)
        ax.legend(loc='upper left',frameon=False,fontsize=9);ax.set_ylabel('行业指数')
        q=x['质量分'][i]
        axs[1,列].plot(位,q[起:止],color='#2472a5',label='24日质量分')
        axs[1,列].scatter([t-1,t],[q[t-1],q[t]],color=['#84929e','#783dc5'],s=28,zorder=5)
        axs[1,列].set_title(f'质量分 {q[t-1]:.3f} → {q[t]:.3f}；单日改善 {q[t]-q[t-1]:+.3f}',loc='left',fontsize=10)
        axs[1,列].set_ylabel('质量分')
        for 名,色,标签 in [('行业入场探索五日加权净流入合计','#306dc0','总净额'),('行业入场探索五日大额加权净流入合计','#e18b29','大单＋特大单')]:
            axs[2,列].plot(位,x[名][i,起:止]/10000,color=色,label=标签)
        axs[2,列].set_ylabel('5日资金合计\n源单位×10⁴');axs[2,列].legend(frameon=False,fontsize=8,loc='upper left')
        axs[3,列].plot(位,100*x['行业入场探索五日原始价格乖离率'][i,起:止],color='#8c5ac2',label='5日原始乖离')
        axs[3,列].plot(位,100*x['行业入场探索五日原始价格乖离率历史第七十五百分位值'][i,起:止],color='#8c5ac2',ls='--',label='此前历史P75')
        axs[3,列].set_ylabel('乖离率（%）');axs[3,列].legend(frameon=False,fontsize=8,loc='upper left')
        axs[4,列].plot(位,x['官方行业二十交易日有方向实体异常值'][i,起:止],color='#286890',label='有方向实体/前ATR20')
        axs[4,列].plot(位,x['官方行业二十交易日波动率比率'][i,起:止],color='#d08a30',label='TR/前ATR20',alpha=.85)
        axs[4,列].set_ylabel('波幅倍数');axs[4,列].legend(frameon=False,fontsize=8,loc='upper left')
        for ax in axs[:,列]:
            ax.axvline(t,color='#6b7280',ls='--',lw=1)
            ax.axvspan(t+1,t+10,color='#7f63ba',alpha=.07)
            ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)
        for ax in axs[1:,列]:ax.axhline(0,color='#777',lw=.6,alpha=.5)
        ticks=[起,t-15,t,t+10,止-1];ticks=sorted(set(j for j in ticks if 起<=j<止))
        axs[4,列].set_xticks(ticks,[元['日期'][j] for j in ticks],rotation=25,ha='right')
        图例.append({'类型':'成功' if 列==0 else '失败','行业':例['行业名称'],'信号日期':例['信号日期'],'买入日期':例['买入日期'],'十日净收益':例[字段],
                    '前日质量':float(q[t-1]),'当日质量':float(q[t]),'五日资金合计':float(x['行业入场探索五日加权净流入合计'][i,t]),
                    '五日大额资金合计':float(x['行业入场探索五日大额加权净流入合计'][i,t]),
                    '五日乖离':float(x['行业入场探索五日原始价格乖离率'][i,t]),
                    '有方向实体异常':float(x['官方行业二十交易日有方向实体异常值'][i,t]),'波幅比率':float(x['官方行业二十交易日波动率比率'][i,t])})
    fig.suptitle('V09锁定候选的事后图例：同样质量改善，后续结果仍不同\n各取最后两年盈利组/亏损组的中间事件；灰虚线为信号日，浅紫区为10日评价窗口；下方资金、乖离和波幅仅作诊断',fontsize=13)
    fig.savefig(阶段_输出/'成功失败K线对照_V09.png',dpi=140)
    plt.close(fig)
    (阶段_输出/'图例取样记录_V09.json').write_text(json.dumps(图例,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(图例,ensure_ascii=False,indent=2))


if __name__=='__main__':
    阶段_核验()
