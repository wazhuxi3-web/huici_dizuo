"""连续波动公式边界、31行业原值一致、两页曲线及侧栏集成验收。"""
from pathlib import Path
import hashlib
import json
import runpy
import sys
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '验收结果_V33'
阶段_输出.mkdir(exist_ok=True)
阶段_模块 = runpy.run_path(str(阶段_目录 / '90_辅助工具_连续波动状态_V33.py'))


def 阶段_公式验收():
    def 算(价格):
        return 阶段_模块['阶段_计算连续波动状态']({'日期':pd.date_range('2020-01-01',periods=len(价格)).strftime('%Y-%m-%d').tolist(),
                    'OHLC':np.repeat(np.asarray(价格)[:,None],4,axis=1),'日记录':{}})['日记录']
    价格 = np.exp(np.cumsum(np.r_[np.zeros(45),np.tile([.015,-.022,.028,-.008],40)]))*100
    日 = 算(价格)
    for n,中文,_ in 阶段_模块['阶段_波动周期']:
        名=阶段_模块['阶段_波动字段'](中文);a=np.asarray(日[名],float);s=np.asarray(日[名+'三日指数平滑值'],float)
        assert np.isnan(a[:n]).all() and np.isfinite(a[n:]).all()
        收益=价格[1:]/价格[:-1]-1
        for t in range(n,len(价格)):
            assert np.isclose(a[t],np.std(收益[t-n:t],ddof=1),atol=1e-12)
        np.testing.assert_allclose(s[n:],pd.Series(a[n:]).ewm(span=3,adjust=False).mean(),atol=1e-12)
        assert np.abs(np.diff(s[n:])).sum()<=np.abs(np.diff(a[n:])).sum()+1e-12
        # 不允许未来价格改变已画出的过去曲线。
        修改=价格.copy();修改[120:]*=3
        np.testing.assert_allclose(np.asarray(算(修改)[名+'三日指数平滑值'][:120],float),s[:120],equal_nan=True)
        缺=价格.copy();缺[90]=np.nan;缺日=算(缺)
        缺平=np.asarray(缺日[名+'三日指数平滑值'],float);缺原=np.asarray(缺日[名],float)
        assert np.isnan(缺平[90:92+n-1]).all()
        恢复=91+n
        assert np.isfinite(缺平[恢复]) and 缺平[恢复]==缺原[恢复]
        assert all(v==0 for v in 算(np.ones(100)*100)[名][n:])
    根=阶段_目录.parent
    研究=根/'39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01'
    元=json.loads((研究/'入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    with np.load(研究/'入场验证结果_V03/入场特征与事件_V03.npz') as f:
        旧={n:f[f'{n}/官方行业{中文}交易日日收益率年化波动率'] for n,中文 in [(20,'二十'),(60,'六十')]}
    输入=根/'39_申万一级行业正簇成份结构研究_06_全成分大小权重分组与正簇位置研究_V01/图表数据_V07/data'
    for i,项 in enumerate(元['行业']):
        数据=json.loads((输入/(项['行业代码']+'.json')).read_text(encoding='utf-8'))
        阶段_模块['阶段_计算连续波动状态'](数据)
        for n,中文 in [(20,'二十'),(60,'六十')]:
            np.testing.assert_allclose(np.asarray(数据['日记录'][阶段_模块['阶段_波动字段'](中文)],float)*np.sqrt(252),旧[n][i],rtol=1e-9,atol=1e-10,equal_nan=True)
    return {'滚动标准差与EMA3参考公式':True,'缺失重启与预热边界':True,'无未来数据依赖':True,
            '恒定价格波动为零':True,'31行业20和60日与原质量分波动率一致':True}


def 阶段_界面验收():
    from PyQt6 import QtWidgets,QtGui,QtCore
    import pyqtgraph as pg
    入口=阶段_目录/'90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_01_V30.py'
    sys.argv=[str(入口)]
    m=runpy.run_path(str(入口))
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    app.setFont(QtGui.QFont('Microsoft YaHei',9))
    win=m['阶段_主窗口']();win.resize(1500,960);win.show();app.processEvents()
    记录={}
    try:
        assert win.windowTitle().endswith('V33')
        win.回测页.轮次选择.setCurrentIndex(win.回测页.轮次选择.findData('第七轮'))
        for index,页 in enumerate([win.研究页,win.回测页]):
            win.setCurrentIndex(index)
            for k,按钮 in 页.附图开关.items():按钮.setChecked(k==8)
            日期=list(页.数据['日期']);t=日期.index('2019-03-07');lo=日期.index('2018-11-01');hi=日期.index('2019-08-01')
            页.axs[0].vb.setXRange(lo,hi,padding=0);app.processEvents()
            研究=getattr(页,'研究数据',页.数据)
            开关=getattr(页,'研究曲线开关',getattr(页,'开关',{}))
            assert all(n not in 开关 for n in ['有方向实体异常值','Volatility Ratio','60日高位背景'])
            图面=getattr(页,'研究图面值',getattr(页,'图面数值',{}))
            for 名,值,色 in 阶段_模块['阶段_波动曲线'](研究):
                np.testing.assert_allclose(图面[名],值,equal_nan=True)
                assert 开关[名].isChecked()
            assert '波动状态' in 页.附图开关[8].text()
            曲线=[o for o in 页.axs[8].items if isinstance(o,pg.PlotDataItem) and o.opts.get('name')]
            assert {o.opts['name'] for o in 曲线}=={'5日波动趋势','20日波动趋势','60日波动趋势'}
            assert not any(isinstance(o,pg.LinearRegionItem) for o in 页.axs[8].items)
            线=next(o for o in 曲线 if o.opts['name']=='20日波动趋势')
            页.axs[8].crosshair.update(QtCore.QPointF(t,float(图面['20日波动趋势'][t])))
            更新 = getattr(页, '更新读数', None) or 页.更新详情
            更新(t);app.processEvents()
            text=m['阶段_界面']['阶段_异常详情文字'](页,t)
            assert 'EMA3' in text and '未平滑' in text and '%' in text and 'Volatility' not in text
            assert '20日波动趋势' in 页.吸附摘要.text() or '20日：图面' in 页.吸附摘要.text()
            开关['5日波动趋势'].setChecked(False);app.processEvents()
            assert not next(o for o in 曲线 if o.opts['name']=='5日波动趋势').isVisible()
            assert '5日：' not in m['阶段_界面']['阶段_异常详情文字'](页,t)
            开关['5日波动趋势'].setChecked(True);app.processEvents()
            win.grab().save(str(阶段_输出/f'连续波动状态{index}_V33.png'))
            记录['研究页' if index==0 else '回测页']={'三线与公式一致':True,'旧图旧开关已移除':True,'窄侧栏读数与开关':True}
        assert win.回测页.轮次选择.count()==8
        assert '主评价全行业 162 次' in win.回测页.指标.text()
        记录['V07原入场主评价仍162笔']=True
    finally:
        win.close();app.processEvents()
    return 记录


if __name__=='__main__':
    root=阶段_目录.parent/'39_申万一级行业正簇成份结构研究_10_行业入场时机假设与验证_V01/入场验证结果_V07b/冻结入场清单_V07.csv'
    before=hashlib.sha256(root.read_bytes()).hexdigest()
    结果={'公式':阶段_公式验收()};print('公式及31行业核对通过',flush=True)
    结果['界面']=阶段_界面验收()
    assert hashlib.sha256(root.read_bytes()).hexdigest()==before
    结果['V07冻结清单未变']=True
    (阶段_输出/'连续波动状态验收_V33.json').write_text(json.dumps(结果,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(结果,ensure_ascii=False,indent=2),flush=True)
