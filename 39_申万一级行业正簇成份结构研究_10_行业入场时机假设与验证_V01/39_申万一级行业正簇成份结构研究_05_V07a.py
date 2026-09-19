"""生成V07双条件冻结入场清单；只读既有结果，不连接数据库。"""
from pathlib import Path
import hashlib
import json
import pandas as pd


阶段_目录 = Path(__file__).resolve().parent
阶段_结果 = 阶段_目录 / '入场验证结果_V07a'


def 阶段_运行():
    决策 = json.loads((阶段_结果 / 'V07选择与验收.json').read_text(encoding='utf-8'))
    assert 决策['规格'] == '动量与历史高质量双过滤候选'
    assert 决策['冻结状态'] == '用户已确认冻结'

    元数据 = json.loads((阶段_目录 / '入场验证结果_V03/事件准备记录_V03.json').read_text(encoding='utf-8'))
    日期 = 元数据['日期']
    信号 = pd.read_csv(阶段_结果 / '入场信号当时条件_V07.csv')
    清单 = 信号[信号['主评价保留']].copy()
    清单['模拟入场日期'] = [日期[int(t) + 1] for t in 清单['日期索引']]
    清单 = 清单[['行业代码', '行业名称', '信号日期', '模拟入场日期', '行业索引', '日期索引']].sort_values(
        ['信号日期', '行业代码'], kind='stable').reset_index(drop=True)
    assert len(清单) == 202
    assert not 清单.duplicated(['行业代码', '信号日期']).any()

    规范文本 = ''.join(
        f"{行.行业代码},{行.信号日期},{行.模拟入场日期}\n"
        for 行 in 清单.itertuples(index=False)
    ).encode('utf-8')
    摘要 = hashlib.sha256(规范文本).hexdigest()
    清单.to_csv(阶段_结果 / '冻结入场清单_V07.csv', index=False, encoding='utf-8-sig', lineterminator='\n')
    记录 = {
        '版本': 'V07',
        '正式规格': 决策['规格'],
        '冻结日期': 决策['冻结日期'],
        '冻结入场数': len(清单),
        '唯一键': ['行业代码', '信号日期'],
        '规范哈希字段': ['行业代码', '信号日期', '模拟入场日期'],
        '规范文本SHA256': 摘要,
        '数据库连接次数': 0,
    }
    (阶段_结果 / '冻结入场清单核对_V07.json').write_text(
        json.dumps(记录, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(记录, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    阶段_运行()
