"""导出既有已锁定指标及组成量；不计算待确认的入场事件或未来收益。"""
from __future__ import annotations
import ast
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np

阶段_目录 = Path(__file__).resolve().parent
阶段_根目录 = 阶段_目录.parent
阶段_输入目录 = 阶段_根目录 / '39_申万一级行业正簇成份结构研究_06_全成分大小权重分组与正簇位置研究_V01/图表数据_V07/data'
阶段_排名目录 = 阶段_根目录 / '39_申万一级行业正簇成份结构研究_09_行业多周期涨幅排名图层_V01/排名结果_V02'
阶段_公式程序 = 阶段_根目录 / '90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_V21/90_辅助工具_申万一级行业K线与研究图层可视化人工审阅_02_V21.py'
阶段_输出 = 阶段_目录 / '既有公式核对_V03'
阶段_周期 = [(20, '二十', ''), (24, '二十四', ''), (25, '二十五', ''), (60, '六十', '')]


def 阶段_主程序():
    阶段_输出.mkdir(exist_ok=True)
    证据 = json.loads((阶段_目录 / '准备证据_V01/原始输入结构核对_V01.json').read_text(encoding='utf-8'))
    for 项 in 证据['源文件']:
        assert hashlib.sha256((阶段_根目录 / 项['路径']).read_bytes()).hexdigest() == 项['SHA256']
    源文 = 阶段_公式程序.read_text(encoding='utf-8')
    函数名 = ['阶段_计算风险调整趋势质量', '阶段_计算单周期回归动量']
    函数 = [项 for 项 in ast.parse(源文).body if isinstance(项, ast.FunctionDef) and 项.name in 函数名]
    assert len(函数) == 2
    环境 = {'np': np, '阶段_质量周期': 阶段_周期}
    exec(compile(ast.Module(body=函数, type_ignores=[]), str(阶段_公式程序), 'exec'), 环境)
    清单 = json.loads((阶段_输入目录 / 'manifest.json').read_text(encoding='utf-8'))['行业']
    导出 = {'来源': '仅既有锁定公式及其组成量，无入场事件或未来收益标签', '行业': 清单, '数据': {}}
    拟合核对数 = 0
    最大拟合差 = 0.
    动量核对数 = 0
    六十日动量集 = []
    for 项 in 清单:
        代码 = 项['行业代码']
        数据 = json.loads((阶段_输入目录 / (代码 + '.json')).read_text(encoding='utf-8'))
        排名 = json.loads((阶段_排名目录 / (代码 + '.json')).read_text(encoding='utf-8'))
        if '日期' not in 导出:
            导出['日期'] = 数据['日期']
        assert 数据['日期'] == 排名['日期'] == 导出['日期']
        环境['阶段_计算风险调整趋势质量'](数据)
        日 = 数据['日记录']
        # 显式白名单，禁止原簇、未来距离等事后字段混入研究输入。
        名称 = [键 for 键 in 日 if 键.startswith(('官方行业二十日对数价格回归', '官方行业二十五日对数价格回归'))]
        名称 += ['官方行业价格指数', '全成分研究共同上方已连续日数', '全成分研究首次共同上方',
                 '全成分研究五日均线共同上方已连续日数五日指数平滑趋势值']
        名称 += [键 for 键 in 日 if any(键.startswith('官方行业' + 中文 + '交易日') for _, 中文, _ in 阶段_周期)]
        字段 = {键: 日[键] for 键 in dict.fromkeys(名称)}
        字段.update(排名['日记录'])
        拟合甲 = np.asarray(日['官方行业二十四交易日对数价格回归拟合优度'], float)
        拟合乙 = np.asarray(日['官方行业二十五日对数价格回归拟合优度'], float)
        np.testing.assert_allclose(拟合甲, 拟合乙, rtol=1e-10, atol=1e-10, equal_nan=True)
        有效 = np.isfinite(拟合甲) & np.isfinite(拟合乙)
        拟合核对数 += int(有效.sum())
        最大拟合差 = max(最大拟合差, float(np.max(np.abs(拟合甲[有效] - 拟合乙[有效]))))
        for 周期, 中文 in [(20, '二十'), (25, '二十五'), (60, '六十')]:
            结果 = 环境['阶段_计算单周期回归动量'](日['官方行业价格指数'], 周期)
            for 列, 后缀 in enumerate(['斜率', '拟合优度', '动量分数']):
                名 = '官方行业' + 中文 + '日对数价格回归' + 后缀
                if 名 in 字段:
                    np.testing.assert_allclose(np.asarray(字段[名], float), 结果[:, 列], rtol=1e-9, atol=1e-9, equal_nan=True)
                    动量核对数 += int(np.isfinite(结果[:, 列]).sum())
                else:
                    字段[名] = [float(值) if np.isfinite(值) else None for 值 in 结果[:, 列]]
            if 周期 == 60:
                六十日动量集.append(结果[:, 2])
        导出['数据'][代码] = {'OHLC': 数据['OHLC'], '日记录': 字段}
        print('既有指标核对：' + 项['行业名称'], flush=True)
    # 按V21的同日降序竞争排名定义核对；不使用未来行业表现。
    六十矩阵 = np.asarray(六十日动量集)
    for 位, 项 in enumerate(清单):
        当前 = 六十矩阵[位]
        名次 = 1 + np.sum(六十矩阵 > 当前[None, :], axis=0)
        日 = 导出['数据'][项['行业代码']]['日记录']
        日['官方行业六十日对数价格回归动量行业排名'] = [int(x) if np.isfinite(y) else None for x, y in zip(名次, 当前)]
        日['官方行业六十日对数价格回归动量有效行业数'] = np.isfinite(六十矩阵).sum(axis=0).tolist()
    目标 = 阶段_输出 / '既有指标与组成量_V03.json.gz'
    with gzip.open(目标, 'wt', encoding='utf-8') as 文件:
        json.dump(导出, 文件, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    核对 = {'通过': True, '原输入哈希核对数': len(证据['源文件']), '行业数': len(清单),
            '二十四日质量与二十五日动量拟合核对数': 拟合核对数,
            '二十四日质量与二十五日动量拟合最大差': 最大拟合差,
            '既有二十二十五日动量三组成量核对数': 动量核对数,
            '公式源SHA256': hashlib.sha256(阶段_公式程序.read_bytes()).hexdigest(),
            '程序SHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            '输出SHA256': hashlib.sha256(目标.read_bytes()).hexdigest(),
            '新入场事件计算数': 0, '未来收益标签计算数': 0, '数据库连接次数': 0}
    (阶段_输出 / '既有公式核对记录_V03.json').write_text(json.dumps(核对, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(核对, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_主程序()
