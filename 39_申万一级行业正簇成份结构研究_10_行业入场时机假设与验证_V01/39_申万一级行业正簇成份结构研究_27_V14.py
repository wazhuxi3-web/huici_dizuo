"""冻结V13原件与依赖指纹；不改变既有研究文件。"""
from pathlib import Path
import hashlib
import json
import zipfile
import runpy

目录 = Path(__file__).resolve().parent
输出 = 目录/'排名持续性研究结果_V14'
输出.mkdir(exist_ok=True)
归档 = 目录/'三日排名研究冻结存档_V13'
归档.mkdir(exist_ok=True)
清单路径 = 归档/'冻结文件清单_V13.json'
工具 = runpy.run_path(str(目录/'39_申万一级行业正簇成份结构研究_22_V12.py'))
文件集 = sorted((目录/'三日排名路径研究结果_V13').glob('*'))
文件集 += [目录/n for n in ['39_申万一级行业正簇成份结构研究_25_V13.py',
          '39_申万一级行业正簇成份结构研究_26_V13.py',
          '39_申万一级行业正簇成份结构研究_10_三日直线排名假设与验证协议_V13.md']]

def 指纹(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

清单 = {str(p.relative_to(目录)):{'SHA256':指纹(p),'字节数':p.stat().st_size} for p in 文件集 if p.is_file()}
旧元 = json.loads((目录/'三日排名路径研究结果_V13/研究启动记录_V13.json').read_text(encoding='utf-8'))
assert 工具['阶段_指纹']()==旧元['冻结文件指纹']
if 清单路径.exists():
    旧 = json.loads(清单路径.read_text(encoding='utf-8'))
    assert 旧['V13文件']==清单, '冻结后原件发生变化，禁止覆盖冻结存档'
else:
    压缩包 = 归档/'三日排名研究完整快照_V13.zip'
    with zipfile.ZipFile(压缩包,'x',compression=zipfile.ZIP_DEFLATED) as 包:
        for 相对 in 清单:
            包.write(目录/相对,arcname=相对.replace('\\','/'))
    with zipfile.ZipFile(压缩包) as 包:
        for 相对,项 in 清单.items():
            assert hashlib.sha256(包.read(相对.replace('\\','/'))).hexdigest()==项['SHA256']
    记录 = {'冻结日期':'2026-09-16','状态':'已冻结；未来研究另建版本，不覆盖原件',
            'V13文件':清单,'压缩包SHA256':指纹(压缩包),'V09及既有基线指纹':工具['阶段_指纹'](),
            '声明':'冻结的是研究结论与证据，不代表将三日连续改善批准为正式买入规则。'}
    清单路径.write_text(json.dumps(记录,ensure_ascii=False,indent=2),encoding='utf-8')
    (归档/'冻结说明_V13.md').write_text('''# 三日排名路径研究冻结 V13

按用户2026年9月16日要求，冻结上一轮V13全部研究输出、公式协议及两个研究程序，完整副本见本目录快照，逐文件SHA256见清单。冻结后不得覆盖原件；后续采用新研究版本。原V09冻结规则保持不变。

冻结结论：严格三日快速近直线样本太少，无法认定应过滤；三日连续改善在原V09买点分组上有正向线索，全期35笔10日胜率71.43%，主区间21笔76.19%，但尚未成为重新去重后的新策略。两个预登记候选均未满足采用边界。

归档文件经过逐文件解压读回校验。冻结不等于提交Git，也未变更数据库或桌面入口。
''',encoding='utf-8')
print(json.dumps({'冻结文件数':len(清单),'逐文件核对':True,'V09未变':True},ensure_ascii=False))
