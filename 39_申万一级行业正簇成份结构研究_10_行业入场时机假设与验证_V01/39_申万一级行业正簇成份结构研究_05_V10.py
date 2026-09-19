"""建立一次或复核V10冻结资产指纹；只读项目资产，不连接数据库。"""
from pathlib import Path
import hashlib
import json


阶段_目录 = Path(__file__).resolve().parent
阶段_输出 = 阶段_目录 / '入场验证结果_V10'
阶段_清单 = 阶段_输出 / 'V10冻结资产清单.json'
阶段_资产 = [
    阶段_目录 / '39_申万一级行业正簇成份结构研究_03_V10.py',
    阶段_目录 / '39_申万一级行业正簇成份结构研究_04_V10.py',
    阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V10买入规则公式与验证协议.md',
    阶段_目录 / '39_申万一级行业正簇成份结构研究_10_V09与新版V10回测比较.md',
    阶段_目录 / '39_申万一级行业正簇成份结构研究_10_入场规则冻结记录_V10.md',
    *[阶段_输出 / 名 for 名 in [
        '冻结入场清单_V10.csv', '入场清单_V10.csv', '入场清单备份_V10.csv',
        '入场清单核对_V10.json', '入场信号当时条件_V10.csv', '入场特征与事件_V10.npz',
        '全部入场事件与评价_V10.csv.gz', '匹配对照明细_V10.json',
        'V09与V10同口径比较_V10.csv', 'V10回测结果.json', 'V10独立复核.json',
    ]],
]


def 阶段_哈希(路径):
    return hashlib.sha256(路径.read_bytes()).hexdigest()


def 阶段_运行():
    缺失 = [str(路径.relative_to(阶段_目录)) for 路径 in 阶段_资产 if not 路径.is_file()]
    if 缺失:
        raise FileNotFoundError('冻结资产缺失：' + '、'.join(缺失))
    当前 = {str(路径.relative_to(阶段_目录)).replace('\\', '/'): 阶段_哈希(路径) for 路径 in 阶段_资产}
    if 阶段_清单.exists():
        登记 = json.loads(阶段_清单.read_text(encoding='utf-8'))
        assert 登记['冻结状态'] == '用户已确认冻结' and 登记['冻结日期'] == '2026-09-17'
        assert 登记['资产SHA256'] == 当前, 'V10冻结资产指纹发生变化'
        模式 = '复核既有冻结清单'
    else:
        登记 = {
            '版本': 'V10', '冻结状态': '用户已确认冻结', '冻结日期': '2026-09-17',
            '冻结规格': '六十日回归动量排名与二十四日质量V10入场规则',
            '冻结入场点数': 91, '数据库连接次数': 0, '资产SHA256': 当前,
        }
        阶段_清单.write_text(json.dumps(登记, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        模式 = '建立冻结清单'
    print(json.dumps({'通过': True, '模式': 模式, '冻结资产数': len(当前), '冻结入场点数': 91}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
