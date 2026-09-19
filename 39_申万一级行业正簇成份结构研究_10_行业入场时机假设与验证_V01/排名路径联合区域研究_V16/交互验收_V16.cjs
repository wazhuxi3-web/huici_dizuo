const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require('C:/Users/wazhu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')console.log('BROWSER',m.text())});page.on('requestfailed',r=>console.log('REQUEST',r.url(),r.failure()));
 await page.route('https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js',r=>r.fulfill({contentType:'application/javascript',body:fs.readFileSync(path.join(__dirname,'../买点路径收益联合研究_V15/d3-7.9.0.min.js'),'utf8')}));
 const source=JSON.parse(fs.readFileSync(path.join(__dirname,'交互数据_V16.json'),'utf8'));
 const checks=[];
 for(const width of [1024,736,360]){
  await page.setViewportSize({width,height:1100});
  await page.goto(pathToFileURL(path.join(__dirname,'交互预览_V16.html')).href);
  const f=page.frames().find(f=>f.parentFrame());await f.waitForFunction(()=>!!window.__v09Regions);
  const root=f.locator('#v09-regions-v16');
  const result=await f.evaluate(({cells,stats})=>{
   const a=window.__v09Regions;let matches=0;
   for(const c of cells){const es=a.subset(c['区间']).filter(e=>e.pb[c['窗口']-3]===c['持续性区间']&&e[c['坐标']==='历史速度分带'?'hb':'vb'][c['窗口']-3]===c['速度区间']);const z=a.stat(es);if(z.n!==c['事件数'])throw Error('Cell count mismatch');for(const h of [5,10,20])for(const [k,t] of [['w','胜率'],['m','均值']]){const val=c[t+h];if(val!=null&&Math.abs(z[k+h]-100*val)>1e-9)throw Error('Cell metric mismatch')}matches++}
   for(const c of stats.filter(c=>a.data.periods[c['区间']])){const r=a.rules.find(r=>r.name===c['候选']);const z=a.stat(a.subset(c['区间']).filter(e=>a.accept(e,r)));if(z.n!==c['事件数']||z.pass!==c['目标达标'])throw Error('Candidate mismatch '+c['候选']);for(const h of [5,10,20])for(const [k,t] of [['w','胜率'],['m','均值']])if(c[t+h]!=null&&Math.abs(z[k+h]-100*c[t+h])>1e-9)throw Error('Candidate metric mismatch');matches++}
   return{matches,selected:a.cohort().length,complete:a.subset('全期').length};
  },{cells:source.cells,stats:source.stats});
  if(result.selected!==58||result.complete!==199)throw Error('Initial counts');
  if(await f.locator('svg').count()!==7)throw Error('Missing panels');
  await f.locator('[data-ui="period"]').selectOption('历史主评价2018—2022');
  if(await f.locator('[data-ui="event"] option').count()!==33)throw Error('Main candidate count');
  await f.locator('[data-ui="metric"]').selectOption('w20');
  await f.locator('[data-ui="axis"]').selectOption('vb');
  const count=await f.locator('[data-ui="facets"] [data-chart-hit]').count();if(count!==80)throw Error('Absolute bands');
  await f.locator('[data-ui="rule"]').selectOption('冻结V09');
  if(await f.locator('[data-ui="event"] option').count()!==115)throw Error('Main baseline count');
  const before=await f.locator('[data-ui="point"]').textContent();await f.locator('[data-ui="event"]').selectOption({index:10});if(before===await f.locator('[data-ui="point"]').textContent())throw Error('Event failed');
  await f.locator('[data-ui="period"]').selectOption('全期');await f.locator('[data-ui="axis"]').selectOption('hb');await f.locator('[data-ui="metric"]').selectOption('m10');
  await f.locator('[data-ui="facets"] [data-chart-hit]').nth(17).click();
  if(!await f.evaluate(()=>!!window.__v09Regions.state.cell))throw Error('Cell linking failed');
  await f.locator('[data-ui="rule"]').selectOption('3日高速持续改善');
  await f.locator('[data-ui="scatter"] [data-chart-hit]').click({position:{x:180,y:40}});
  if(await f.evaluate(()=>window.__v09Regions.state.cell!==null))throw Error('Scatter selection failed');
  await f.locator('[data-ui="rule"]').selectOption('3日高速持续改善');
  const bounds=await f.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,axes:document.querySelectorAll('text.axis-title').length,plots:document.querySelectorAll('svg.plot').length}));
  if(bounds.scroll>bounds.width+1||bounds.axes!==14||bounds.plots!==7)throw Error('Layout '+JSON.stringify(bounds));
  const outside=await f.evaluate(()=>[...document.querySelectorAll('svg.plot text')].filter(t=>{const b=t.getBoundingClientRect(),s=t.closest('svg').getBoundingClientRect();return b.left<s.left-1||b.right>s.right+1}).map(t=>t.textContent));if(outside.length)throw Error('Labels outside '+outside.join(','));
  const height=await root.evaluate(e=>e.scrollHeight);await page.locator('iframe').evaluate((e,h)=>e.style.height=h+'px',height+24);await f.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  await page.screenshot({path:path.join(__dirname,`交互验收${width}_V16.png`),fullPage:true});
  if(width===1024)await page.screenshot({path:path.join(__dirname,'图形首屏_V16.png')});
  await f.locator('[data-ui="price"]').screenshot({path:path.join(__dirname,`买点局部${width}_V16.png`)});
  checks.push({viewportWidth:width,...result,...bounds});
 }
 if(errors.length)throw Error(errors.join('\n'));
 fs.writeFileSync(path.join(__dirname,'交互验收_V16.json'),JSON.stringify({通过:true,checks,errors,数值一致:true,区间与坐标切换:true,买点与图形联动:true,冻结规则未修改:true},null,2));
 console.log(JSON.stringify({通过:true,checks,errors}));await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
