"""V09锁定后的最终检验；只评价已锁定候选，绝不重新挑选。"""
from pathlib import Path
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场优化探索结果_V09'


def 阶段_日期区块(收益, 基线, 候选, 掩码, 日期):
    结果 = []
    # 同期31行业先按日期汇总；两组使用完全相同的日历块。
    索引 = np.flatnonzero(掩码)
    汇总 = []
    for 信号 in [基线, 候选]:
        有效 = 信号 & np.isfinite(收益)
        汇总.append((有效.sum(axis=0), np.where(有效, 收益, 0).sum(axis=0),
                     (有效 & (收益 > 0)).sum(axis=0)))
    for 块长 in [20, 40]:
        随机 = np.random.default_rng(39)
        抽样 = []
        for 年 in sorted(set(日期[索引].astype('U4'))):
            日 = 索引[np.char.startswith(日期[索引], 年)]
            if not len(日):
                continue
            b = min(块长, len(日))
            起点 = 随机.integers(0, len(日)-b+1, size=(2000, int(np.ceil(len(日)/b))))
            抽样.append(日[(起点[:, :, None]+np.arange(b)).reshape(2000, -1)[:, :len(日)]])
        抽样 = np.concatenate(抽样, axis=1)
        均值 = []; 胜率 = []
        for 数, 合, 赢 in 汇总:
            分母 = 数[抽样].sum(axis=1)
            with np.errstate(divide='ignore', invalid='ignore'):
                均值.append(合[抽样].sum(axis=1)/分母)
                胜率.append(赢[抽样].sum(axis=1)/分母)
        for 名, 值 in [('候选胜率', 胜率[1]), ('候选平均净收益', 均值[1]),
                       ('相对V07平均净收益差', 均值[1]-均值[0]), ('相对V07胜率差', 胜率[1]-胜率[0])]:
            值 = 值[np.isfinite(值)]
            下, 上 = np.quantile(值, [.025, .975]) if len(值) else [np.nan, np.nan]
            结果.append({'指标': 名, '块长': 块长, '有效重抽数': len(值), '下界': 下, '上界': 上})
    return 结果


def 阶段_最终检验():
    锁定 = json.loads((阶段_输出/'候选锁定_V09.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((阶段_输出/'探索输入特征_V09.npz').read_bytes()).hexdigest() == 锁定['输入SHA256']
    assert hashlib.sha256((阶段_目录/'39_申万一级行业正簇成份结构研究_10_公式与验证协议_V09.md').read_bytes()).hexdigest() == 锁定['协议SHA256']
    元 = json.loads((阶段_输出/'输入登记_V09.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((阶段_目录/'入场验证结果_V07b/冻结入场清单_V07.csv').read_bytes()).hexdigest() == 元['V07清单文件SHA256']
    日期 = np.asarray(元['日期']); 行业 = 元['行业']
    with np.load(阶段_输出/'探索输入特征_V09.npz') as f:
        x = {k:f[k] for k in f.files}
    with np.load(阶段_输出/'候选信号集合_V09.npz') as f:
        信号 = {k:f[k] for k in f.files}
    选择 = runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_12_V09.py'))
    评价 = runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    标签函数 = 评价['阶段_标签']
    标签函数.__globals__['阶段_费用'] = [.001, .002]
    标签 = 标签函数(x['OHLC'])
    完整 = np.arange(len(日期))+20 < len(日期)
    区间 = {'主评价2018至2022':(日期 >= '2018-01-01') & 完整,
          '最后留出2021至2022':(日期 >= '2021-01-01') & 完整,
          '全期2014至2022':完整}
    名单 = ['冻结V07'] + ([锁定['首选']] if 锁定['首选'] else [])
    统计 = []; 明细 = []
    for 名 in 名单:
        保留 = 信号['保留/'+名]
        for (h, f), 项 in 标签.items():
            收益 = 项['行业入场研究观察期扣费收益率']
            for 区, 掩码 in 区间.items():
                行 = 选择['阶段_汇总'](收益, 项['行业入场研究观察期最大不利幅度'],
                         项['行业入场研究观察期最大有利幅度'], 保留, 掩码)
                有效 = 保留 & 掩码[None, :] & np.isfinite(收益)
                行['平均相对同日行业收益差'] = float(项['行业入场研究相对同日行业收益差'][有效].mean()) if 有效.any() else np.nan
                统计.append({'候选':名, '区间':区, '观察期':h, '每边费用':f, **行})
            for i, t in zip(*np.where(保留 & 完整[None, :])):
                明细.append({'候选':名, '行业代码':行业[i]['行业代码'], '行业名称':行业[i]['行业名称'],
                             '信号日期':日期[t], '买入日期':日期[t+1], '评价日期':日期[t+h],
                             '行业索引':int(i), '日期索引':int(t), '观察期':h, '每边费用':f,
                             '买入开盘':float(x['OHLC'][i,t+1,0]),
                             '二十日去重原V07保留':bool(x['基线保留'][i,t]),
                             **{k:float(v[i,t]) for k,v in 项.items()}})
    表 = pd.DataFrame(统计); 事件 = pd.DataFrame(明细)
    表.to_csv(阶段_输出/'锁定候选最终比较_V09.csv', index=False, encoding='utf-8-sig')
    事件.to_csv(阶段_输出/'锁定候选入场评价_V09.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')
    def 取(名, 区):
        return 表[(表['候选']==名)&(表['区间']==区)&(表['观察期']==10)&(表['每边费用']==.001)].iloc[0]
    判据 = {'验证选择门槛':锁定['验证门槛通过']}
    区块 = []; 稳健 = []; 年表 = []; 行业表 = []; 集合表 = []
    if 锁定['首选']:
        名 = 锁定['首选']; c = 取(名,'主评价2018至2022'); b = 取('冻结V07','主评价2018至2022')
        v = 取(名,'最后留出2021至2022'); vb = 取('冻结V07','最后留出2021至2022')
        判据.update({'主评价胜率至少60%':bool(c['胜率']>=.6), '主评价均值改善':bool(c['平均净收益']>b['平均净收益']),
                   '主评价至少80笔':bool(c['事件数']>=80), '主评价至少20行业':bool(c['覆盖行业数']>=20),
                   '主评价平均不利不超原110%':bool(c['平均不利幅度']<=1.1*b['平均不利幅度']),
                   '最后留出至少30笔':bool(v['事件数']>=30), '最后留出胜率至少60%':bool(v['胜率']>=.6),
                   '最后留出均值改善':bool(v['平均净收益']>vb['平均净收益']),
                   '最后留出中位数不降':bool(v['中位净收益']>=vb['中位净收益'])})
        收益 = 标签[10,.001]['行业入场研究观察期扣费收益率']
        for 区 in ['主评价2018至2022','最后留出2021至2022']:
            区块 += [{'区间':区, **r} for r in 阶段_日期区块(收益, 信号['保留/冻结V07'], 信号['保留/'+名], 区间[区], 日期)]
        for 策略 in 名单:
            子 = 事件[(事件['候选']==策略)&(事件['观察期']==10)&(事件['每边费用']==.001)&(事件['信号日期']>='2018-01-01')].copy()
            子['年份'] = 子['信号日期'].str[:4]
            收益列 = '行业入场研究观察期扣费收益率'
            def 简述(样本):
                a = 样本[收益列]
                return {'事件数':len(a),'胜率':float((a>0).mean()),'平均净收益':float(a.mean()),'中位净收益':float(a.median())}
            for 字段, 输出 in [('年份',年表),('行业名称',行业表)]:
                for 组, 样本 in 子.groupby(字段): 输出.append({'候选':策略,字段:组,**简述(样本)})
            稳健.append({'候选':策略,'处理':'删除最大盈利单笔', **简述(子.drop(index=子[收益列].idxmax()))})
            for 字段 in ['年份','行业名称']:
                最好 = 子.groupby(字段)[收益列].sum().idxmax()
                稳健.append({'候选':策略,'处理':'删除盈利贡献最高'+字段,'删除对象':最好,**简述(子[子[字段]!=最好])})
        # 筛选后独立去重会释放旧去重未保留的事件，单独披露。
        主 = 区间['主评价2018至2022'][None,:]
        原 = 信号['保留/冻结V07']; 新 = 信号['保留/'+名]
        for 类, 掩码 in [('两者共同',原&新),('原V07被移除',原&~新),('候选新增去重释放',新&~原)]:
            值 = 收益[掩码&主]
            集合表.append({'类别':类,'事件数':len(值),'胜率':float((值>0).mean()) if len(值) else None,
                         '平均净收益':float(值.mean()) if len(值) else None})
    for 文件, 数据 in [('日期区块不确定性',区块),('集中度稳健性',稳健),('逐年比较',年表),('逐行业比较',行业表),('去重集合差异',集合表)]:
        pd.DataFrame(数据).to_csv(阶段_输出/(文件+'_V09.csv'), index=False, encoding='utf-8-sig')
    结论 = {'首选':锁定['首选'],'晋级':bool(锁定['首选'] and all(判据.values())), '逐项判据':判据,
           '停止原因':'完成预登记单机制、有限组合、锁定最终检验；不根据留出结果再改选',
           'V07冻结清单未改变':True, '数据库写入次数':0,
           '锁定文件SHA256':hashlib.sha256((阶段_输出/'候选锁定_V09.json').read_bytes()).hexdigest()}
    (阶段_输出/'最终判定_V09.json').write_text(json.dumps(结论,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(结论,ensure_ascii=False,indent=2))
    print(表[(表['观察期']==10)&(表['每边费用']==.001)].to_string(index=False))


if __name__ == '__main__':
    阶段_最终检验()
