"""V10机制诊断：每次只检验已登记的因果解释，不搜索指标组合。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'经济机制探索结果_V10'
阶段_输出.mkdir(exist_ok=True)


def 阶段_载入():
    p=阶段_目录/'入场优化探索结果_V09'
    元=json.loads((p/'输入登记_V09.json').read_text(encoding='utf-8'))
    with np.load(p/'探索输入特征_V09.npz') as f:x={k:f[k] for k in f.files}
    选择=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_12_V09.py'))
    准备=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    标签=评价['阶段_标签'](x['OHLC'])[10,.001]
    日期=np.asarray(元['日期']);终点=np.full(len(日期),'9999-99-99',dtype='<U10');终点[:-20]=日期[20:]
    区间={'诊断2014至2020':(日期<'2021-01-01')&(终点<'2021-01-01'),
          '历史验证2021至2022':(日期>='2021-01-01')&(终点<'2023-01-01')}
    return 元,x,选择,准备,标签,区间


def 阶段_检验(名称,合格,诊断组,附加特征,上下文):
    元,x,选择,准备,标签,区间=上下文
    收益=标签['行业入场研究观察期扣费收益率']
    汇总=[]
    基线=x['基线保留'];修正=准备['阶段_去重'](x['基线原始']&合格)
    信号={'冻结V07':基线,'固定原清单筛选':基线&合格,'筛选后重新去重':修正}
    for 名,条件 in 诊断组.items():信号['诊断/'+名]=基线&条件
    for 区,时间 in 区间.items():
        for 名,样本 in 信号.items():
            行=选择['阶段_汇总'](收益,标签['行业入场研究观察期最大不利幅度'],标签['行业入场研究观察期最大有利幅度'],样本,时间)
            汇总.append({'经济假设':名称,'区间':区,'样本':名,**行})
    表=pd.DataFrame(汇总)
    合格检验=[]
    for 区 in 区间:
        b=表[(表['区间']==区)&(表['样本']=='冻结V07')].iloc[0]
        for 名 in ['固定原清单筛选','筛选后重新去重']:
            a=表[(表['区间']==区)&(表['样本']==名)].iloc[0]
            合格检验.append({'区间':区,'样本':名,'半数事件':bool(a['事件数']>=.5*b['事件数']),
                         '二十行业':bool(a['覆盖行业数']>=20),'胜率不降':bool(a['胜率']>=b['胜率']),
                         '均值改善':bool(a['平均净收益']>b['平均净收益'])})
    通过=all(all(r[k] for k in ['半数事件','二十行业','胜率不降','均值改善']) for r in 合格检验)
    记录={'经济假设':名称,'允许锁定新时间验证':通过,'逐项':合格检验}
    表.to_csv(阶段_输出/(名称+'_诊断_V10.csv'),index=False,encoding='utf-8-sig')
    (阶段_输出/(名称+'_判定_V10.json')).write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    np.savez_compressed(阶段_输出/(名称+'_特征_V10.npz'),**附加特征,合格=合格,修正保留=修正)
    明细=[]
    for i,t in zip(*np.where(基线)):
        if not any(v[t] for v in 区间.values()):continue
        明细.append({'行业':元['行业'][i]['行业名称'],'行业代码':元['行业'][i]['行业代码'],'信号日':元['日期'][t],
                     '通过假设条件':bool(合格[i,t]),'十日净收益':float(收益[i,t]),
                     **{k:float(v[i,t]) for k,v in 附加特征.items()}})
    pd.DataFrame(明细).to_csv(阶段_输出/(名称+'_事件解释_V10.csv'),index=False,encoding='utf-8-sig')
    print(json.dumps(记录,ensure_ascii=False,indent=2));print(表.to_string(index=False))
    return 记录,表


def 阶段_窗口滚动假设():
    上下文=阶段_载入();元,x,选择,准备,标签,区间=上下文
    价格=x['OHLC'][:,:,3];滞后=准备['阶段_滞后']
    def 相对(值):
        return np.where(np.isfinite(值).all(axis=0)[None,:],值-np.mean(值,axis=0),np.nan)
    近期=相对(np.log(价格/滞后(价格,5)))
    滚出=相对(np.log(滞后(价格,20)/滞后(价格,25)))
    二十日=相对(np.log(价格/滞后(价格,20)))
    差=二十日-滞后(二十日,5)
    np.testing.assert_allclose(差,近期-滚出,atol=1e-12,equal_nan=True)
    特征={'行业入场机制最近五日相对新增收益':近期,'行业入场机制五日前滚出区间相对收益':滚出,
          '行业入场机制二十日相对收益五日变化':差}
    return 阶段_检验('窗口滚出与新增强势',近期>0,{
        '近期新增相对收益为正':近期>0,'近期新增相对收益非正':近期<=0,
        '旧弱势滚出但近期非正':(滚出<0)&(近期<=0)&(差>0)},特征,上下文)


def 阶段_共同市场假设():
    上下文=阶段_载入();元,x,选择,准备,标签,区间=上下文
    价格=x['OHLC'][:,:,3]
    指数=np.exp(np.mean(np.log(价格/价格[:,0,None]),axis=0))
    均线=pd.Series(指数).ewm(span=20,adjust=False,min_periods=20).mean().to_numpy()
    差=np.r_[np.nan,np.diff(均线)]
    广播=lambda a:np.broadcast_to(a,价格.shape).copy()
    特征={'行业入场机制全行业等权几何价格指数':广播(指数),
          '行业入场机制全行业几何价格二十日指数均线':广播(均线),
          '行业入场机制全行业短期共同趋势日变化':广播(差)}
    return 阶段_检验('行业相对优势与市场共同方向',广播(差)>0,{
        '共同趋势向上':广播(差)>0,'共同趋势非向上':广播(差)<=0},特征,上下文)


if __name__=='__main__':
    import sys
    if '--共同市场' in sys.argv:阶段_共同市场假设()
    else:阶段_窗口滚动假设()
