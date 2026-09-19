"""V21证据展示：排名组位置图、覆盖率操作点、差值区间图与研究报告。"""
from pathlib import Path
import base64
import json
import os
import sys
阶段_构建临时 = Path(__file__).resolve().parent.parent / 'outputs/构建临时V21'
if (阶段_构建临时 / '图形依赖').exists():
    sys.path.insert(0, str(阶段_构建临时 / '图形依赖'))
    os.environ.setdefault('MPLCONFIGDIR', str(阶段_构建临时 / '绘图缓存'))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / 'V09排名门槛合理性研究_V21'
plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                     'axes.unicode_minus': False, 'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.facecolor': '#f8fafc', 'axes.facecolor': '#ffffff'})
阶段_主 = '历史主评价2018—2022'
阶段_主候选 = ['冻结V09', '三日内确认7—15', '五日内确认7—15', '处于7—15即可',
             '跨入1—15', '处于1—15即可', '取消排名入区门槛']


def 阶段_读表(名):
    return pd.read_csv(阶段_输出 / (名 + '_V21.csv'))


def 阶段_百分(数):
    return f'{数*100:.2f}%'


def 阶段_表格(行, 列):
    return '| ' + ' | '.join(列) + ' |\n|' + '|'.join(['---'] * len(列)) + '|\n' + '\n'.join('| ' + ' | '.join(map(str, r)) + ' |' for r in 行)


def 阶段_运行():
    总, 覆盖, 分组, 差, 区间, 遗漏, 集合, 敏感 = [阶段_读表(n) for n in
        ['同口径收益比较', '盈利覆盖与胜率', '排名范围与入区时长', '日期区块收益与胜率差',
         '主评价分组区块区间', '远离原买点遗漏诊断', '共同新增替换事件', '逐年逐行业剔除敏感性']]
    def 取(名, h=10, 段=阶段_主):
        return 总[(总.策略 == 名) & (总.观察期 == h) & (总.区间 == 段)].iloc[0]
    # 图一：同一行业日全集中的操作点，不连成虚假的单调PR曲线。
    fig, ax = plt.subplots(figsize=(11, 6.4))
    c = 覆盖[(覆盖.区间 == 阶段_主) & (覆盖.观察期 == 10)]
    偏移 = {'冻结V09': (16, 25), '三日内确认7—15': (-8, -25), '五日内确认7—15': (10, 20),
          '处于7—15即可': (-10, -26), '跨入1—15': (30, -15), '处于1—15即可': (-130, 20), '取消排名入区门槛': (-130, -25)}
    for 名 in 阶段_主候选:
        r = c[c.策略 == 名].iloc[0]
        ax.scatter(r.盈利行业日覆盖率, r.正收益比例, s=110 if 名 == '冻结V09' else 75,
                   color='#d1495b' if 名 == '冻结V09' else '#247ba0', edgecolors='white', zorder=3)
        ax.annotate(名, (r.盈利行业日覆盖率, r.正收益比例), xytext=偏移[名], textcoords='offset points', fontsize=10,
                    arrowprops={'arrowstyle': '-', 'color': '#94a3b8', 'lw': .7})
    ax.set(xlim=(-.025, 1.04), ylim=(.48, .57), xlabel='盈利行业日覆盖率：全集中后来盈利的行业日，有多少被选中',
           ylabel='所选行业日的10日扣费胜率', title='漏选代价与入选质量必须一起看｜2018—2022')
    ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(alpha=.15)
    fig.text(.1, .025, '同一行情可有多个合格日；本图衡量筛选行为，不能把点数当作独立交易数。各方案不一定嵌套，故不连线。', fontsize=9, color='#475569')
    fig.tight_layout(rect=(0, .065, 1, 1)); fig.savefig(阶段_输出 / '盈利覆盖与入选质量_V21.png', dpi=160); plt.close(fig)
    # 图二：按经济上直接相关的排名分组，绘制位置和样本量，而非三维曲面。
    g = 分组[(分组.区间 == 阶段_主) & (分组.观察期 == 10) & ~分组.分组.str.startswith('入区后')].copy()
    fig, axes = plt.subplots(2, 1, figsize=(12.5, 8.6), gridspec_kw={'height_ratios': [2.4, 1]}, sharex=True)
    xx = np.arange(len(g))
    for j, r in enumerate(g.to_dict('records')):
        ci = 区间[(区间.分组 == r['分组']) & (区间.观察期 == 10) & (区间.指标 == '平均扣费收益率')].iloc[0]
        col = '#d1495b' if j in [2, 3, 4] else '#247ba0'
        axes[0].vlines(j, ci['下界95%']*100, ci['上界95%']*100, color=col, lw=2)
        axes[0].scatter(j, r['平均扣费收益率']*100, color=col, s=70)
        axes[0].scatter(j, r['扣费收益率中位数']*100, marker='x', color='#334155', s=48)
    axes[0].axhline(0, color='#94a3b8', lw=1)
    axes[0].set(ylabel='10日扣费收益（%）', title='第7名没有明显断点；第26—31名仅11个行业日，不能据高均值追选')
    axes[0].grid(axis='y', alpha=.15)
    axes[0].plot([], [], 'o', color='#247ba0', label='均值；竖线为日期区块95%区间')
    axes[0].plot([], [], 'x', color='#334155', label='中位数'); axes[0].legend(loc='upper left', frameon=False)
    axes[1].bar(xx, g.事件数, color=['#d1495b' if j in [2,3,4] else '#8fc7d4' for j in xx])
    for j, n in enumerate(g.事件数):
        axes[1].text(j, n+15, str(n), ha='center', fontsize=10)
    axes[1].set(xticks=xx, xticklabels=g.分组, ylabel='合格行业日数', ylim=(0, max(g.事件数)*1.23))
    fig.text(.1, .02, '其他V09条件全部通过；2018—2022。同一行业日全集分组，未去重；区块长20交易日、2000次。红色为原区间。', fontsize=9, color='#475569')
    fig.tight_layout(rect=(0, .055, 1, 1)); fig.savefig(阶段_输出 / '排名范围收益与样本量_V21.png', dpi=160); plt.close(fig)
    # 图三：对实施方案重新去重，以配对日期区块展示差值不确定性。
    名单 = [k for k in 总.策略.unique() if k != '冻结V09']
    fig, ax = plt.subplots(figsize=(12.5, 8.2))
    for j, 名 in enumerate(名单):
        for h, 偏, 色 in [(10, -.12, '#247ba0'), (20, .12, '#ce7b29')]:
            r = 差[(差.区间 == 阶段_主) & (差.策略 == 名) & (差.观察期 == h)
                    & (差.块长 == 20) & (差.指标 == '平均扣费收益率')].iloc[0]
            ax.hlines(j+偏, r['下界95%']*100, r['上界95%']*100, color=色, lw=1.8)
            ax.scatter(r['差值']*100, j+偏, color=色, s=35)
    ax.axvline(0, color='#d1495b', ls='--', lw=1.3)
    ax.set(yticks=np.arange(len(名单)), yticklabels=名单, xlabel='候选 − 冻结V09：每笔平均扣费收益差（百分点）',
           title='放宽增加机会，但本次候选未显示稳定的单笔收益提升｜2018—2022')
    ax.invert_yaxis(); ax.grid(axis='x', alpha=.15)
    ax.plot([], [], 'o-', color='#247ba0', label='10日'); ax.plot([], [], 'o-', color='#ce7b29', label='20日')
    ax.legend(loc='lower left', frameon=False)
    fig.text(.15, .02, '各策略独立20交易日去重。竖虚线右侧才是改善；横线为20日日期区块95%区间，未作多重比较调整。', fontsize=9, color='#475569')
    fig.tight_layout(rect=(0, .055, 1, 1)); fig.savefig(阶段_输出 / '候选收益差与不确定性_V21.png', dpi=160); plt.close(fig)
    with np.load(阶段_输出 / '排名门槛信号与诊断_V21.npz') as f:
        r = f['排名']; b = f['原始/冻结V09']; 原排名 = r[b]
    pd.Series(原排名).value_counts().sort_index().rename_axis('信号日排名').rename('原始信号数').to_csv(
        阶段_输出 / '原V09信号排名分布_V21.csv', encoding='utf-8-sig')
    基 = 取('冻结V09')
    原覆盖 = c[c.策略 == '冻结V09'].iloc[0]
    遗 = 遗漏[(遗漏.区间 == 阶段_主) & (遗漏.观察期 == 10)].iloc[0]
    行 = []
    for 名 in 阶段_主候选:
        a, b = 取(名), 取(名, 20)
        行.append([名, int(a.事件数), 阶段_百分(a.正收益比例), 阶段_百分(a.平均扣费收益率),
                   阶段_百分(b.正收益比例), 阶段_百分(b.平均扣费收益率)])
    比较 = 阶段_表格(行, ['排名条件', '事件数', '10日胜率', '10日均收益', '20日胜率', '20日均收益'])
    邻域 = 阶段_表格([[名, int(取(名).事件数), 阶段_百分(取(名).正收益比例), 阶段_百分(取(名).平均扣费收益率)]
                      for 名 in ['跨入5—15', '跨入9—15', '跨入7—12', '跨入7—18']], ['邻域对照', '事件数', '10日胜率', '10日均收益'])
    片段 = []
    for 名 in ['冻结V09', '三日内确认7—15', '处于7—15即可', '取消排名入区门槛']:
        for 段 in ['全期2014—2022', '近期2021—2022']:
            s = 取(名, 10, 段)
            片段.append([名, 段, int(s.事件数), 阶段_百分(s.正收益比例), 阶段_百分(s.平均扣费收益率)])
    原始分组 = 阶段_读表('同全集排名分组诊断')
    原始分组 = 原始分组[(原始分组.区间 == 阶段_主) & (原始分组.观察期 == 10)]
    原始表 = 阶段_表格([[r.分组, int(r.事件数), int(r.盈利数), 阶段_百分(r.正收益比例), 阶段_百分(r.平均扣费收益率)]
                       for r in 原始分组.itertuples()], ['行业日分组', '行业日数', '后来盈利日数', '10日胜率', '10日均收益'])
    报告 = f'''# V09排名门槛合理性研究 V21

完成日期：2026-09-18。基线为冻结V09；研究不修改V09、V11及图形底座。

## 结论与建议

**V09确实排除了大量后来盈利的候选日期，但“漏掉盈利机会”不等于“应该放宽”。本轮12个预登记对照中，没有出现同时改善历史主评价、近期单笔收益的放宽方案；建议目前保留冻结V09。**

“由后半区刚进入前半区”的结构有一定样本支持；“7—15是精确最优区间”没有得到证明。第7名下界尤其缺乏独立证据：去掉这一限制后，主评价只多1次信号，全期完整样本也仅多1次，不能凭1次输赢判断前6名好坏。

具体建议：保留T−1排名>15、T日跨入前半区作为主研究结构；**不采用“只要在7—15就买”或直接取消排名门槛来补漏**。将第7名下界视为待进一步验证的历史参数，不把“前6名必然过热”当成已证实机制。若要简化，下一份独立数据上的最小候选是“R[T−1]>15且R[T]≤15，其余V09不变”；本轮没有收益提升证据，不据此直接替换。跨入后三/五日补确认也未获得采用支持。

## 先纠正本轮引用的口径

冻结V09的T和T−1均为**60日累计涨幅排名**，不是T−1的20日排名。所有对照只改这一入区门槛。60日排名EMA60图面方向改善、25日动量原始日变化0—3、60日质量分P90与最近高质量价格关系、价格EMA60上升及连续三日站线全部保留。

T收盘发信号，T+1开盘买入，T+h收盘评价，每边10基点。1个行业的相邻入场必须间隔超过20交易日。这里是买点事件研究，没有资金配置、持仓退出模型，均收益不是组合收益率。

## 问题一：是否剔除了较多有收益行情？

在2018—2022、其他条件全部合格的{int(原覆盖.全集行业日数)}个行业日中，{int(原覆盖.全集盈利行业日数)}个后来取得10日扣费正收益；原排名门槛选中{int(原覆盖.盈利数)}个，覆盖率只有{阶段_百分(原覆盖.盈利行业日覆盖率)}。其余{int(原覆盖.全集盈利行业日数-原覆盖.盈利数)}个盈利行业日被门槛排除。它同时排除了{阶段_百分(原覆盖.亏损行业日排除率)}的亏损/持平行业日。因此单看“漏掉95%以上”会误导：这是重复、重叠行业日的覆盖率，不是漏掉95%的独立上涨波段。

{原始表}

进一步排除同一行业原V09买点前后各20交易日，再对剩余候选去重，主评价还剩{int(遗.事件数)}个远离原买点的候选，其中{int(遗.盈利数)}个10日盈利；胜率{阶段_百分(遗.正收益比例)}，平均扣费收益{阶段_百分(遗.平均扣费收益率)}。这证明遗漏并非全由连续重复日期造成，但这些遗漏候选总体没有更好的10日收益。此处利用原V09前后日期做事后去重，仅供遗漏审计，不能作为实时买入条件。

## 问题二：门槛是否合理？

主评价统一为2018—2022、20日标签完整；每个候选都先筛选原始信号，再独立运行20日去重：

{比较}

最关键的对照是“处于7—15即可”：330次而非115次，10日盈利笔数由63增至174，但亏损/持平笔数由52增至156；单笔均收益从0.86%降至0.47%。机会总量提高与单笔质量下降可以同时发生，不能只看多赚了多少笔。

三日内确认指跨入当天或随后两个交易日得到全部V09确认，期间每天仍在7—15；五日内确认相应允许随后四日。它们并非重新定义排名EMA或增加路径因子。

放宽后的去重信号不是原集合简单加点。三日确认与原V09共同108次、新增54次、替换7次；新增54次10日均收益−0.27%。区间状态方案共同96次、新增234次、替换19次；新增234次10日均收益+0.16%。报告附逐笔清单，可区分补漏与替换。

另一个容易被图形误导的地方：按所有合格行业日统计，入区后1—2日、3—4日甚至更久的平均收益都可能为正。这不等于“迟几天买更好”。一段持续上涨会产生多个好看的连续观察日；在实时规则中只能按先后顺序取首个合格点，并受冷却期影响。本轮去重后新增点的结果，才是补确认规则是否值得采用的直接对照。

### 第7名与第15名承担不同作用

原规则限定昨日>15。60日涨幅排名跨过这一边界时，常落在13—15附近；要求其他V09条件同步成立后，直接跳到前6名的机会很少。取消7的下界，全期只新增1个完整事件，10日收益−1.93%；不能把这1次失败当作“前6名都不买”的统计依据。

这唯一新增事件为电子行业：2020-08-12信号，60日涨幅排名从16到5，次日2020-08-13开盘入场；5/10/20日扣费收益分别为−1.18%、−1.93%、−5.88%。全部275个原始V09信号中，207个落在13—15名（75.27%）。因此“7—15宽度”看起来有9个名次，实际触发高度集中在15附近。

在相同合格行业日全集，4—6名10日平均收益约+0.72%，7—9名约+0.83%，没有支持“第7名是明显安全分界”的证据。26—31名均值虽较高，但只有11个重叠行业日，不能作为策略建议。

固定邻域对照如下，完整展示而不挑最大值：

{邻域}

“跨入7—18”同时把昨日边界改为>18，意味着在更弱的位置更早触发，**不是原V09信号的超集**。它的主评价10日均收益为负，近期也为负。跨入7—12则更晚确认，同样未显示稳定改善。第15名附近有相对较好的样本表现，但有限邻域检验不能证明15是所有阈值中的最优。

## 稳定性和证据强度

{阶段_表格(片段, ['规则', '区间', '事件数', '10日胜率', '10日均收益'])}

主评价中，三日/五日确认、处于7—15、处于1—15、取消门槛在逐一剔除2018—2022每一年、逐一剔除31个行业后，10日均收益差均未转正。说明方向不是由单一年份或行业独自造成。但大部分放宽方案相对V09的95%日期区块区间跨过0，因此不声称原规则具有已证实的显著优势。

例如三日内确认的10日均收益差为−0.33个百分点，20日区块95%区间约[−0.86，+0.14]个百分点；处于7—15的差为−0.40个百分点，区间约[−1.59，+0.48]个百分点。具体20/40日区块、各期限结果见完整CSV。阈值邻域和多组对照没有做多重比较校正，图中单个区间不能当作发现普遍规律的显著性证据。

所有历史已在先前研究中多次观察，早/中/近期只作稳定性核查，不是假装新的样本外检验。本轮只评价5、10、20交易日结果；不能据此断言没有遗漏更长上涨行情，也没有证明放宽后的组合收益一定更低。

## 图形选择有何依据？

1. [scikit-learn官方Precision–Recall文档](https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html)用入选准确性与召回率分析阈值权衡。本研究将它映射为“盈利行业日覆盖率—扣费胜率”操作点；各方案不一定嵌套，不连成单调曲线，不用分类AP替代经济收益。
2. [NIST的分组均值图](https://www.itl.nist.gov/div898/handbook/eda/section3/meanplot.htm)用于比较组间位置。本研究按排名区间画均值、中位数、样本量及区块区间，直接核查7、15附近，而不使用会遮挡样本量的三维曲面。
3. 各实施候选用收益差区间图，0右侧代表改善，区间宽度表示不确定性。20/40交易日日期区块同时抽所有行业，保留同日相关和部分时间相关。

![盈利覆盖与胜率](盈利覆盖与入选质量_V21.png)

![排名收益和样本量](排名范围收益与样本量_V21.png)

![候选收益差](候选收益差与不确定性_V21.png)

## 复核与交付

精确复现冻结V09原始275个、去重202个信号；全期20日标签完整199个，主评价115个。独立程序从历史排名、动量、质量和OHLC重建其余条件、12个门槛、确认等待天数、去重和收益，180行分期统计全部一致。V09及V16/V17冻结资产指纹未变，数据库连接0次。

- `排名门槛研究交互页_V21.html`：切换样本区间及5/10/20日期限，查看全部12个对照、覆盖率操作点和分组统计。
- `同口径收益比较_V21.csv`、`候选入场逐笔明细_V21.csv`：可执行候选及逐笔结果。
- `同全集排名分组诊断_V21.csv`、`盈利覆盖与胜率_V21.csv`：漏选与误选。
- `远离原买点遗漏明细_V21.csv`：事后遗漏诊断，不能作为实时策略。
- `共同新增替换事件_V21.csv`：冷却期造成的集合改变。
- `日期区块收益与胜率差_V21.csv`、`逐年逐行业剔除敏感性_V21.csv`：不确定性与集中度核查。
- `研究验收_V21.json`、`独立复核_V21.json`：运行和独立核验记录。
'''
    (阶段_输出 / '研究结论与建议_V21.md').write_text(报告, encoding='utf-8')
    数据 = {'总表': 总.to_dict('records'), '覆盖': 覆盖.to_dict('records'), '分组': 分组.to_dict('records'),
          '差值': 差.to_dict('records'), '区间': list(总.区间.unique())}
    序 = json.dumps(数据, ensure_ascii=False, allow_nan=True).replace('NaN', 'null').replace('</', '<\\/')
    图块 = ''.join('<figure><img src="data:image/png;base64,' + base64.b64encode((阶段_输出/f).read_bytes()).decode() + '"><figcaption>' + t + '</figcaption></figure>'
                  for f,t in [('盈利覆盖与入选质量_V21.png', '固定图：主评价10日，同一行业日全集'),
                              ('排名范围收益与样本量_V21.png', '固定图：排名区间、行业日数及区块区间'),
                              ('候选收益差与不确定性_V21.png', '固定图：独立去重后的10日/20日收益差')])
    页面 = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>V09排名门槛研究 V21</title><style>
body{margin:0;background:#f3f6fa;color:#172b42;font:16px/1.7 'Microsoft YaHei',sans-serif}main{max-width:1240px;margin:auto;padding:32px}h1{font-size:30px;line-height:1.4}h2{font-size:22px;margin-top:30px}p{max-width:1080px}.card,figure{background:white;border:1px solid #dfe6ef;border-radius:12px;padding:22px;margin:22px 0}.note{color:#52647a;font-size:14px}.hero{border-left:5px solid #247ba0}.controls{position:sticky;top:0;background:#f3f6faf5;padding:15px 0;z-index:2;display:flex;gap:20px;flex-wrap:wrap}select{font:inherit;padding:8px;border:1px solid #cad5e1;border-radius:6px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 11px;border-bottom:1px solid #e2e8f0;text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}th{background:#eef3f8}tr.base{background:#fff4ec;font-weight:bold}.scroll{overflow:auto}img{max-width:100%;height:auto}figcaption{color:#607184;font-size:13px}a{color:#146f9a}#scatter{width:100%;min-width:700px}footer{font-size:13px;color:#5d6d80}.positive{color:#a23d3d}.negative{color:#257365}</style>
<main><h1>V09的排名门槛：漏掉了什么，值得放宽吗？</h1>
<div class="card hero"><b>结论：漏掉不少盈利机会，但简单放宽没有带来稳定的单笔质量提升。</b><p>建议目前保留冻结V09。由弱跨入前半区有一定样本支持；第7名是精确安全边界没有证据。仅取消第7名下界，全期只多1个完整事件，无法判断前6名普遍好坏。</p><p class="note">T与T−1均为60日涨幅排名。其余V09条件完全不变，次日开盘，双边各10基点，20交易日去重。仅研究，未替换底座。</p></div>
<div class="controls"><label>样本区间 <select id="period"></select></label><label>未来期限 <select id="horizon"><option>5</option><option selected>10</option><option>20</option></select> 交易日</label></div>
<h2>各方案重新去重后的结果</h2><div class="card scroll" id="results"></div><p class="note">事件数不是原V09加上若干新点：新增的更早信号会占用20日冷却期。跨入7—18将昨日门槛也改为>18，是更早触发，不是原集合超集。</p>
<h2>漏选覆盖率与胜率：相同合格行业日全集</h2><div class="card scroll"><svg id="scatter" viewBox="0 0 960 440"></svg><div id="coverage"></div></div><p class="note">横轴：盈利行业日覆盖率；纵轴：入选行业日胜率；圆点面积近似反映入选数量。悬停读具体规则及样本数。此处有重叠日期，不能称为独立行情；与上表去重事件口径不同。</p>
<h2>排名位置与入区后等待时长</h2><div class="card scroll" id="groups"></div><p class="note">其他V09条件全部满足后分组。小样本组自动标注，不能按最高均值选策略。入区时长只统计从弱区跨入后持续停留在7—15的日期。</p>
<h2>固定主评价图与不确定性</h2>__FIGURES__
<div class="card"><h2>怎样理解漏选？</h2><p>主评价3941个合格行业日中2030个后来10日盈利，原排名门槛只选中86个。排除重复日期影响后，远离原V09买点前后20日的442个去重候选中，210个盈利，胜率47.51%、均收益−0.17%。漏掉赢家的同时也排除了许多输家。</p><p>将“处于7—15即可”用于实际重去重，主评价买点从115增至330，盈利笔数从63增至174，亏损/持平也从52增至156。单笔平均收益下降，更多盈利笔数不等于更好的规则。</p></div>
<h2>方法来源与边界</h2><p><a href="https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html">scikit-learn：Precision–Recall</a>支撑覆盖与质量权衡；<a href="https://www.itl.nist.gov/div898/handbook/eda/section3/meanplot.htm">NIST：分组均值图</a>支撑按排名分组比较。这里是方法应用，并非来源证明第7—15名最优。</p><p>多数收益差区间跨过0；对照没有多重比较校正。历史已多次观察，分段不算新的样本外证据。仅观察5/10/20日，未评价更长行情或资金约束下的组合收益。</p><p><a href="研究结论与建议_V21.md">完整报告</a> · <a href="候选入场逐笔明细_V21.csv">逐笔入场CSV</a> · <a href="日期区块收益与胜率差_V21.csv">完整区块区间CSV</a> · <a href="独立复核_V21.json">独立核验</a></p><footer>研究V21 · 2026-09-18 · 原始275与去重202基线精确复现 · 12个有限对照 · 180行统计独立复算 · 冻结资产未变 · 数据库连接0</footer></main>
<script>const data=__DATA__;const $=s=>document.getElementById(s);const pct=x=>x==null?'—':(x*100).toFixed(2)+'%';
$('period').innerHTML=data.区间.map(x=>`<option ${x==='历史主评价2018—2022'?'selected':''}>${x}</option>`).join('');
function table(headers,rows){return '<table><thead><tr>'+headers.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr class="'+(r[0]==='冻结V09'?'base':'')+'">'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function render(){const p=$('period').value,h=+$('horizon').value;const a=data.总表.filter(r=>r.区间===p&&r.观察期===h);const b=a.find(r=>r.策略==='冻结V09');
$('results').innerHTML=table(['排名条件','事件数','胜率','平均扣费收益','中位数','比V09均收益差','相对同日行业收益差'],a.map(r=>[r.策略,r.事件数,pct(r.正收益比例),pct(r.平均扣费收益率),pct(r.扣费收益率中位数),((r.平均扣费收益率-b.平均扣费收益率)*100).toFixed(2)+'百分点',pct(r.平均相对同日行业收益差)]));
const c=data.覆盖.filter(r=>r.区间===p&&r.观察期===h);$('coverage').innerHTML=table(['规则','行业日数','盈利数','盈利覆盖率','亏损排除率'],c.map(r=>[r.策略,r.事件数,r.盈利数,pct(r.盈利行业日覆盖率),pct(r.亏损行业日排除率)]));
const g=data.分组.filter(r=>r.区间===p&&r.观察期===h);$('groups').innerHTML=table(['分组','合格行业日数','胜率','平均收益','中位数'],g.map(r=>[r.分组,r.事件数+(r.事件数<20?'（少于20）':''),pct(r.正收益比例),pct(r.平均扣费收益率),pct(r.扣费收益率中位数)]));
let svg='';for(let n=0;n<=10;n++){let x=70+n*81;svg+=`<line x1="${x}" y1="25" x2="${x}" y2="375" stroke="#e4eaf2"/><text x="${x}" y="398" text-anchor="middle" font-size="12">${n*10}%</text>`;}for(let n=0;n<=4;n++){let y=375-n*87.5;svg+=`<line x1="70" y1="${y}" x2="880" y2="${y}" stroke="#e4eaf2"/><text x="58" y="${y+4}" text-anchor="end" font-size="12">${30+n*10}%</text>`;}
for(const r of c){let x=70+r.盈利行业日覆盖率*810,y=375-(r.正收益比例-.3)/.4*350;svg+=`<circle cx="${x}" cy="${y}" r="${5+Math.sqrt(r.事件数)*.15}" fill="${r.策略==='冻结V09'?'#d1495b':'#247ba0'}" fill-opacity=".75" stroke="white"><title>${r.策略}；行业日数${r.事件数}；覆盖${pct(r.盈利行业日覆盖率)}；胜率${pct(r.正收益比例)}</title></circle>`;if(r.策略==='冻结V09')svg+=`<text x="${x+12}" y="${y-10}" fill="#b23b4d" font-size="13">冻结V09</text>`;}
svg+='<text x="470" y="430" text-anchor="middle" font-size="14">盈利行业日覆盖率</text><text x="12" y="200" transform="rotate(-90 12 200)" text-anchor="middle" font-size="14">入选行业日胜率</text>';$('scatter').innerHTML=svg;}
$('period').onchange=render;$('horizon').onchange=render;render();</script></html>'''
    页面 = 页面.replace('__DATA__', 序).replace('__FIGURES__', 图块)
    (阶段_输出 / '排名门槛研究交互页_V21.html').write_text(页面, encoding='utf-8')
    print(json.dumps({'报告': '研究结论与建议_V21.md', '交互页': '排名门槛研究交互页_V21.html', '静态图数': 3,
                       '原始信号排名分布': pd.Series(原排名).value_counts().sort_index().to_dict()}, ensure_ascii=False))


if __name__ == '__main__':
    阶段_运行()
