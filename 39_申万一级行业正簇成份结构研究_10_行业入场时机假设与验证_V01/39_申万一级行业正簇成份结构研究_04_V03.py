"""按已确认V03计算入场固定窗口质量、对照与日期区块不确定性。"""
from __future__ import annotations
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V03'
阶段_前缀 = '行业入场研究'
阶段_费用 = [0., .001]
阶段_期限 = [1, 3, 5, 10, 20]
阶段_候选 = ['质量启动候选', '排名转强候选']


def 阶段_标签(行情):
    结果 = {}
    行业数, 日数, _ = 行情.shape
    for h in 阶段_期限:
        长 = 日数 - h
        起点 = 行情[:, 1:长+1, 0]
        终点 = 行情[:, h:, 3]
        低 = np.lib.stride_tricks.sliding_window_view(行情[:, 1:, 2], h, axis=1).min(axis=2)
        高 = np.lib.stride_tricks.sliding_window_view(行情[:, 1:, 1], h, axis=1).max(axis=2)
        assert 起点.shape == 终点.shape == 低.shape
        for f in 阶段_费用:
            名值 = {'观察期价格收益率': 终点/起点-1,
                    '观察期扣费收益率': 终点*(1-f)/(起点*(1+f))-1,
                    '观察期最大不利幅度': np.maximum(0, 1-低/起点),
                    '观察期最大有利幅度': np.maximum(0, 高/起点-1)}
            列 = {}
            for 名, 值 in 名值.items():
                数组 = np.full((行业数, 日数), np.nan)
                数组[:, :长] = 值
                列[阶段_前缀 + 名] = 数组
            收益 = 列[阶段_前缀 + '观察期扣费收益率']
            个数 = np.isfinite(收益).sum(axis=0) - np.isfinite(收益)
            with np.errstate(invalid='ignore', divide='ignore'):
                对照 = (np.nansum(收益, axis=0) - 收益) / 个数
            对照[个数 < 20] = np.nan
            列[阶段_前缀 + '同日行业平均收益率'] = 对照
            列[阶段_前缀 + '相对同日行业收益差'] = 收益 - 对照
            结果[h, f] = 列
    return 结果


def 阶段_匹配(输入, 周期, 排名名, 原始, 行, 日):
    中文 = {20:'二十', 25:'二十五', 60:'六十'}[周期]
    特征 = np.stack([输入[f'{周期}/官方行业{中文}交易日区间年化收益率'][:, 日], 输入[f'{周期}/官方行业{中文}交易日日收益率年化波动率'][:, 日], 输入['既有/' + 排名名][:, 日]], axis=1)
    if not np.isfinite(特征).all():
        return [], [], []
    尺度 = np.quantile(特征, .75, axis=0) - np.quantile(特征, .25, axis=0)
    使用 = 尺度 > 0
    if not 使用.any():
        return [], [], []
    距离 = np.abs(特征[:, 使用] - 特征[行, 使用]) / 尺度[使用]
    可用 = (输入['既有/官方行业二十五日对数价格回归斜率'][:, 日] > 0) & ~原始[:, 日] & (距离 <= 2).all(axis=1)
    可用[行] = False
    可选 = np.flatnonzero(可用)
    # 输入行业索引不一定按代码排序，决胜代码由调用者预先提供。
    可选 = sorted(可选, key=lambda i: (float(距离[i].sum()), 阶段_代码[i]))[:5]
    if len(可选) < 3:
        return [], [], []
    return list(map(int, 可选)), [float(距离[i].sum()) for i in 可选], [[float(x) for x in 距离[i]] for i in 可选]


def 阶段_汇总(表, 身份):
    收益名 = 阶段_前缀 + '观察期扣费收益率'
    收益 = 表[收益名].dropna()
    def 均值(字段):
        return float(表[阶段_前缀 + 字段].mean()) if 表[阶段_前缀 + 字段].notna().any() else None
    行 = dict(身份)
    行.update({阶段_前缀+'有效事件数': int(len(收益)), '覆盖行业数': int(表.loc[收益.index, '行业代码'].nunique()), '覆盖年份数': int(表.loc[收益.index, '信号日期'].str[:4].nunique()), '有效匹配事件数': int(表[阶段_前缀+'相对匹配对照收益差'].notna().sum()), '不同信号日期数': int(表.loc[收益.index, '信号日期'].nunique())})
    for 名, 值 in [('正收益事件比例', float((收益>0).mean()) if len(收益) else None), ('平均扣费收益率', float(收益.mean()) if len(收益) else None), ('扣费收益率中位数', float(收益.median()) if len(收益) else None), ('扣费收益率下尾分位', float(收益.quantile(.05)) if len(收益) else None), ('平均盈利幅度', float(收益[收益>0].mean()) if (收益>0).any() else None), ('平均亏损幅度', float(-收益[收益<0].mean()) if (收益<0).any() else None), ('平均不利幅度', 均值('观察期最大不利幅度')), ('平均有利幅度', 均值('观察期最大有利幅度')), ('平均相对同日行业收益差', 均值('相对同日行业收益差')), ('平均相对匹配对照收益差', 均值('相对匹配对照收益差'))]:
        行[阶段_前缀+名] = 值
    按日 = 表.groupby('信号日期')[收益名].mean().dropna()
    行[阶段_前缀+'日期等权平均扣费收益率'] = float(按日.mean()) if len(按日) else None
    return 行


def 阶段_区块(表, 日期):
    结果 = []
    后续日期 = [d for d in 日期 if d >= '2018-01-01']
    for 名 in 阶段_候选:
        子 = 表[(表['规格'] == 名) & 表['主评价保留'] & 表['二十日观察完整'] & (表['信号日期'] >= '2018-01-01') & (表['观察期'] == 10) & (表['每边费用'] == .001)]
        for b in [20,40]:
            随机 = np.random.default_rng(39)
            抽样 = []
            for 年 in range(2018,2023):
                索引 = np.asarray([i for i,d in enumerate(后续日期) if d.startswith(str(年))])
                块数 = int(np.ceil(len(索引)/b))
                起点 = 随机.integers(0,len(索引)-b+1,size=(1000,块数))
                抽样.append(索引[(起点[:,:,None]+np.arange(b)).reshape(1000,-1)[:,:len(索引)]])
            抽样 = np.concatenate(抽样,axis=1)
            for 指标名, 字段, 是否胜率 in [('平均扣费收益率','观察期扣费收益率',False),('正收益事件比例','观察期扣费收益率',True),('平均相对匹配对照收益差','相对匹配对照收益差',False)]:
                数据列 = 子[['信号日期',阶段_前缀+字段]].dropna().copy()
                if 是否胜率:
                    数据列[阶段_前缀+字段] = (数据列[阶段_前缀+字段]>0).astype(float)
                合 = 数据列.groupby('信号日期')[阶段_前缀+字段].agg(['sum','count']).reindex(后续日期,fill_value=0)
                分母 = 合['count'].to_numpy()[抽样].sum(axis=1)
                分子 = 合['sum'].to_numpy()[抽样].sum(axis=1)
                样本 = 分子[分母>0]/分母[分母>0]
                界 = np.quantile(样本,[.025,.975]) if len(样本)>=900 else [None,None]
                结果.append({'规格':名,'指标':阶段_前缀+指标名,'区块交易日数':b,'重抽次数':1000,'有效重抽次数':len(样本),'行业入场研究统计区间下界':界[0],'行业入场研究统计区间上界':界[1]})
    return pd.DataFrame(结果)


def 阶段_主程序():
    global 阶段_代码
    观察路径 = 阶段_输出 / '遮蔽观察记录_V03.md'
    assert 观察路径.exists(), '必须先保存遮蔽观察判断'
    协议路径 = 阶段_目录 / '39_申万一级行业正簇成份结构研究_10_公式与验证协议_V03.md'
    assert '确认V03，按登记口径运行' in 协议路径.read_text(encoding='utf-8')
    指纹 = {'协议SHA256':hashlib.sha256(协议路径.read_bytes()).hexdigest(),'遮蔽观察记录SHA256':hashlib.sha256(观察路径.read_bytes()).hexdigest(),'程序SHA256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'特征程序SHA256':hashlib.sha256((阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py').read_bytes()).hexdigest()}
    (阶段_输出/'评价启动指纹_V03.json').write_text(json.dumps(指纹,ensure_ascii=False,indent=2),encoding='utf-8')
    模块 = runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_03_V03.py'))
    数据 = 模块['阶段_读取']()
    元 = json.loads((阶段_输出/'事件准备记录_V03.json').read_text(encoding='utf-8'))
    with np.load(阶段_输出/'入场特征与事件_V03.npz',allow_pickle=False) as 压缩:
        输入 = {名:压缩[名] for 名 in 压缩.files}
    日期 = 元['日期']
    阶段_代码 = [x['行业代码'] for x in 元['行业']]
    行情 = np.asarray([数据['数据'][c]['OHLC'] for c in 阶段_代码],float)
    assert np.isfinite(行情).all() and (行情>0).all()
    标签 = 阶段_标签(行情)
    事件, 匹配记录 = [], []
    for 规格名, 规格 in 元['规格'].items():
        原始 = 输入[f'规格/{规格名}/原始']
        保留 = 输入[f'规格/{规格名}/保留']
        周期 = 规格['质量周期']
        中文 = {20:'二十',25:'二十五',60:'六十'}[周期]
        for i,t in zip(*np.where(原始)):
            对照, 距离, 标准差 = 阶段_匹配(输入,周期,规格['排名字段'],原始,i,t)
            匹配记录.append({'规格':规格名,'行业代码':阶段_代码[i],'信号日期':日期[t],'对照行业代码':[阶段_代码[j] for j in 对照],'行业入场研究匹配距离':距离,'各特征标准化绝对距离':标准差})
            基础 = {'规格':规格名,'行业代码':阶段_代码[i],'行业名称':元['行业'][i]['行业名称'],'信号日期':日期[t],'行业索引':int(i),'日期索引':int(t),'主评价保留':bool(保留[i,t]),'二十日观察完整':bool(t+20<len(日期)),'行业入场研究相对位置类别':str(输入[f'规格/{规格名}/位置'][i,t]),'对照行业代码':'|'.join(阶段_代码[j] for j in 对照),'对照个数':len(对照)}
            for 名 in ['行业入场研究此前普通分位标签','行业入场研究质量分历史百分位位置','行业入场研究收益拟合同步改善条件','行业入场研究波动率下降条件']:
                基础[名] = float(输入[f'{周期}/{名}'][i,t])
            for 名 in ['行业入场研究动量急升标签','行业入场研究自身价格高位标签','行业入场研究共同上方有效标签','行业入场研究共同上方持续标签']:
                基础[名] = float(输入['既有/'+名][i,t])
            for 后缀 in ['区间收益率','区间年化收益率','对数价格回归拟合优度','日收益率年化波动率','风险调整趋势质量分数']:
                名 = '官方行业'+中文+'交易日'+后缀
                基础[名] = float(输入[f'{周期}/{名}'][i,t])
            for h in 阶段_期限:
                for f in 阶段_费用:
                    行 = {**基础,'观察期':h,'每边费用':f,'模拟入场日期':日期[t+1] if t+1<len(日期) else '', '评价终点日期':日期[t+h] if t+h<len(日期) else ''}
                    行.update({名:float(值[i,t]) for 名,值 in 标签[h,f].items()})
                    对照值 = 标签[h,f][阶段_前缀+'观察期扣费收益率'][对照,t]
                    对照均 = float(np.mean(对照值)) if len(对照)>=3 and np.isfinite(对照值).all() else np.nan
                    行[阶段_前缀+'匹配对照平均收益率'] = 对照均
                    行[阶段_前缀+'相对匹配对照收益差'] = 行[阶段_前缀+'观察期扣费收益率']-对照均
                    行[阶段_前缀+'观察期正收益标记'] = float(行[阶段_前缀+'观察期扣费收益率']>0) if np.isfinite(行[阶段_前缀+'观察期扣费收益率']) else np.nan
                    事件.append(行)
        print('固定窗口评价：'+规格名,flush=True)
    表 = pd.DataFrame(事件)
    表.to_csv(阶段_输出/'全部入场事件与评价_V03.csv.gz',index=False,encoding='utf-8-sig',compression='gzip')
    with gzip.open(阶段_输出/'匹配对照明细_V03.json.gz','wt',encoding='utf-8') as 文件:
        json.dump(匹配记录,文件,ensure_ascii=False,allow_nan=False)
    总表 = []
    for (规格名,h,f), 组 in 表.groupby(['规格','观察期','每边费用'],sort=False):
        分组 = [('全事件','全部',np.ones(len(组),bool))]
        for 类 in ['最前组','由弱转强','前半区延续','后半区','缺失']:
            分组.append(('相对位置',类,(组['行业入场研究相对位置类别']==类).to_numpy()))
        if 规格名 in ['质量分上四分位跨越',*阶段_候选]:
            for 字段 in ['行业入场研究此前普通分位标签','行业入场研究共同上方持续标签']:
                for 值 in [0,1]:
                    分组.append((字段,str(值),(组[字段]==值).to_numpy()))
                分组.append((字段,'缺失',组[字段].isna().to_numpy()))
            for a in [0,1]:
                for b in [0,1]:
                    分组.append(('组成量改善',f'收益拟合改善{a}_波动下降{b}',((组['行业入场研究收益拟合同步改善条件']==a)&(组['行业入场研究波动率下降条件']==b)).to_numpy()))
                    分组.append(('追晚诊断',f'动量急升{a}_价格高位{b}',((组['行业入场研究动量急升标签']==a)&(组['行业入场研究自身价格高位标签']==b)).to_numpy()))
        for 去重口径 in ['主评价去重','全部原始触发']:
            if 去重口径=='全部原始触发':
                分组本次 = 分组[:1]
            else:
                分组本次 = 分组
            for 组名,分类,掩码 in 分组本次:
                选 = 组.loc[掩码]
                if 去重口径=='主评价去重':
                    选 = 选[选['主评价保留']]
                for 样本口径 in ['二十日完整共同样本','各期限可用样本']:
                    if 样本口径=='各期限可用样本' and (组名!='全事件' or 去重口径!='主评价去重'):
                        continue
                    子 = 选[选['二十日观察完整']] if 样本口径=='二十日完整共同样本' else 选
                    区间 = [('2014—2017',子[(子['信号日期']<'2018-01-01')&(子['评价终点日期']<'2018-01-01')]),('2018—2022',子[子['信号日期']>='2018-01-01'])]
                    if 组名=='全事件' and 去重口径=='主评价去重':
                        区间 += [(str(年),子[子['信号日期'].str.startswith(str(年))]) for 年 in range(2014,2023)]
                    for 时间, 部分 in 区间:
                        总表.append(阶段_汇总(部分,{'规格':规格名,'观察期':h,'每边费用':f,'分层':组名,'分类':分类,'去重口径':去重口径,'样本口径':样本口径,'时间区间':时间}))
    pd.DataFrame(总表).to_csv(阶段_输出/'入场质量与分层汇总_V03.csv',index=False,encoding='utf-8-sig')
    行业汇总=[]
    for (规格名,代码),子 in 表[(表['规格'].isin(阶段_候选)) & 表['主评价保留'] & 表['二十日观察完整'] & (表['观察期']==10) & (表['每边费用']==.001)&(表['信号日期']>='2018-01-01')].groupby(['规格','行业代码']):
        行业汇总.append(阶段_汇总(子,{'规格':规格名,'行业代码':代码,'行业名称':子['行业名称'].iloc[0]}))
    pd.DataFrame(行业汇总).to_csv(阶段_输出/'主候选逐行业核对_V03.csv',index=False,encoding='utf-8-sig')
    阶段_区块(表,日期).to_csv(阶段_输出/'日期区块统计区间_V03.csv',index=False,encoding='utf-8-sig')
    核对 = {**指纹,'通过':True,'评价表行数':len(表),'原始触发数':len(匹配记录),'汇总表行数':len(总表),'数据库连接次数':0,'遮蔽图例数':len(元['遮蔽图例清单'])}
    (阶段_输出/'评价执行记录_V03.json').write_text(json.dumps(核对,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(核对,ensure_ascii=False),flush=True)


if __name__=='__main__':
    阶段_主程序()
