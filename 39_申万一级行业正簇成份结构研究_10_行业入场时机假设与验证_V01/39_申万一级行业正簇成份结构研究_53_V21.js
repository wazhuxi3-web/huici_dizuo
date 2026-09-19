// V21交互报告浏览器验收；只读已有文件，不连接数据库。
const fs = require('fs');
const path = require('path');
const {pathToFileURL} = require('url');
const {chromium} = require('C:/Users/wazhu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const 目录 = path.join(__dirname, 'V09排名门槛合理性研究_V21');
(async () => {
  const 浏览器 = await chromium.launch({channel: 'msedge', headless: true});
  try {
    const 页 = await 浏览器.newPage({viewport: {width: 1440, height: 1050}, deviceScaleFactor: 1});
    const 错误 = [];
    页.on('pageerror', e => 错误.push(e.message));
    await 页.goto(pathToFileURL(path.join(目录, '排名门槛研究交互页_V21.html')).href);
    await 页.waitForSelector('#results tbody tr');
    const 选项 = await 页.locator('#period option').allTextContents();
    let 组合数 = 0;
    for (const 区间 of 选项) {
      await 页.locator('#period').selectOption({label: 区间});
      for (const 期限 of ['5','10','20']) {
        await 页.locator('#horizon').selectOption({label: 期限});
        if (await 页.locator('#results tbody tr').count() !== 12) throw new Error('候选表行数错误');
        if (await 页.locator('#scatter circle').count() !== 12) throw new Error('覆盖操作点数量错误');
        if (await 页.locator('#groups tbody tr').count() !== 14) throw new Error('分组表行数错误');
        const 文 = await 页.locator('#results').innerText();
        if (文.includes('NaN') || 文.includes('undefined')) throw new Error('出现无效数据显示');
        组合数++;
      }
    }
    await 页.locator('#period').selectOption({label: '历史主评价2018—2022'});
    await 页.locator('#horizon').selectOption({label:'10'});
    const 行 = await 页.locator('#results tbody tr').first().innerText();
    if (!行.includes('115') || !行.includes('54.78%') || !行.includes('0.86%')) throw new Error('V09主评价数据显示不符');
    const 图完整 = await 页.locator('figure img').evaluateAll(xs => xs.length===3 && xs.every(x=>x.complete && x.naturalWidth>0));
    if (!图完整 || 错误.length) throw new Error(JSON.stringify({图完整,错误}));
    await 页.screenshot({path: path.join(目录, '研究交互页验收截图_V21.png')});
    const 结果 = {通过:true,交互区间期限组合数:组合数,每组合候选数:12,每组合分组数:14,静态图加载数:3,浏览器脚本错误:错误};
    fs.writeFileSync(path.join(目录,'展示验收_V21.json'),JSON.stringify(结果,null,2),'utf8');
    process.stdout.write(JSON.stringify(结果)+'\n');
  } finally { await 浏览器.close(); }
})().catch(e => {process.stderr.write(e.stack+'\n');process.exit(1)});
