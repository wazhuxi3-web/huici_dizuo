"""冻结并核验V16、V17两轮排名模式研究资产。"""
from pathlib import Path
import hashlib
import json
import sys

阶段_目录 = Path(__file__).resolve().parent
阶段_冻结目录 = 阶段_目录 / '排名模式两轮研究冻结_V17'
阶段_清单路径 = 阶段_冻结目录 / '冻结资产清单_V17.json'

阶段_单文件 = [
    '39_申万一级行业正簇成份结构研究_10_排名路径联合区域研究协议_V16.md',
    '39_申万一级行业正簇成份结构研究_10_窗口与速度交互补充协议_V17.md',
    '39_申万一级行业正簇成份结构研究_35_V16.py',
    '39_申万一级行业正簇成份结构研究_36_V16.py',
    '39_申万一级行业正簇成份结构研究_37_V16.py',
    '39_申万一级行业正簇成份结构研究_38_V17.py',
    '39_申万一级行业正簇成份结构研究_39_V17.py',
    '39_申万一级行业正簇成份结构研究_40_V17.py',
    '39_申万一级行业正簇成份结构研究_10_排名模式两轮研究冻结记录_V17.md',
    '排名路径联合区域展示模板_V16.html',
    '窗口速度交互图模板_V17.html',
]
阶段_结果目录 = ['排名路径联合区域研究_V16', '窗口与速度交互补充研究_V17']
阶段_外部展示 = Path('C:/Users/wazhu/.codex/visualizations/2026/09/05/01a070b0-db2c-7b51-b4ed-604f8d7aff10/v09-path-regions.html')


def 阶段_摘要(路径):
    数据 = 路径.read_bytes()
    return {'字节数': len(数据), 'SHA256': hashlib.sha256(数据).hexdigest()}


def 阶段_收集():
    文件 = []
    for 相对 in 阶段_单文件:
        路径 = 阶段_目录 / 相对
        assert 路径.is_file(), 相对
        文件.append({'路径': 相对.replace('\\', '/'), **阶段_摘要(路径)})
    for 目录名 in 阶段_结果目录:
        for 路径 in sorted((阶段_目录 / 目录名).rglob('*')):
            if 路径.is_file():
                相对 = 路径.relative_to(阶段_目录).as_posix()
                文件.append({'路径': 相对, **阶段_摘要(路径)})
    assert 阶段_外部展示.is_file()
    外部 = {'路径': str(阶段_外部展示).replace('\\', '/'), **阶段_摘要(阶段_外部展示)}
    return 文件, 外部


def 阶段_总指纹(文件, 外部):
    规范 = json.dumps({'项目内资产': 文件, '外部交互展示': 外部}, ensure_ascii=False,
                       sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(规范).hexdigest()


def 阶段_核验():
    冻结 = json.loads(阶段_清单路径.read_text(encoding='utf-8'))
    当前文件, 当前外部 = 阶段_收集()
    assert 当前文件 == 冻结['项目内资产'], '项目内冻结资产内容、数量或顺序发生变化'
    assert 当前外部 == 冻结['外部交互展示'], 'V16外部交互展示发生变化'
    assert 阶段_总指纹(当前文件, 当前外部) == 冻结['冻结总指纹SHA256']
    return {'通过': True, '项目内文件数': len(当前文件),
            '外部展示文件数': 1, '冻结总指纹SHA256': 冻结['冻结总指纹SHA256']}


def 阶段_运行():
    阶段_冻结目录.mkdir(exist_ok=True)
    if 阶段_清单路径.exists() and '--初始化冻结' not in sys.argv:
        核验 = 阶段_核验()
        (阶段_冻结目录 / '冻结核验_V17.json').write_text(
            json.dumps(核验, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(核验, ensure_ascii=False))
        return
    文件, 外部 = 阶段_收集()
    清单 = {
        '冻结状态': '用户已确认冻结',
        '冻结日期': '2026-09-17',
        '研究阶段': '39_行业入场时机假设与验证',
        '冻结范围': ['排名路径联合区域研究V16', '窗口与速度交互补充研究V17'],
        '性质': '研究结论及证据冻结；不是正式交易规则版本升级',
        '冻结结论': {
            'V16': '3日高速持续改善是全历史综合观察候选；不替换冻结V09，不冒充独立样本外验证。',
            'V17': '窗口长短与速度偏好受P及年份影响；不新增“长窗口高速不买”过滤。',
        },
        '后续约束': [
            '不得静默覆盖、重算或改写本清单中的资产。',
            '后续新样本、不同窗口或新策略研究必须使用新的V版本和独立输出目录。',
            '引用本轮数字时必须保留样本区间、费用、评价期限和历史探索属性。',
            '如确需修正冻结资产，先登记差异、原因和影响，再由用户确认新版本；旧资产保留。',
        ],
        '项目内资产': 文件,
        '外部交互展示': 外部,
        '冻结总指纹SHA256': 阶段_总指纹(文件, 外部),
        '数据库连接次数': 0,
        '冻结V09规则修改次数': 0,
    }
    阶段_清单路径.write_text(json.dumps(清单, ensure_ascii=False, indent=2), encoding='utf-8')
    核验 = 阶段_核验()
    (阶段_冻结目录 / '冻结核验_V17.json').write_text(
        json.dumps(核验, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(核验, ensure_ascii=False))


if __name__ == '__main__':
    阶段_运行()
