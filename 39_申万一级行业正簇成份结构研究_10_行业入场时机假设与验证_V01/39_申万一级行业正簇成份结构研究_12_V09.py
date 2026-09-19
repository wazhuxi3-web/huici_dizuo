"""V09有限假设选择；不读取本轮2021—2022留出效果。"""
from pathlib import Path
import hashlib
import itertools
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场优化探索结果_V09'


def 阶段_威尔逊(胜率, n):
    if not n:
        return np.nan
    z = 1.959963984540054
    return (胜率 + z*z/(2*n) - z*np.sqrt(胜率*(1-胜率)/n+z*z/(4*n*n)))/(1+z*z/n)


def 阶段_汇总(收益, 不利, 有利, 保留, 区间):
    行, 日 = np.where(保留 & 区间[None, :] & np.isfinite(收益))
    值 = 收益[行, 日]
    n = len(值)
    return {'事件数': n, '覆盖行业数': len(set(行)), '信号日期数': len(set(日)),
            '胜率': float((值 > 0).mean()) if n else np.nan,
            '胜率Wilson下界': float(阶段_威尔逊((值 > 0).mean(), n)) if n else np.nan,
            '平均净收益': float(值.mean()) if n else np.nan,
            '中位净收益': float(np.median(值)) if n else np.nan,
            '收益第五百分位': float(np.quantile(值, .05)) if n else np.nan,
            '平均不利幅度': float(不利[行, 日].mean()) if n else np.nan,
            '平均有利幅度': float(有利[行, 日].mean()) if n else np.nan,
            '日期等权净收益': float(pd.Series(值, index=日).groupby(level=0).mean().mean()) if n else np.nan}


def 阶段_候选定义(x):
    名单 = {}
    def 加(名, 族, 合格, 有效):
        名单[名] = {'族': 族, '条件': 合格 & 有效, '有效': 有效, '组成': [名]}
    def 正(名, 族, 字段):
        a=x[字段]; 加(名,族,a>0,np.isfinite(a))
    正('净流持续流入','资金','行业入场探索五日加权净流入合计')
    正('大额资金支持','资金','行业入场探索五日大额加权净流入合计')
    a=x['行业入场探索五日大额加权净流入合计']; b=x['行业入场探索五日小额加权净流入合计']
    加('大小额分歧','资金',(a>0)&(b<0),np.isfinite(a)&np.isfinite(b))
    for 中文 in ['五','二十','六十']:
        a=x[f'行业入场探索{中文}日原始价格乖离率']; b=x[f'行业入场探索{中文}日原始价格乖离率历史第七十五百分位值']
        加(中文+'日不追高','乖离',a<=b,np.isfinite(a)&np.isfinite(b))
    a=x['官方行业二十交易日有方向实体异常值']
    加('避开大阳实体','实体波幅',a<=1,np.isfinite(a))
    加('温和阳线确认','实体波幅',(a>0)&(a<=1),np.isfinite(a))
    a=x['官方行业二十交易日波动率比率']; b=x['行业入场探索前五日平均波幅比率']
    加('避开剧烈波动','实体波幅',a<=1.5,np.isfinite(a))
    加('收缩后扩张','实体波幅',(b<1)&(a>b)&(a<=1.5),np.isfinite(a)&np.isfinite(b))
    for 名,字段 in [('市场上涨多数','行业入场探索市场二十日上涨行业比例'),('市场中期多数','行业入场探索市场站上价格六十日指数均线比例')]:
        a=x[字段];加(名,'市场',a>.5,np.isfinite(a))
    正('动量水平转正','自身趋势','动量原始水平')
    正('质量开始改善','自身趋势','行业入场探索二十四日质量分单日变化')
    a=x['OHLC'][:,:,3];b=x['行业入场探索前二十日最高收盘价']
    加('价格箱体突破','自身趋势',a>b,np.isfinite(a)&np.isfinite(b))
    assert len(名单)==15
    return 名单


def 阶段_选择():
    锁定文件 = 阶段_输出 / '候选锁定_V09.json'
    if 锁定文件.exists():
        raise RuntimeError('已锁定候选，禁止再次调参选择。')
    with np.load(阶段_输出/'探索输入特征_V09.npz') as f:
        x={k:f[k] for k in f.files}
    元=json.loads((阶段_输出/'输入登记_V09.json').read_text(encoding='utf-8'))
    日期=np.asarray(元['日期'])
    准备=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    标签=评价['阶段_标签'](x['OHLC'])[10,.001]
    收益=标签['行业入场研究观察期扣费收益率'];不利=标签['行业入场研究观察期最大不利幅度'];有利=标签['行业入场研究观察期最大有利幅度']
    终点=np.full(len(日期),'9999-99-99',dtype='<U10');终点[:-20]=日期[20:]
    区间={'探索2014至2018':(日期<'2019-01-01')&(终点<'2019-01-01'),
          '验证2019至2020':(日期>='2019-01-01')&(日期<'2021-01-01')&(终点<'2021-01-01')}
    名单=阶段_候选定义(x)
    原始=x['基线原始'];基线=x['基线保留']
    保留={'冻结V07':基线};信号={'冻结V07':原始}
    基线统计={区:阶段_汇总(收益,不利,有利,基线,掩码) for 区,掩码 in 区间.items()}
    统计=[];覆盖=[]
    for 区,行 in 基线统计.items():统计.append({'候选':'冻结V07','区间':区,**行})
    def 检验(名,项):
        信号[名]=原始&项['条件'];保留[名]=准备['阶段_去重'](信号[名])
        for 区,掩码 in 区间.items():
            统计.append({'候选':名,'区间':区,**阶段_汇总(收益,不利,有利,保留[名],掩码)})
            # 同覆盖基线衡量缺失本身和筛选效果，保持先过滤后去重。
            同覆盖=准备['阶段_去重'](原始&项['有效'])
            覆盖.append({'候选':名,'区间':区,'基线原始事件':int((原始&掩码).sum()),
                       '指标有效原始事件':int((原始&项['有效']&掩码).sum()),
                       **阶段_汇总(收益,不利,有利,同覆盖,掩码)})
    for 名,项 in 名单.items():检验(名,项)
    表=pd.DataFrame(统计)
    探索=表[表['区间'].eq('探索2014至2018')&~表['候选'].eq('冻结V07')]
    b=基线统计['探索2014至2018']
    可组合=探索[(探索['事件数']>=max(60,.45*b['事件数']))&(探索['覆盖行业数']>=20)&(探索['胜率']>=b['胜率'])&(探索['平均净收益']>b['平均净收益'])]
    前四=可组合.sort_values(['胜率Wilson下界','平均净收益','事件数','候选'],ascending=[False,False,False,True]).head(4)['候选'].tolist()
    组合清单=[]
    for 左,右 in itertools.combinations(前四,2):
        if 名单[左]['族']==名单[右]['族']:continue
        名=左+'＋'+右
        名单[名]={'族':'双机制','条件':名单[左]['条件']&名单[右]['条件'],
                  '有效':名单[左]['有效']&名单[右]['有效'],'组成':[左,右]}
        组合清单.append(名);检验(名,名单[名])
    assert len(组合清单)<=6
    表=pd.DataFrame(统计)
    表.to_csv(阶段_输出/'探索与验证选择表_V09.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(覆盖).to_csv(阶段_输出/'同覆盖基线比较_V09.csv',index=False,encoding='utf-8-sig')
    合格=[];备用=[]
    for 名 in 名单:
        a=表[表['候选'].eq(名)&表['区间'].eq('探索2014至2018')].iloc[0]
        v=表[表['候选'].eq(名)&表['区间'].eq('验证2019至2020')].iloc[0]
        if a['事件数']<max(60,.45*b['事件数']) or a['覆盖行业数']<20 or not a['平均净收益']>0:continue
        排序键=(-v['胜率Wilson下界'],-v['平均净收益'],-a['胜率Wilson下界'],len(名单[名]['组成']),名)
        if v['事件数']>=20:备用.append((排序键,名))
        if v['事件数']>=max(25,.45*基线统计['验证2019至2020']['事件数']) and v['胜率']>=.55 and v['平均净收益']>0 and v['平均净收益']>=基线统计['验证2019至2020']['平均净收益']:
            合格.append((排序键,名))
    候选=min(合格 or 备用)[1] if (合格 or 备用) else None
    登记={'阶段':'本轮候选已锁定；随后仅一次留出检验', '首选':候选,
          '验证门槛通过':bool(合格),'单项数':15,'双项数':len(组合清单),'组合':组合清单,'组合入围单项':前四,
          '候选组成':名单[候选]['组成'] if 候选 else [],
          '候选规则族':{名:项['族'] for 名,项 in 名单.items()},
          '协议SHA256':元['协议SHA256'],'输入SHA256':hashlib.sha256((阶段_输出/'探索输入特征_V09.npz').read_bytes()).hexdigest(),
          '最后留出年份':[2021,2022],'最后留出效果已读取':False}
    np.savez_compressed(阶段_输出/'候选信号集合_V09.npz',**{'保留/'+名:值 for 名,值 in 保留.items()},**{'原始/'+名:值 for 名,值 in 信号.items()})
    锁定文件.write_text(json.dumps(登记,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(登记,ensure_ascii=False),flush=True)
    print(表.to_string(index=False),flush=True)


if __name__=='__main__':阶段_选择()
