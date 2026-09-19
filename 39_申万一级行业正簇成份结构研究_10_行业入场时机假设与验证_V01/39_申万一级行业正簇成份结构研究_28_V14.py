"""统一3—6日排名速度与持续性，特征先于标签计算。"""
from pathlib import Path
import json
import runpy
import numpy as np
import pandas as pd

目录 = Path(__file__).resolve().parent
输出 = 目录/'排名持续性研究结果_V14'
协议 = 目录/'39_申万一级行业正簇成份结构研究_10_排名持续性指标与验证协议_V14.md'
工具 = runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_22_V12.py'))
准备 = runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
窗口集 = [3,4,5,6]
前缀 = '行业排名路径窗口'


def 阶段_指标(排名,n):
    日 = 工具['阶段_滞后'](排名)-排名
    d = np.stack([工具['阶段_滞后'](日,k) if k else 日 for k in range(n-1,-1,-1)],axis=-1)
    完整 = np.isfinite(d).all(axis=-1)
    净,路程,平方 = d.sum(axis=-1),abs(d).sum(axis=-1),(d*d).sum(axis=-1)
    with np.errstate(invalid='ignore',divide='ignore'):
        一致 = np.where(路程>0,净/路程,0.)
        均匀 = np.where(平方>0,路程**2/(n*平方),0.)
    特 = {前缀+'净改善名次':净,前缀+'绝对变化合计':路程,前缀+'变化平方合计':平方,
          前缀+'日均改善速度':净/n,前缀+'日均绝对变化':路程/n,
          前缀+'方向一致度':一致,前缀+'变化均匀度':均匀,前缀+'持续性分数':100*一致*均匀,
          前缀+'改善日数':(d>0).sum(axis=-1).astype(float),
          前缀+'退步日数':(d<0).sum(axis=-1).astype(float),
          前缀+'持平日数':(d==0).sum(axis=-1).astype(float)}
    for 值 in 特.values():
        值[~完整]=np.nan
    历史 = pd.DataFrame(abs(特[前缀+'日均改善速度']).T).shift(1).rolling(252,min_periods=200).quantile(.9).to_numpy().T
    特[前缀+'历史速度第九十百分位']=历史
    特[前缀+'历史高速条件']=np.where(np.isfinite(历史),((abs(净/n)>历史)&(abs(净)>0)).astype(float),np.nan)
    形态 = np.full(排名.shape,'总体退步或持平',dtype='<U16')
    形态[(净>0)&(特[前缀+'退步日数']>0)]='夹回落改善'
    形态[(净>0)&(特[前缀+'退步日数']==0)&(特[前缀+'持平日数']>0)]='夹持平改善'
    形态[特[前缀+'改善日数']==n]='逐日改善'
    形态[~完整]='缺失'
    特['路径形态']=形态
    return 特


def 阶段_运行():
    输出.mkdir(exist_ok=True)
    冻结=json.loads((目录/'三日排名研究冻结存档_V13/冻结文件清单_V13.json').read_text(encoding='utf-8'))
    for 名,项 in 冻结['V13文件'].items():
        assert 工具['阶段_哈希'](目录/名)==项['SHA256']
    with np.load(目录/'排名路径研究结果_V12/排名路径特征与事件_V12.npz') as 文件:
        排名=文件['排名']; 原始=文件['原始/冻结V09']; 原保留=文件['保留/冻结V09']
    元=json.loads((目录/'排名路径研究结果_V12/研究启动记录_V12.json').read_text(encoding='utf-8'))
    assert 工具['阶段_指纹']()==元['冻结文件指纹']
    特征={}
    核对数=0
    for n in 窗口集:
        特=阶段_指标(排名,n)
        for 名,值 in 特.items():
            特征[f'{n}/{名}']=值
        for 截止 in [300,1000,len(元['日期'])-30]:
            截=阶段_指标(排名[:,:截止],n)
            for 名,值 in 截.items():
                np.testing.assert_equal(值,特[名][:,:截止])
        for i in range(排名.shape[0]):
            for t in range(n,排名.shape[1]):
                r=排名[i,t-n:t+1]
                if not np.isfinite(r).all():
                    continue
                d=[float(r[k]-r[k+1]) for k in range(n)]
                D,A,Q=sum(d),sum(abs(x) for x in d),sum(x*x for x in d)
                p=100*D*A/(n*Q) if Q else 0.
                assert abs(p-特[前缀+'持续性分数'][i,t])<1e-10
                核对数+=1
    分数=np.stack([特征[f'{n}/{前缀}持续性分数'] for n in 窗口集])
    特征['行业排名路径跨窗持续性中位数']=np.median(分数,axis=0)
    候选={'冻结V09':原始,
          'V09三日连续改善':原始&(特征[f'3/{前缀}改善日数']==3),
          'V09跨窗持续改善':原始&(特征['行业排名路径跨窗持续性中位数']>=50)}
    for 名,值 in 候选.items():
        特征['原始/'+名]=值
        特征['保留/'+名]=准备['阶段_去重'](值)
        assert np.all(~值|原始)
    np.testing.assert_equal(特征['保留/冻结V09'],原保留)
    # 全持平、缺失、符号反转、尺度不变、单日集中与等幅连续的边界。
    示例=[]
    for n in 窗口集:
        场景={'每天等幅改善':[2]*n,'一次猛跳后续持平':[2*n]+[0]*(n-1),
              '夹一天持平':[0 if k==n//2 else 2 for k in range(n)],
              '夹一次小回落':[-1 if k==n//2 else 2 for k in range(n)],
              '反复拉锯':[5 if k%2==0 else -4 for k in range(n)],
              '等幅猛烈退步':[-3]*n,'完全持平':[0]*n}
        for 名,d in 场景.items():
            r=np.r_[4 if '退步' in 名 else 28,(4 if '退步' in 名 else 28)-np.cumsum(d)]
            v=阶段_指标(r[None,:].astype(float),n)
            p=v[前缀+'持续性分数'][0,-1]
            if 名=='每天等幅改善': assert abs(p-100)<1e-10
            if 名=='一次猛跳后续持平': assert abs(p-100/n)<1e-10
            if 名=='等幅猛烈退步': assert abs(p+100)<1e-10
            if 名=='完全持平': assert p==0
            rev=阶段_指标((-r)[None,:].astype(float),n)
            scale=阶段_指标((r*2)[None,:].astype(float),n)
            assert abs(p+rev[前缀+'持续性分数'][0,-1])<1e-10
            assert abs(p-scale[前缀+'持续性分数'][0,-1])<1e-10
            缺=r[None,:].astype(float);缺[0,1]=np.nan
            assert np.isnan(阶段_指标(缺,n)[前缀+'持续性分数'][0,-1])
            示例.append({'窗口':n,'形态':名,'排名路径':' → '.join(str(int(x)) for x in r),
                         '日均改善速度':v[前缀+'日均改善速度'][0,-1],'持续性分数':p,
                         '升':int(v[前缀+'改善日数'][0,-1]),'平':int(v[前缀+'持平日数'][0,-1]),'降':int(v[前缀+'退步日数'][0,-1])})
    pd.DataFrame(示例).to_csv(输出/'指标人工示例_V14.csv',index=False,encoding='utf-8-sig')
    np.savez_compressed(输出/'持续性特征与事件_V14.npz',**特征)
    记录={'日期':元['日期'],'行业':元['行业'],'协议SHA256':工具['阶段_哈希'](协议),
          '冻结V13文件指纹':冻结['V13文件'],'V09及基线指纹':工具['阶段_指纹'](),
          '窗口':窗口集,'独立逐日核对数':核对数,'未来截断核对':True,'公式边界核对':True,
          '候选数':{名:{'原始':int(值.sum()),'去重':int(特征['保留/'+名].sum())} for 名,值 in 候选.items()}}
    (输出/'特征与候选登记_V14.json').write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in 记录.items() if k in ['独立逐日核对数','候选数']},ensure_ascii=False))


if __name__=='__main__':
    阶段_运行()
