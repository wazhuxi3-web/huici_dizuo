"""生成V15a离线交互图，并更新Sites沙盒页面中的可视化正文。"""
from pathlib import Path
import html

根目录 = Path(__file__).resolve().parents[1]
目录 = Path(__file__).resolve().parent
输出 = 目录 / '买点路径收益联合研究_V15a'
原输出 = 目录 / '买点路径收益联合研究_V15'
展示 = Path('C:/Users/wazhu/.codex/visualizations/2026/09/05/01a070b0-db2c-7b51-b4ed-604f8d7aff10/v09-path-returns.html')
站点页 = 根目录 / 'v09-path-returns-site/dist/index.html'

数据 = (输出 / '交互数据_V15a.json').read_text(encoding='utf-8')
模板 = (目录 / '买点路径收益联合展示模板_V15a.html').read_text(encoding='utf-8')
图表库 = (原输出 / 'd3-7.9.0.min.js').read_text(encoding='utf-8')
正文 = 模板.replace('__V15A_DATA__', 数据).replace(
    '<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script>',
    '<script>' + 图表库 + '</script>',
)
展示.write_text(正文, encoding='utf-8')
assert 展示.stat().st_size < 1_300_000

# 只替换既有沙盒iframe中的业务可视化，外层CSP、sandbox和主题桥接保持原样。
外层 = 站点页.read_text(encoding='utf-8')
标记 = '&lt;div id=&quot;v09-path-returns-v15a&quot;&gt;'
if 标记 not in 外层:
    标记 = '&lt;div id=&quot;v09-path-returns-v15&quot;&gt;'
起点 = 外层.index(标记)
iframe终点 = 外层.index('"></iframe>', 起点)
终点 = 外层.rfind('&lt;/script&gt;', 起点, iframe终点) + len('&lt;/script&gt;')
assert 起点 >= 0 and 终点 > 起点
while 终点 < len(外层) and 外层[终点] in '\r\n':
    终点 += 1
新外层 = 外层[:起点] + html.escape(正文.rstrip('\r\n'), quote=True) + '\n\n' + 外层[终点:]
new_count = 新外层.count('sandbox="allow-scripts"')
assert new_count == 1
assert 新外层.count('Content-Security-Policy') == 外层.count('Content-Security-Policy')
站点页.write_text(新外层, encoding='utf-8')
print({'离线图': str(展示), '站点页': str(站点页), '字节': 站点页.stat().st_size, 'sandbox': new_count})
