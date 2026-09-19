const fs=require('fs');
const path=require('path');
const {chromium}=require('C:/Users/wazhu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
const source='C:/Users/wazhu/.codex/visualizations/2026/09/05/01a070b0-db2c-7b51-b4ed-604f8d7aff10/rank-path-persistence.html';
const fragment=fs.readFileSync(source,'utf8');
if(fragment.includes('\\"')||fragment.includes('\\n'))throw new Error('Fragment escaping');
const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(String(e)));
const css=':root{--foreground:#273341;--background:white;--border:#ccd3d9;--destructive:#b32222;--viz-series-1:#3975b9}*{box-sizing:border-box}body{margin:12px;font:14px "Microsoft YaHei",sans-serif;color:var(--foreground)}h3{font-size:18px;font-weight:500}.form-label{display:block}.form-control,.form-select{width:100%;font:inherit;padding:6px}.viz-controls{display:flex;flex-wrap:wrap;gap:12px}.table{border-collapse:collapse;width:100%}.table th,.table td{text-align:left;padding:7px 5px;border-bottom:1px solid var(--border);font-weight:400}.table .text-end{text-align:right}.table .text-center{text-align:center}.table-responsive{overflow-x:auto}.text-small{font-size:12px}';
const checks=[];
for(const width of [736,360]){
 await page.setViewportSize({width,height:1000});
 await page.setContent(`<html><head><style>${css}</style></head><body>${fragment}</body></html>`);
 await page.waitForSelector('[data-last-scores]');
 for(const [preset,expected] of [['steady',100],['fast',100],['down',-100],['flat',0]]){
   await page.locator('[data-preset]').selectOption(preset);
   const scores=await page.locator('#rank-path-persistence-v14').getAttribute('data-last-scores');
   if(JSON.parse(scores).some(x=>Math.abs(x-expected)>1e-8))throw new Error(preset+scores);
 }
 await page.locator('[data-preset]').selectOption('mixed');
 const rows=await page.locator('[data-metrics] tr').allTextContents();
 if(rows.length!==4)throw new Error('Missing window');
 await page.locator('[data-inputs] input').first().fill('32');
 if(!(await page.locator('[data-error]').textContent()).includes('1—31'))throw new Error('Invalid rank missed');
 await page.locator('[data-preset]').selectOption('mixed');
 const bounds=await page.evaluate(()=>({width:innerWidth,body:document.documentElement.scrollWidth,svg:document.querySelector('svg').getBoundingClientRect().width}));
 if(bounds.body>width+1)throw new Error('Overflow '+JSON.stringify(bounds));
 await page.screenshot({path:path.join(__dirname,`指标交互验收${width}_V14.png`),fullPage:true});
 checks.push({width,rows,bounds});
}
if(errors.length)throw new Error(errors.join('\n'));
fs.writeFileSync(path.join(__dirname,'指标交互验收_V14.json'),JSON.stringify({checks,errors,primaryInteractionVerified:true},null,2));
console.log(JSON.stringify({widths:[736,360],fourWindows:true,presetsVerified:true,invalidRankVerified:true,pageErrors:errors}));
await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
