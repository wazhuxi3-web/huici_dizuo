"""V09事前特征准备：原始主库只读，所有指标仅使用信号日及以前。"""
from pathlib import Path
import ast
import hashlib
import json
import runpy
import numpy as np
import pandas as pd

阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场优化探索结果_V09'
阶段_输出.mkdir(exist_ok=True)
阶段_界面目录 = 阶段_目录.parent / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_V30'


def 阶段_计算():
    准备 = runpy.run_path(str(阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V03.py'))
    元 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = 元['日期']; 行业 = 元['行业']; 代码 = [项['行业代码'] for 项 in 行业]
    数据 = 准备['阶段_读取']()
    行情 = np.asarray([数据['数据'][码]['OHLC'] for 码 in 代码], float)
    收盘 = 行情[:, :, 3]
    with np.load(阶段_目录 / '入场验证结果_V07b/入场特征与事件_V07.npz') as 文件:
        基线 = {名: 文件[名] for 名 in 文件.files}
    with np.load(阶段_目录 / '入场验证结果_V03/入场特征与事件_V03.npz') as 文件:
        动量 = 文件['既有/官方行业二十五日对数价格回归动量分数']
    # 直接复用底座函数源码，避免载入Qt界面或另写ATR公式。
    来源 = 阶段_界面目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_02_V30.py'
    树 = ast.parse(来源.read_text(encoding='utf-8'))
    函数 = next(n for n in 树.body if isinstance(n, ast.FunctionDef) and n.name == '阶段_计算实体与波动率异常')
    环境 = {'np': np}
    exec(compile(ast.Module(body=[函数], type_ignores=[]), str(来源), 'exec'), 环境)
    资金模块 = runpy.run_path(str(阶段_界面目录 / '90_辅助工具_资金流向读取_V31.py'))
    特征 = {'OHLC': 行情, '基线原始': 基线['规格/新口径V07入场规则/原始'],
           '基线保留': 基线['规格/新口径V07入场规则/保留'], '动量原始水平': 动量}
    实体 = []; 波幅 = []; 资金 = {名: [] for 名 in 资金模块['阶段_曲线'] + ['资金数据覆盖率']}
    for i, 码 in enumerate(代码):
        日 = 环境['阶段_计算实体与波动率异常']({'日期': 日期, 'OHLC': 行情[i], '日记录': {}})['日记录']
        实体.append(日['官方行业二十交易日有方向实体异常值'])
        波幅.append(日['官方行业二十交易日波动率比率'])
        值 = 资金模块['阶段_读取资金'](码, 日期)
        for 名 in 资金:
            资金[名].append(值[名])
        print(f'特征准备 {i+1}/31 {码}', flush=True)
    特征['官方行业二十交易日有方向实体异常值'] = np.asarray(实体, float)
    特征['官方行业二十交易日波动率比率'] = np.asarray(波幅, float)
    for 名, 值 in 资金.items():
        特征['资金/' + 名] = np.asarray(值, float)
    def 滚动(值, n):
        return pd.DataFrame(值.T).rolling(n, min_periods=n).sum().to_numpy().T
    特征['行业入场探索五日加权净流入合计'] = 滚动(特征['资金/净流入净额'], 5)
    特征['行业入场探索五日大额加权净流入合计'] = 滚动(特征['资金/大单净流入'] + 特征['资金/特大单净流入'], 5)
    特征['行业入场探索五日小额加权净流入合计'] = 滚动(特征['资金/小单净流入'] + 特征['资金/中单净流入'], 5)
    for n, 中文 in [(5, '五'), (20, '二十'), (60, '六十')]:
        名 = f'行业入场探索{中文}日原始价格乖离率'
        特征[名] = 收盘 / (滚动(收盘, n) / n) - 1
        特征[名 + '历史第七十五百分位值'] = pd.DataFrame(特征[名].T).shift(1).rolling(252, min_periods=200).quantile(.75).to_numpy().T
    特征['行业入场探索前五日平均波幅比率'] = pd.DataFrame(特征['官方行业二十交易日波动率比率'].T).shift(1).rolling(5, min_periods=5).mean().to_numpy().T
    涨幅 = 收盘 / 准备['阶段_滞后'](收盘, 20) - 1
    市场 = np.where(np.isfinite(涨幅).all(axis=0), (涨幅 > 0).mean(axis=0), np.nan)
    特征['行业入场探索市场二十日上涨行业比例'] = np.broadcast_to(市场, 收盘.shape).copy()
    均线 = 基线['官方行业价格六十日指数移动平均值']
    成熟 = np.isfinite(pd.DataFrame(收盘.T).rolling(60, min_periods=60).mean().to_numpy().T).all(axis=0)
    市场均线 = np.where(成熟 & np.isfinite(均线).all(axis=0), (收盘 >= 均线).mean(axis=0), np.nan)
    特征['行业入场探索市场站上价格六十日指数均线比例'] = np.broadcast_to(市场均线, 收盘.shape).copy()
    质量 = 基线['官方行业二十四交易日风险调整趋势质量分数']
    特征['行业入场探索二十四日质量分单日变化'] = 质量 - 准备['阶段_滞后'](质量)
    特征['行业入场探索前二十日最高收盘价'] = pd.DataFrame(收盘.T).shift(1).rolling(20, min_periods=20).max().to_numpy().T
    特征['质量分'] = 质量
    np.savez_compressed(阶段_输出 / '探索输入特征_V09.npz', **特征)
    清单文件 = 阶段_目录 / '入场验证结果_V07b/冻结入场清单_V07.csv'
    记录 = {'日期': 日期, '行业': 行业, 'V07清单文件SHA256': hashlib.sha256(清单文件.read_bytes()).hexdigest(),
          '协议SHA256': hashlib.sha256((阶段_目录 / '39_申万一级行业正簇成份结构研究_10_公式与验证协议_V09.md').read_bytes()).hexdigest(),
          '资金实现SHA256': hashlib.sha256((阶段_界面目录 / '90_辅助工具_资金流向读取_V31.py').read_bytes()).hexdigest(),
          '股票主库': r'E:\学习\交易\stock_data\stock_data.db', '成分主库': r'D:\data\plate_data.db', '数据库写入次数': 0}
    (阶段_输出 / '输入登记_V09.json').write_text(json.dumps(记录, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    阶段_计算()
