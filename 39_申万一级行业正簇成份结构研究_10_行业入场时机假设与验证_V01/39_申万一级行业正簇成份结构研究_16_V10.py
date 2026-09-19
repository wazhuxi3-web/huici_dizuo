"""V10第三个经济假设：不支付高于信号收盘的次日买入价格。"""
from pathlib import Path
import runpy
import json
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'经济机制探索结果_V10'


def 阶段_限价标签(行情,费用=.001):
    收=行情[:,:,3];次开=np.full_like(收,np.nan);次低=np.full_like(收,np.nan)
    次开[:,:-1]=行情[:,1:,0];次低[:,:-1]=行情[:,1:,2]
    触及=(次开<=收)|((次开>收)&(次低<=收))
    买价=np.where(次开<=收,次开,np.where((次开>收)&(次低<=收),收,np.nan))
    标签={}
    for h in [1,3,5,10,20]:
        n=行情.shape[1]-h
        收益=np.full_like(收,np.nan);不利=np.full_like(收,np.nan);有利=np.full_like(收,np.nan)
        收益[:,:n]=行情[:,h:,3]*(1-费用)/(买价[:,:n]*(1+费用))-1
        低=np.lib.stride_tricks.sliding_window_view(行情[:,1:,2],h,axis=1).min(axis=2)
        高=np.lib.stride_tricks.sliding_window_view(行情[:,1:,1],h,axis=1).max(axis=2)
        不利[:,:n]=np.maximum(0,1-低/买价[:,:n]);有利[:,:n]=np.maximum(0,高/买价[:,:n]-1)
        标签[h]={'收益':收益,'不利':不利,'有利':有利}
    return 触及,买价,标签


def 阶段_运行():
    模块=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_15_V10.py'))
    元,x,选择,准备,原标签,区间=模块['阶段_载入']()
    触及,买价,标签=阶段_限价标签(x['OHLC'])
    基线=x['基线保留'];新保留=准备['阶段_去重'](x['基线原始']&触及)
    收益=原标签['行业入场研究观察期扣费收益率']
    原={'收益':收益,'不利':原标签['行业入场研究观察期最大不利幅度'],'有利':原标签['行业入场研究观察期最大有利幅度']}
    样本={'冻结V07':(基线,原),'固定原清单限价成交':(基线&触及,标签[10]),
        '限价成交后重新去重':(新保留,标签[10]),'诊断/成交事件仍按旧开盘买':(基线&触及,原),
        '诊断/未成交事件按旧开盘买':(基线&~触及,原)}
    汇总=[]
    for 区,时间 in 区间.items():
        for 名,(信号,值) in 样本.items():
            汇总.append({'经济假设':'不追隔夜溢价','区间':区,'样本':名,
                **选择['阶段_汇总'](值['收益'],值['不利'],值['有利'],信号,时间)})
    表=pd.DataFrame(汇总);判据=[]
    for 区 in 区间:
        b=表[(表['区间']==区)&(表['样本']=='冻结V07')].iloc[0]
        for 名 in ['固定原清单限价成交','限价成交后重新去重']:
            a=表[(表['区间']==区)&(表['样本']==名)].iloc[0]
            判据.append({'区间':区,'样本':名,'半数事件':bool(a['事件数']>=.5*b['事件数']),
                     '二十行业':bool(a['覆盖行业数']>=20),'胜率不降':bool(a['胜率']>=b['胜率']),
                     '均值改善':bool(a['平均净收益']>b['平均净收益'])})
    通过=all(all(r[k] for k in ['半数事件','二十行业','胜率不降','均值改善']) for r in 判据)
    记录={'经济假设':'不追隔夜溢价','允许锁定新时间验证':通过,'逐项':判据}
    表.to_csv(阶段_输出/'不追隔夜溢价_诊断_V10.csv',index=False,encoding='utf-8-sig')
    (阶段_输出/'不追隔夜溢价_判定_V10.json').write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    np.savez_compressed(阶段_输出/'不追隔夜溢价_特征_V10.npz',行业入场机制次日最高模拟买入价=x['OHLC'][:,:,3],
                行业入场机制次日限价触及条件=触及,行业入场机制次日限价模拟成交价=买价,修正保留=新保留)
    print(json.dumps(记录,ensure_ascii=False,indent=2));print(表.to_string(index=False))


if __name__=='__main__':阶段_运行()
