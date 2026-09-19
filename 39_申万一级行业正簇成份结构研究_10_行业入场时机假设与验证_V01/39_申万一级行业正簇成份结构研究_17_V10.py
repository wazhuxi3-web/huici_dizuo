"""V10最终复核、对照与K线图例；不改变任何策略选择。"""
from pathlib import Path
import json
import runpy
import hashlib
from html import escape
import numpy as np
import pandas as pd

阶段_目录=Path(__file__).resolve().parent
阶段_输出=阶段_目录/'经济机制探索结果_V10'


def 阶段_复核交付():
    方法=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_15_V10.py'))
    限价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_16_V10.py'))
    元,x,选择,准备,旧标签,区间=方法['阶段_载入']()
    日期=np.asarray(元['日期']);完整=np.arange(len(日期))+20<len(日期)
    区间['原主评价2018至2022']=(日期>='2018-01-01')&完整
    评价=runpy.run_path(str(阶段_目录/'39_申万一级行业正簇成份结构研究_04_V03.py'))
    标签函数=评价['阶段_标签'];标签函数.__globals__['阶段_费用']=[.001,.002]
    标签=标签函数(x['OHLC']);样本={'冻结V07':x['基线保留']}
    for 名 in ['窗口滚出与新增强势','行业相对优势与市场共同方向','不追隔夜溢价']:
        判定=json.loads((阶段_输出/(名+'_判定_V10.json')).read_text(encoding='utf-8'))
        assert not 判定['允许锁定新时间验证']
        with np.load(阶段_输出/(名+'_特征_V10.npz')) as f:样本[名]=f['修正保留']
    统计=[];标签全={}
    for 费用 in [.001,.002]:
        触及,买价,限价标签=限价['阶段_限价标签'](x['OHLC'],费用)
        # 独立按逐日订单规则核对所有417个原始信号。
        for i,t in zip(*np.where(x['基线原始'])):
            if t+1>=len(日期):continue
            l=x['OHLC'][i,t,3];o,hi,lo,c=x['OHLC'][i,t+1]
            期望=o if o<=l else l if lo<=l else np.nan
            np.testing.assert_allclose(买价[i,t],期望,equal_nan=True)
            assert 触及[i,t]==bool(np.isfinite(期望))
            for h in [1,3,5,10,20]:
                if t+h<len(日期) and np.isfinite(期望):
                    assert np.isclose(限价标签[h]['收益'][i,t],x['OHLC'][i,t+h,3]*(1-费用)/(期望*(1+费用))-1)
        for h in [1,3,5,10,20]:
            for 名,信号 in 样本.items():
                if 名=='不追隔夜溢价':值=限价标签[h]
                else:
                    old=标签[h,费用]
                    值={'收益':old['行业入场研究观察期扣费收益率'],'不利':old['行业入场研究观察期最大不利幅度'],'有利':old['行业入场研究观察期最大有利幅度']}
                if h==10 and 费用==.001:标签全[名]=值
                for 区,掩码 in 区间.items():
                    统计.append({'方案':名,'区间':区,'观察期':h,'每边费用':费用,**选择['阶段_汇总'](值['收益'],值['不利'],值['有利'],信号,掩码)})
    表=pd.DataFrame(统计);表.to_csv(阶段_输出/'三项机制同口径比较_V10.csv',index=False,encoding='utf-8-sig')
    区块=[]
    for 区,时间 in 区间.items():
        日历=np.flatnonzero(时间)
        for 块长 in [20,40]:
            rng=np.random.default_rng(39);抽=[]
            for 年 in sorted(set(日期[日历].astype('U4'))):
                日=日历[np.char.startswith(日期[日历],年)];b=min(块长,len(日))
                开始=rng.integers(0,len(日)-b+1,size=(2000,int(np.ceil(len(日)/b))))
                抽.append(日[(开始[:,:,None]+np.arange(b)).reshape(2000,-1)[:,:len(日)]])
            抽=np.concatenate(抽,axis=1);均={};赢={}
            for 名,信号 in 样本.items():
                r=标签全[名]['收益'];a=信号&np.isfinite(r);n=a.sum(axis=0)[抽].sum(axis=1)
                with np.errstate(divide='ignore',invalid='ignore'):
                    均[名]=np.where(a,r,0).sum(axis=0)[抽].sum(axis=1)/n
                    赢[名]=(a&(r>0)).sum(axis=0)[抽].sum(axis=1)/n
            for 名 in 样本:
                for 指标,值 in [('胜率',赢[名]),('相对V07均值差',均[名]-均['冻结V07'])]:
                    v=值[np.isfinite(值)];lo,hi=np.quantile(v,[.025,.975])
                    区块.append({'方案':名,'区间':区,'块长':块长,'指标':指标,'下界':lo,'上界':hi,'有效次数':len(v)})
    pd.DataFrame(区块).to_csv(阶段_输出/'日期区块不确定性_V10.csv',index=False,encoding='utf-8-sig')
    旧清单=阶段_目录/'入场验证结果_V07b/冻结入场清单_V07.csv'
    assert hashlib.sha256(旧清单.read_bytes()).hexdigest()==元['V07清单文件SHA256']
    记录={'最终推荐':'保持冻结V07，三个经济假设均未通过晋级门槛',
          '达到60%目标':False,'新时间段2023至2025收益是否读取':False,
          '主库重叠价格核对':{'OHLC数值项':int(x['OHLC'].size),'不同项':0,'最大绝对差':0},
          '限价原始事件独立订单核验':int(x['基线原始'].sum()),
          'V07冻结清单SHA256':hashlib.sha256(旧清单.read_bytes()).hexdigest(),
          '协议SHA256':hashlib.sha256((阶段_目录/'39_申万一级行业正簇成份结构研究_10_经济假设与验证协议_V10.md').read_bytes()).hexdigest(),
          '停止原因':'三项经济假设按证据顺序提出并被历史验证否定，完成预登记停止边界；不组合失败规则',
          '底座策略变更':False,'数据库写入次数':0}
    (阶段_输出/'最终核验与决策_V10.json').write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    print(表[(表['区间']=='原主评价2018至2022')&(表['观察期']==10)&(表['每边费用']==.001)].to_string(index=False))
    return 元,x,标签,触及,买价


def 阶段_绘图(元,x,标签,触及,买价):
    from PyQt6.QtGui import QGuiApplication,QImage,QPainter
    from PyQt6.QtSvg import QSvgRenderer
    from PyQt6.QtCore import QByteArray
    app=QGuiApplication.instance() or QGuiApplication([])
    日期=元['日期'];r=标签[10,.001]['行业入场研究观察期扣费收益率']
    历史=x['基线保留'].copy();历史[:,:日期.index('2021-01-04')]=False;历史[:,-20:]=False
    案例=[]
    for 条件 in [历史&~触及&(r>0),历史&触及&(r<0)]:
        对=sorted(zip(*np.where(条件)),key=lambda it:r[it]);案例.append(对[len(对)//2])
    with np.load(阶段_输出/'窗口滚出与新增强势_特征_V10.npz') as f:
        新增=f['行业入场机制最近五日相对新增收益'];滚出=f['行业入场机制五日前滚出区间相对收益']
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="1010" viewBox="0 0 1640 1010">',
           '<rect width="1640" height="1010" fill="#f5f7fa"/>','<g font-family="Microsoft YaHei" fill="#223047">']
    def 文(tx,ty,s,size=16,color='#223047'):
        parts.append(f'<text x="{tx}" y="{ty}" font-size="{size}" fill="{color}">{escape(str(s))}</text>')
    def 线(x1,y1,x2,y2,color='#d7dde5',dash=''):
        parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="1"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    文(32,35,'V07经济假设诊断：低价等买，可能错过直接上涨，也可能接到回落',24)
    文(32,64,'事后解释图：分别取2021—2022“未成交盈利组”和“成交亏损组”的中间事件；不据图重新调参数。',15,'#5d6d80')
    图例=[]
    for col,(i,t) in enumerate(案例):
        left=32+col*810;px=left+62;pw=710;start=t-20;end=t+16;inds=np.arange(start,end)
        xx=lambda k:px+(k-start)/(end-start-1)*pw
        parts.append(f'<rect x="{left}" y="86" width="785" height="893" rx="10" fill="white"/>')
        name=元['行业'][i]['行业名称'];title='未等到回落，错过盈利' if col==0 else '限价成交，后续仍下跌'
        文(left+18,116,title+'｜'+name,20)
        文(left+18,145,f'信号 {日期[t]} → 原入场 {日期[t+1]}；原10日净收益 {r[i,t]:+.2%}',14)
        prices=x['OHLC'][i,start:end];ema=pd.Series(x['OHLC'][i,:,3]).ewm(span=60,adjust=False).mean().to_numpy()
        low=min(prices[:,2].min(),ema[start:end].min());high=max(prices[:,1].max(),ema[start:end].max());pad=(high-low)*.08;low-=pad;high+=pad
        yy=lambda v:440-(v-low)/(high-low)*270
        for v in np.linspace(low,high,5):线(px,yy(v),px+pw,yy(v));文(left+5,yy(v)+5,f'{v:.0f}',12,'#65748a')
        for k,(o,h,l,c) in zip(inds,prices):
            color='#c74742' if c>=o else '#29896a';线(xx(k),yy(h),xx(k),yy(l),color)
            y=min(yy(o),yy(c));height=max(1,abs(yy(o)-yy(c)))
            parts.append(f'<rect x="{xx(k)-5:.2f}" y="{y:.2f}" width="10" height="{height:.2f}" fill="{color}"/>')
        def 路径(vals,yfun,color):
            pts=' '.join(f'{xx(k):.2f},{yfun(v):.2f}' for k,v in zip(inds,vals[start:end]) if np.isfinite(v))
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
        路径(ema,yy,'#cb69aa');limit=x['OHLC'][i,t,3]
        线(xx(t),yy(limit),px+pw,yy(limit),'#d58e24','5 4')
        文(px,166,'粉线：EMA60；橙虚线：预定最高买价；紫三角：原次日开盘买点',12)
        qx=xx(t+1);qy=yy(x['OHLC'][i,t+1,0])
        parts.append(f'<polygon points="{qx},{qy-9} {qx-7},{qy+5} {qx+7},{qy+5}" fill="#763dc2"/>')
        for top,bottom in [(170,440),(500,645),(722,875)]:线(xx(t),top,xx(t),bottom,'#758092','4 4')
        文(left+18,478,'排名改善的来源：近5日新增相对收益与滚出收益',15)
        a=100*新增[i];b=100*滚出[i];vmin=min(a[start:end].min(),b[start:end].min(),0);vmax=max(a[start:end].max(),b[start:end].max(),0)
        pad=max((vmax-vmin)*.1,.01);vmin-=pad;vmax+=pad
        y2=lambda v:645-(v-vmin)/(vmax-vmin)*135
        for v in np.linspace(vmin,vmax,4):线(px,y2(v),px+pw,y2(v));文(left+5,y2(v)+5,f'{v:.1f}%',11,'#65748a')
        路径(a,y2,'#3274a9');路径(b,y2,'#d18a2c');线(px,y2(0),px+pw,y2(0),'#738295','3 3')
        文(px,671,'蓝：新近相对表现；橙：滚出窗口的旧表现',12)
        文(left+18,709,'24日质量分：改善也不等于接下来必然上涨',15)
        q=x['质量分'][i];vmin=min(q[start:end].min(),0);vmax=max(q[start:end].max(),0);pad=max((vmax-vmin)*.08,.05);vmin-=pad;vmax+=pad
        y3=lambda v:875-(v-vmin)/(vmax-vmin)*140
        for v in np.linspace(vmin,vmax,4):线(px,y3(v),px+pw,y3(v));文(left+5,y3(v)+5,f'{v:.1f}',11,'#65748a')
        路径(q,y3,'#3274a9');线(px,y3(0),px+pw,y3(0),'#738295','3 3')
        for k in [start,t,t+10,end-1]:文(xx(k)-35,902,日期[k][5:],12,'#65748a')
        nret=float(x['OHLC'][i,t+10,3]*.999/(买价[i,t]*1.001)-1) if 触及[i,t] else None
        文(left+18,937,f'预定价 {limit:.2f}；次日开 {x["OHLC"][i,t+1,0]:.2f}；次日低 {x["OHLC"][i,t+1,2]:.2f}',14)
        文(left+18,963,'结果：未成交，放弃该买点' if nret is None else f'结果：模拟成交价 {买价[i,t]:.2f}；10日净收益 {nret:+.2%}',14)
        图例.append({'行业':name,'信号日期':日期[t],'原买入日期':日期[t+1],'原十日净收益':float(r[i,t]),'限价成交':bool(触及[i,t]),'限价十日净收益':nret})
    parts+=['</g></svg>'];svg=''.join(parts)
    path=阶段_输出/'经济假设成功失败K线对照_V10.svg';path.write_text(svg,encoding='utf-8')
    renderer=QSvgRenderer(QByteArray(svg.encode('utf-8')));assert renderer.isValid()
    img=QImage(1640,1010,QImage.Format.Format_ARGB32);img.fill(0xffffffff)
    painter=QPainter(img);renderer.render(painter);painter.end();assert img.save(str(path.with_suffix('.png')))
    (阶段_输出/'图例案例_V10.json').write_text(json.dumps(图例,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(图例,ensure_ascii=False,indent=2))


if __name__=='__main__':阶段_绘图(*阶段_复核交付())
