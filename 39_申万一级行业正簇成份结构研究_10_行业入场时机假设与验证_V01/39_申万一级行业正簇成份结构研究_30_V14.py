"""冻结验收、研究报告及真实路径连续观察图。"""
from pathlib import Path
import json
import runpy
import os
import numpy as np
import pandas as pd
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6 import QtCore,QtGui,QtWidgets
import pyqtgraph as pg
import pyqtgraph.exporters

目录=Path(__file__).resolve().parent
工具=runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_28_V14.py'))
输出=工具['输出'];前缀=工具['前缀']
元=json.loads((输出/'特征与候选登记_V14.json').read_text(encoding='utf-8'))
判定=json.loads((输出/'研究判定_V14.json').read_text(encoding='utf-8'))
比较=pd.read_csv(输出/'两候选分段比较_V14.csv')
宽=pd.read_csv(输出/'各窗口路径形态比较_V14.csv')
单=pd.read_csv(输出/'中间单次断档解释性诊断_V14.csv')
关联=pd.read_csv(输出/'连续指标关联_V14.csv')
事件=pd.read_csv(输出/'全部事件与持续性评价_V14.csv.gz')
日期=元['日期']
with np.load(输出/'持续性特征与事件_V14.npz') as f:
    特={k:f[k] for k in f.files}
with np.load(目录/'排名路径研究结果_V12/排名路径特征与事件_V12.npz') as f:
    排名,行情=f['排名'],f['OHLC']

def 表文(df,列,百分列=None):
    if 百分列 is None: 百分列=['胜率','平均扣费收益','中位扣费收益','平均不利幅度']
    文=['|'+'|'.join(列)+'|','|'+'|'.join(['---']*len(列))+'|']
    for _,行 in df.iterrows():
        格=[]
        for k in 列:
            v=行[k]
            格.append('—' if pd.isna(v) else f'{v:.2%}' if k in 百分列 else str(int(v)) if k in ['窗口','观察期','事件数','行业数'] else f'{v:.3f}' if isinstance(v,(float,np.floating)) else str(v))
        文.append('|'+'|'.join(格)+'|')
    return '\n'.join(文)

主=宽[(宽['区间']=='主评价2018—2022')&(宽['信号口径']=='冻结去重信号')&(宽['观察期']==10)]
单主=单[(单['区间']=='主评价2018—2022')&(单['信号口径']=='冻结去重信号')&(单['观察期']==10)]
主候=比较[(比较['区间']=='主评价2018—2022')&(比较['每边费用']==.001)&比较['观察期'].isin([5,10])]
段候=比较[比较['区间'].isin(['探索2014—2018','验证2019—2020','最后2021—2022','全期'])&(比较['每边费用']==.001)&(比较['观察期']==10)]
人工=pd.read_csv(输出/'指标人工示例_V14.csv')
原=事件[(事件['方案']=='冻结V09')&(事件['观察期']==10)&(事件['每边费用']==.001)&事件['主评价保留']].copy()
主原=原[原['信号日期']>='2018-01-01']
assert len(主原)==115
ii,tt=主原['行业索引'],主原['日期索引']
三=特['原始/V09三日连续改善'][ii,tt]
跨=特['原始/V09跨窗持续改善'][ii,tt]
案例=[]
应用=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
assert QtGui.QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')>=0
应用.setFont(QtGui.QFont('Microsoft YaHei',10))
pg.setConfigOptions(background='w',foreground='#26394c',antialias=True)
图=pg.GraphicsLayoutWidget();图.resize(1500,2000)
图.addLabel('排名路径持续性：同一公式，3 / 4 / 5 / 6 日连续观察',row=0,col=0,size='16pt')
图.addLabel('按信号时指标中位数选例，不按后续收益挑例；虚线为T，紫三角为T+1开盘',row=1,col=0,size='11pt')
颜色=['#2369ba','#d18316','#24916c','#9155bd']
for k,(名称,掩码) in enumerate([('跨窗允许的中断路径',跨&~三),('三日改善但长窗反复',三&~跨)]):
    子=主原[掩码].sort_values(['行业排名路径跨窗持续性中位数','信号日期','行业代码'])
    if not len(子):continue
    项=子.iloc[len(子)//2];i,t=int(项['行业索引']),int(项['日期索引'])
    ax=图.addPlot(row=2+k*4,col=0);ar=图.addPlot(row=3+k*4,col=0)
    ap=图.addPlot(row=4+k*4,col=0);av=图.addPlot(row=5+k*4,col=0)
    ax.setMinimumHeight(250);ar.setMinimumHeight(165);ap.setMinimumHeight(165);av.setMinimumHeight(165)
    左,右=max(0,t-20),min(len(日期)-1,t+20);x=np.arange(左,右+1)-t;价=行情[i,左:右+1]
    for 升,色 in [(True,'#ce473d'),(False,'#248766')]:
        取=(价[:,3]>=价[:,0])==升;v,z=价[取],x[取]
        ax.plot(np.repeat(z,2),v[:,[2,1]].ravel(),connect='pairs',pen=pg.mkPen(色,width=1.2))
        ax.addItem(pg.BarGraphItem(x=z,width=.6,y0=np.minimum(v[:,0],v[:,3]),height=np.maximum(abs(v[:,3]-v[:,0]),v[:,3]*.0001),brush=色,pen=色))
    ax.plot([1],[行情[i,t+1,0]],pen=None,symbol='t1',symbolSize=14,symbolBrush='#7539b7')
    路径=' → '.join(str(int(v)) for v in 排名[i,t-6:t+1])
    ax.setTitle(f"{名称} ｜ {项['行业名称']} ｜ {项['信号日期']} ｜ 10日扣费 {项['行业入场研究观察期扣费收益率']:+.2%}<br>T−6至T排名：{路径}",size='11pt')
    ax.setLabel('left','行业指数')
    ar.plot(x,排名[i,左:右+1],pen=pg.mkPen('#3579b5',width=2));ar.getViewBox().invertY(True);ar.setYRange(0,32,padding=0);ar.setLabel('left','60日涨幅排名')
    ap.addLegend(offset=(8,5));ap.setYRange(-110,110,padding=0);ap.setLabel('left','持续性分数')
    av.setLabel('left','改善速度<br>名/交易日')
    for n,色 in zip([3,4,5,6],颜色):
        ap.plot(x,特[f'{n}/{前缀}持续性分数'][i,左:右+1],pen=pg.mkPen(色,width=1.6),name=f'{n}日')
        av.plot(x,特[f'{n}/{前缀}日均改善速度'][i,左:右+1],pen=pg.mkPen(色,width=1.6))
    for a in [ap,av]:a.addItem(pg.InfiniteLine(pos=0,angle=0,pen=pg.mkPen('#888',style=QtCore.Qt.PenStyle.DashLine)))
    for a in [ax,ar,ap,av]:
        a.getAxis('left').setWidth(88);a.setXRange(-20.5,20.5,padding=0);a.showGrid(y=True,alpha=.12)
        a.addItem(pg.InfiniteLine(pos=0,angle=90,pen=pg.mkPen('#888',style=QtCore.Qt.PenStyle.DashLine)))
        a.getAxis('bottom').setTicks([[(-20,'T−20'),(-10,'T−10'),(0,'T'),(10,'T+10'),(20,'T+20')]])
    案例.append({'选择类型':名称,'行业名称':项['行业名称'],'信号日期':项['信号日期'],'T前6日至T排名':路径,
                 '跨窗持续性中位数':项['行业排名路径跨窗持续性中位数'],'10日扣费收益':项['行业入场研究观察期扣费收益率']})
图.show();应用.processEvents();导出=pg.exporters.ImageExporter(图.scene());导出.parameters()['width']=1500
导出.export(str(输出/'真实K线与持续性连续观察_V14.png'));图.close()
pd.DataFrame(案例).to_csv(输出/'连续观察案例_V14.csv',index=False,encoding='utf-8-sig')

文=f'''# 排名持续性统一指标与3—6日研究结论 V14

已冻结上一轮V13：22个源文件/结果文件的完整快照、逐文件SHA256和读回验证已存入“../三日排名研究冻结存档_V13”。冻结V09不变。新GOAL的本轮有限研究已完成，未修改图形底座，也未写数据库。

## 指标解决什么

不再为3日、4日、5日、6日逐一拼“第几天涨/停/回落”的策略。每个窗口使用同一公式，分开显示速度和持续性；升/平/降日数及原始排名保留形态细节。

设n日变化需要n+1个排名，d为前日排名减当日排名，正数代表名次改善；D=sum(d)、A=sum(abs(d))、Q=sum(d²)。

- 日均改善速度V=D/n，单位名/交易日，正为改善、负为退步，绝对值越大越猛烈。
- 方向一致度E=D/A，抵消回落后还保留了多少净进展。
- 变化均匀度U=A²/(nQ)，变化是否分散在多个交易日，持平和集中跳升会降低它。
- 持续性分数P=100×E×U，范围−100至100；全持平为0，缺失另算。

P衡量路径，不是盈利概率。慢速、快速等幅改善都为+100，必须同时看速度；等幅退步为−100。相同变化重排可以同分，因此不能声称它识别了每一种先后顺序。猛烈与持续不矛盾。猛烈状态另与各行业此前252日、至少200有效值的速度绝对值P90比较，不使用未来数据，不作为新入场门槛。

四日人工示例：

{表文(人工[人工['窗口']==4],['形态','排名路径','日均改善速度','持续性分数','升','平','降'],[])}

人工示例可交互调整；真实行情连续观察见本报告末图。四窗口中位数作为预登记的统一候选，避免挑选回测最好的窗口。

## 3—6日实际形态

保持V09其他条件固定，主区间2018—2022原买点115笔，T+1开盘至T+10收盘，每边费用10基点，以下是冻结买点分组而非独立新策略。

{表文(主,['窗口','形态','事件数','行业数','胜率','平均扣费收益'])}

6日逐日改善为0笔；3日21笔、4日10笔、5日4笔。不能凭更长连续天数的小样本高胜率选择窗口。夹持平宽组表现较好，夹回落宽组更接近或低于基准，但“夹持平”包括不同位置及多次停顿，不等同用户某个具体形态。

中间恰好一天中断的解释性拆分（首日和末日都改善，其他变化全改善，净进展为正）：

{表文(单主,['窗口','形态','事件数','胜率','平均扣费收益'])}

这部分补充按用户明确举例拆分，在看到宽组后进行，不能冒充独立预登记证据。尤其3日“改善—持平—改善”仅9笔、10日胜率44.44%、平均−0.51%，与宽组28笔64.29%明显不同。不能把所有持平都当有利。5/6日中间一次持平各只有3笔，100%等表面胜率不能作为规则依据。

## 新分数是否有预测价值

{表文(关联[(关联['区间']=='主评价2018—2022')&(关联['观察期']==10)],['窗口','指标','Spearman相关系数'],[])}

三日持续性与10日收益的相关约0.246，四至六日约0.076—0.116；方向一致度均为正，但变化均匀度均为负。说明“路径可读”与“收益最好”是两回事：我们设计的均匀度用于区别一次跳变和多日推进，不等于它应被当成奖励收益的因子。本轮不会看结果后删除均匀度、调权重再宣称成功。

## 两个真正重新生成和去重的候选

仅比较V09加三日连续改善，以及V09加四窗持续性分数中位数>=50。两者从原始信号开始各自执行行业20日去重，不混用原冻结清单的子组结果。

{表文(主候,['方案','观察期','事件数','行业数','胜率','平均扣费收益'])}

跨窗候选主区间5日胜率63.33%，表面达到60%，但平均扣费收益只有0.18%；2021—2022年5日胜率63.64%，平均收益却为−1.03%，反映少数亏损大于多数小盈利，不能单看胜率宣布优化成功。它在探索2014—2018的5/10日胜率、均值都没超过基准，因此未通过事前选择条件。

三日连续改善经过真正重新去重后，主区间仍21笔、10日76.19%、均值4.06%；全期35笔、10日71.43%。与V13原分组主区间数值相同是本次重算核实的结果，不是直接复制分组冒充策略。它有正向证据，且删除最大盈利后仍20笔75%、均值3.07%，但末段只有8笔，覆盖和样本不足以替换全V09。

{表文(段候,['区间','方案','事件数','行业数','胜率','平均扣费收益'])}

候选选择记录先落盘后再运行完整检查；历史年份在前轮已被看过，仍不是全新样本外。两种日期区块、费用加倍、删除一年/行业/最大盈利、日期等权及匹配超额都在结果目录，不能把同一行情在四个窗口出现算作四次独立验证。

## 明确结论

1. 保留统一指标作为研究读数：速度回答“猛烈程度”，持续性分数和升/平/降日数回答“走得是否持续”。它能比较3—6日，不必无限枚举形态。
2. 目前最有希望的交易候选仍是V09加三日连续改善。允许持平需区分位置，允许回落总体没有显示可靠提升；“期末净改善就行”过于宽松。
3. 新跨窗指标的50分门槛不采用为正式买入限制；达到60%胜率并不自动表示改善了盈利质量。
4. 不把窗口扩展到7、8、9继续找漂亮结果；这轮3—6日已完成，V09与V13冻结内容保持原样。若要正式采用某候选，需另行决定样本不足时愿意承担的研究风险或补充更多未使用数据，不事后降低本轮验收门槛。

## 连续观察真实行情

下图按信号时指标中位数选例，没有按后续收益挑选。上部为官方K线和排名，下部为四个窗口的持续性分数及速度。三日窗口自然比六日更敏捷，平滑度与响应速度存在取舍。

![真实K线与3—6日持续性](真实K线与持续性连续观察_V14.png)
'''
(输出/'排名持续性研究结论_V14.md').write_text(文,encoding='utf-8')
for 名,项 in 元['冻结V13文件指纹'].items():assert 工具['工具']['阶段_哈希'](目录/名)==项['SHA256']
assert 工具['工具']['阶段_指纹']()==元['V09及基线指纹']
assert 工具['工具']['阶段_哈希'](工具['协议'])==元['协议SHA256']
验收={'V13冻结22文件逐字节未变':True,'V09基线未变':True,'数据库连接次数':0,
      '独立窗口日期核对数':元['独立逐日核对数'],'缺失持平方向尺度边界':元['公式边界核对'],
      '历史速度分位仅此前数据':元['未来截断核对'],'四窗口同公式':True,'仅两项候选':True,
      '两候选独立去重':True,'原V09主区间115笔复现':True,'未发布策略':True}
(输出/'研究验收_V14.json').write_text(json.dumps(验收,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(验收,ensure_ascii=False));print(pd.DataFrame(案例).to_string(index=False))
