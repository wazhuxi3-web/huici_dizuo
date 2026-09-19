"""V11最终概率结论：5日或10日任一60%，不要求每个年份成立。"""
from pathlib import Path
import json
import hashlib
import runpy
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'资金价格响应探索结果_V11'


def 阶段_运行():
    表=pd.read_csv(阶段_输出/'五日或十日概率同口径比较_V11.csv')
    表=表[(表['口径']=='重新去重')&(表['区间']=='原主评价2018至2022')&表['观察期'].isin([5,10])&(表['每边费用']==.001)]
    两日=pd.read_csv(阶段_输出/'两日进入窗口概率比较_V11.csv')
    两日=两日[(两日['经济假设']=='两日进入窗口')&(两日['区间']=='原主评价2018至2022')&两日['观察期'].isin([5,10])&(两日['每边费用']==.001)].copy()
    两日['口径']='重新去重'
    合=pd.concat([表,两日],ignore_index=True)
    合.to_csv(阶段_输出/'最终六个经济假设比较_V11.csv',index=False,encoding='utf-8-sig')
    assert not (合[合['经济假设']!='冻结V07']['胜率']>=.6).any()
    方法=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_15_V10.py'))
    元,x,选择,准备,标签,旧区间=方法['阶段_载入']()
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    标签=评价['阶段_标签'](x['OHLC'])[5,.001]
    with np.load(阶段_输出/'资金价格响应特征_V11.npz') as f:
        新=f['候选保留'];分类=f['行业入场机制五日资金价格响应状态'];价格收益=f['行业入场机制最近五日价格收益']
    for i,t in zip(*np.where(x['基线原始'])):
        assert np.isclose(价格收益[i,t],x['OHLC'][i,t,3]/x['OHLC'][i,t-5,3]-1)
        五日=x['资金/净流入净额'][i,t-4:t+1]
        if np.isfinite(五日).all():
            assert np.isclose(五日.sum(),x['行业入场探索五日加权净流入合计'][i,t])
        if 分类[i,t]=='流出上涨':assert 五日.sum()<0 and 价格收益[i,t]>0
    日期=np.asarray(元['日期']);时间=(日期>='2018-01-01')&(np.arange(len(日期))+20<len(日期))
    同覆盖=x['基线保留']&np.isfinite(x['行业入场探索五日加权净流入合计'])&np.isfinite(价格收益)
    对照=选择['阶段_汇总'](标签['行业入场研究观察期扣费收益率'],标签['行业入场研究观察期最大不利幅度'],标签['行业入场研究观察期最大有利幅度'],同覆盖,时间)
    bootstrap=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_13_V09.py'))['阶段_日期区块']
    区块=[]
    for 名,b in [('原V07',x['基线保留']),('同资金覆盖V07',同覆盖)]:
        区块 += [{'对照':名,**r} for r in bootstrap(标签['行业入场研究观察期扣费收益率'],b,新,时间,日期)]
    pd.DataFrame(区块).to_csv(阶段_输出/'资金承接五日概率区间_V11.csv',index=False,encoding='utf-8-sig')
    冻结=阶段_目录/'入场验证结果_V07b/冻结入场清单_V07.csv'
    assert hashlib.sha256(冻结.read_bytes()).hexdigest()==元['V07清单文件SHA256']
    决策={'当前正式推荐':'保持冻结V07','本轮60%目标达成':False,
          '目标定义':'5日或10日扣费正收益比例任一达到60%，按同期限评价收益与风险',
          '概率判断':'不要求每筆或每年成立；资金承接有5日改善线索，但未达60%且主评价仅53笔',
          '最值得继续验证的经济机制':'资金记录为净流出时，价格仍能维持上涨的短期承接能力',
          '该机制同资金覆盖原V07五日对照':对照,
          '正式底座是否变更':False,'冻结V07清单未改':True,'数据库写入次数':0,
          '新时间验证2023至2025候选收益是否读取':False,
          '已完成经济机制数':6,'停止原因':'有限经济机制探索和概率核验完成；不将未达标机制包装成升级',
          '协议SHA256':hashlib.sha256((阶段_目录/'39_申万一级行业正簇成份结构研究_10_经济假设与验证协议_V11.md').read_bytes()).hexdigest()}
    (阶段_输出/'最终概率结论与核验_V11.json').write_text(json.dumps(决策,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(决策,ensure_ascii=False,indent=2));print(pd.DataFrame(区块).to_string(index=False))


if __name__=='__main__':阶段_运行()
