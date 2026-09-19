"""对联合分组的持续性方向作合并描述和区块不确定性复核。"""
from pathlib import Path
import runpy,json
import numpy as np
import pandas as pd
目录=Path(__file__).resolve().parent
输出=目录/'买点路径收益联合研究_V15'
工具=runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_23_V12.py'))
元=json.loads((目录/'排名路径研究结果_V12/研究启动记录_V12.json').read_text(encoding='utf-8'))
表=pd.read_csv(输出/'V09全部买点指标与收益_V15.csv.gz')
表=表[表['二十日观察完整'].astype(bool)]
P='行业排名路径窗口持续性分数';R='行业入场研究观察期扣费收益率'
区块=[];敏感=[]
for 段 in ['全期','主区间2018—2022']:
    子=表 if 段=='全期' else 表[表['信号日期']>='2018-01-01']
    日期=np.asarray(元['日期']);日期=日期[日期>=('2018-01-01' if 段.startswith('主') else '2014-01-01')]
    for (n,h),行 in 子[子['观察期'].isin([5,10])].groupby(['窗口','观察期']):
        a=行[行[P]>=50];b=行[(行[P]>0)&(行[P]<50)]
        区块.extend([dict(窗口=n,观察期=h,**r) for r in 工具['阶段_区块比较'](a,b,日期,'持续减正向低持续（合并速度组）',段)])
        for 名 in ['原样','删除持续组最大盈利',*['删除年份:'+y for y in 行['信号日期'].str[:4].unique()],*['删除行业:'+c for c in 行['行业代码'].unique()]]:
            aa,bb=a,b
            if 名=='删除持续组最大盈利':aa=a.drop(a[R].idxmax())
            if 名.startswith('删除年份:'):
                y=名.split(':')[1];aa=a[~a['信号日期'].str.startswith(y)];bb=b[~b['信号日期'].str.startswith(y)]
            if 名.startswith('删除行业:'):
                c=名.split(':')[1];aa=a[a['行业代码']!=c];bb=b[b['行业代码']!=c]
            敏感.append({'区间':段,'窗口':n,'观察期':h,'处理':名,'持续笔数':len(aa),'对照笔数':len(bb),
                '均值差':aa[R].mean()-bb[R].mean(),'胜率差':(aa[R]>0).mean()-(bb[R]>0).mean()})
pd.DataFrame(区块).to_csv(输出/'持续性合并日期区块_V15.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(敏感).to_csv(输出/'持续性合并删点_V15.csv',index=False,encoding='utf-8-sig')
print(pd.DataFrame(区块).query('窗口 == 3 and 观察期 == 10').to_string(index=False))
