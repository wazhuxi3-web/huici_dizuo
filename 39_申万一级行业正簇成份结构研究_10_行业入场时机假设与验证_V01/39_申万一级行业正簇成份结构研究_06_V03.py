"""V03边界、时点、独立标签及对照验收。"""
from __future__ import annotations
import copy
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录/'入场验证结果_V03'


def 阶段_主程序():
    模块 = runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    数据 = 模块['阶段_读取']()
    元 = json.loads((阶段_输出/'事件准备记录_V03.json').read_text(encoding='utf-8'))
    with np.load(阶段_输出/'入场特征与事件_V03.npz',allow_pickle=False) as 档:
        输入 = {名:档[名] for 名 in 档.files}
    表 = pd.read_csv(阶段_输出/'全部入场事件与评价_V03.csv.gz')
    assert not 表.duplicated(['规格','行业代码','信号日期','观察期','每边费用']).any()
    原始数 = sum(x['原始'] for x in 元['触发数量'].values())
    assert len(表)==原始数*10
    日期 = 元['日期']
    代码 = [x['行业代码'] for x in 元['行业']]
    行情 = np.asarray([数据['数据'][c]['OHLC'] for c in 代码],float)
    通过项 = []
    # 历史分位独立排序插值，包含预热边界和期中/期末。
    核对数=0
    for n,z in [(20,'二十'),(25,'二十五'),(60,'六十')]:
        分数 = 输入[f'{n}/官方行业{z}交易日风险调整趋势质量分数']
        for i in [0,8,23,30]:
            for t in [199,200,219,220,224,225,259,260,500,1000,1800,2191]:
                有效 = sorted(float(x) for x in 分数[i,max(0,t-252):t] if np.isfinite(x))
                for p,名 in [(.5,'历史中位值'),(.75,'历史上四分位值'),(.9,'历史第九十百分位值'),(.95,'历史第九十五百分位值')]:
                    实际 = 输入[f'{n}/行业入场研究质量分{名}'][i,t]
                    if len(有效)<200:
                        assert np.isnan(实际)
                    else:
                        a=(len(有效)-1)*p
                        j=int(a)
                        手算=有效[j]+(a-j)*(有效[min(j+1,len(有效)-1)]-有效[j])
                        np.testing.assert_allclose(实际,手算,rtol=1e-12,atol=1e-12)
                    核对数+=1
    通过项.append(f'历史分位独立排序核对{核对数}项，历史不足为缺失')
    # 贪心去重重置边界：正好20日不保留，第21日可再次保留。
    示例=np.zeros((1,70),bool)
    示例[0,[0,1,20,21,22,41,42]]=True
    assert np.flatnonzero(模块['阶段_去重'](示例)[0]).tolist()==[0,21,42]
    for 名 in 元['规格']:
        原始=输入[f'规格/{名}/原始']
        保留=输入[f'规格/{名}/保留']
        assert not (保留&~原始).any()
        for i in range(31):
            assert (np.diff(np.flatnonzero(保留[i]))>20).all()
    通过项.append('原始事件与去重事件包含关系、20/21日边界通过')
    # 扰动T之后所有已有指标，重新构建特征与信号；不能改变T及以前。
    t=1400
    扰动=copy.deepcopy(数据)
    for c in 代码:
        日=扰动['数据'][c]['日记录']
        for 名,列 in 日.items():
            for k in range(t+1,len(列)):
                if isinstance(列[k],(float,int)) and not isinstance(列[k],bool):
                    列[k]=float(列[k])*1.73+.123
    指标,特征,规格=模块['阶段_构建'](扰动)
    for n,列 in 特征.items():
        for 名,值 in 列.items():
            np.testing.assert_allclose(值[:,:t+1],输入[f'{n}/{名}'][:,:t+1],rtol=0,atol=0,equal_nan=True)
    for 名,项 in 规格.items():
        for 键 in ['原始','保留','位置']:
            np.testing.assert_array_equal(项[键][:,:t+1],输入[f'规格/{名}/{键}'][:,:t+1])
    通过项.append('扰动2019年以后选定截点之后的全部指标，既往特征、排名分类、原始和去重事件均不变')
    # 逐条直接索引真实OHLC，独立重算固定终点、路径和同日行业对照。
    抽核=表.iloc[np.linspace(0,len(表)-1,350,dtype=int)]
    for _,行 in 抽核.iterrows():
        i,t,h=int(行['行业索引']),int(行['日期索引']),int(行['观察期'])
        f=行['每边费用']
        if t+h>=len(日期):
            assert pd.isna(行['行业入场研究观察期扣费收益率'])
            continue
        起点=行情[i,t+1,0]
        终点=行情[i,t+h,3]
        净值=(终点-终点*f)/(起点+起点*f)-1
        低=min(float(行情[i,k,2]) for k in range(t+1,t+h+1))
        高=max(float(行情[i,k,1]) for k in range(t+1,t+h+1))
        for 字段,期望 in [('观察期扣费收益率',净值),('观察期价格收益率',终点/起点-1),('观察期最大不利幅度',max(0,(起点-低)/起点)),('观察期最大有利幅度',max(0,(高-起点)/起点))]:
            np.testing.assert_allclose(行['行业入场研究'+字段],期望,rtol=1e-11,atol=1e-12)
        同日=[行情[j,t+h,3]*(1-f)/(行情[j,t+1,0]*(1+f))-1 for j in range(31) if j!=i]
        np.testing.assert_allclose(行['行业入场研究同日行业平均收益率'],sum(同日)/30,rtol=1e-11,atol=1e-12)
        assert 行['模拟入场日期']==日期[t+1] and 行['评价终点日期']==日期[t+h]
    通过项.append('350行跨规格、费用和期限的真实价格索引/收益/路径/同日对照独立核对通过')
    # 匹配明细不看未来，以直接循环独立核验最近邻与代码决胜。
    with gzip.open(阶段_输出/'匹配对照明细_V03.json.gz','rt',encoding='utf-8') as 文件:
        匹配=json.load(文件)
    匹配样本=[匹配[k] for k in np.linspace(0,len(匹配)-1,150,dtype=int)]
    for 项 in 匹配样本:
        名=项['规格']; i=代码.index(项['行业代码']); t=日期.index(项['信号日期'])
        n=元['规格'][名]['质量周期']; z={20:'二十',25:'二十五',60:'六十'}[n]
        特征名=[f'{n}/官方行业{z}交易日区间年化收益率',f'{n}/官方行业{z}交易日日收益率年化波动率','既有/'+元['规格'][名]['排名字段']]
        矩阵=[[float(输入[k][j,t]) for k in 特征名] for j in range(31)]
        if not np.isfinite(矩阵).all():
            assert 项['对照行业代码']==[]
            continue
        尺度=[np.quantile([r[k] for r in 矩阵],.75)-np.quantile([r[k] for r in 矩阵],.25) for k in range(3)]
        使用=[k for k in range(3) if 尺度[k]>0]
        候选=[]
        for j in range(31):
            if j==i or not 使用 or 输入[f'规格/{名}/原始'][j,t] or 输入['既有/官方行业二十五日对数价格回归斜率'][j,t]<=0:
                continue
            距离=[abs(矩阵[j][k]-矩阵[i][k])/尺度[k] for k in 使用]
            if max(距离)<=2:
                候选.append((sum(距离),代码[j]))
        候选=sorted(候选)[:5]
        assert 项['对照行业代码']==([c for d,c in 候选] if len(候选)>=3 else [])
    通过项.append('150个匹配事件通过独立候选池、距离限制、个数与代码决胜核对')
    # 共同上方EMA按已登记递推逐行业核对，确认缺失重置而不是补零。
    ema次数=0
    for i in range(31):
        前值=np.nan
        for x,y in zip(输入['既有/全成分研究共同上方已连续日数'][i],输入['既有/全成分研究五日均线共同上方已连续日数五日指数平滑趋势值'][i]):
            前值=np.nan if not np.isfinite(x) else (x if not np.isfinite(前值) else x/3+前值*2/3)
            np.testing.assert_allclose(前值,y,rtol=1e-10,atol=1e-10,equal_nan=True)
            ema次数+=1
    通过项.append(f'共同上方EMA逐日递推核对{ema次数}项通过，缺失未按零处理')
    结果={'通过':True,'通过项目':通过项,'数据库连接次数':0,'原始事件数':原始数,'标签明细数':len(表),'程序SHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (阶段_输出/'入场验证验收_V03.json').write_text(json.dumps(结果,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(结果,ensure_ascii=False),flush=True)


if __name__=='__main__':
    阶段_主程序()
