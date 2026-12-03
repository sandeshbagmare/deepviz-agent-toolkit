// Scoped adaptation of f1360bf:scripts/q1-capture-ts-violin.mjs and the final facet browser helper.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import * as source from '@deepviz/agent-toolkit';

const root=process.cwd(),out=process.env.Q1_OUTPUT,consumer=process.env.CONSUMER;
const require=createRequire(path.join(root,'package.json'));
const {chromium}=require('playwright');
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const save=(name,value)=>writeFile(path.join(out,name),JSON.stringify(value,null,2)+'\n',{flag:'wx'});
assert.equal(execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),process.env.SOURCE_SHA);
const entry=fileURLToPath(import.meta.resolve('@deepviz/agent-toolkit'));
assert.equal(entry,path.join(consumer,'node_modules/@deepviz/agent-toolkit/dist/index.js'));
const modules=['index','models','normalize','render','renderers','schema'];
const imports={};
for(const name of modules) {
  const packed=await readFile(path.join(path.dirname(entry),name+'.js'));
  assert.equal(hash(packed),hash(await readFile(path.join(root,'packages/deepviz/dist',name+'.js'))));
  imports[name]={sha256:hash(packed),bytes:packed.length};
}
const assets={vega:'vega/build/vega.min.js',vegaLite:'vega-lite/build/vega-lite.min.js',vegaEmbed:'vega-embed/build/vega-embed.min.js'};
const expected={
  vega:['6.4.0','8f6a3587cf8d4f42c7e08120e3eb05d067e746d554e39d2dcf52acc0bd5ba28f'],
  vegaLite:['6.5.0','83e215e84e308ee8688fa6503ba0f1cf8a3c05c0d61df2841a0b92bf86809e00'],
  vegaEmbed:['7.4.0','ce2af3455101e8c854181c62547064904b4c1f2ad5350c1dee9d7aff8119c4de'],
};
const bytes={},runtimes={};
for(const [name,file] of Object.entries(assets)) {
  bytes[name]=await readFile(path.join(root,'node_modules',file));
  const pkg=file.split('/')[0],version=JSON.parse(await readFile(path.join(root,'node_modules',pkg,'package.json'))).version;
  assert.deepEqual([version,hash(bytes[name])],expected[name]);
  runtimes[name]={version,sha256:hash(bytes[name]),bytes:bytes[name].length};
}
// Original field order, values and titles are deliberately unchanged for the eight comparisons.
const single=Array.from({length:150},(_,i)=>({latency_ms:40+(i*37)%101}));
const grouped=['api','auth','search'].flatMap((service,index)=>Array.from({length:12},(_,i)=>({latency_ms:50+40*index+i*3,service})));
const datasets=[
  {id:'single-density',title:'Latency distribution without x',rows:single,groups:1,input:{}},
  {id:'inferred-category',title:'Latency distribution by inferred service',rows:grouped,groups:3,input:{}},
  {id:'explicit-category',title:'Latency distribution by explicit service',rows:grouped,groups:3,input:{x:'service'}},
];
await save('fixtures.json',datasets);
const manifest={sourceSha:process.env.SOURCE_SHA,workflowSha:process.env.WORKFLOW_SHA,node:process.version,
  playwright:require('playwright/package.json').version,entry,imports,runtimes,cases:[],
  baselineEvidence:'3fd8b726968ae152f39be771b7d7c889b5d657af',helperSource:'f1360bf296cdfe89cfbfaae3458f464afdb28131',
  routing:'original loopback HTTP server; pinned local runtime bytes; non-loopback requests blocked; no CDN/SRI certification'};
assert.equal(manifest.playwright,'1.65.1');
let html='';
const server=createServer((request,response)=>{
  if(request.url==='/') {response.writeHead(200,{'content-type':'text/html; charset=utf-8'});response.end(html);return;}
  const name=Object.keys(assets).find(key=>request.url===`/assets/${key}`);
  if(name) {response.writeHead(200,{'content-type':'text/javascript'});response.end(bytes[name]);return;}
  response.writeHead(request.url==='/favicon.ico'?204:404).end();
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const base=`http://127.0.0.1:${server.address().port}`;
const localAssets=Object.fromEntries(Object.keys(assets).map(name=>[name,`${base}/assets/${name}`]));
const browser=await chromium.launch({headless:true});
manifest.chromium=browser.version();
await mkdir(path.join(out,'shots'));
await mkdir(path.join(out,'raw'));
try {
  for(const dataset of datasets) for(const theme of ['light','dark']) for(const width of [900,240]) {
    const id=`typescript-vega-violin-no-x-${dataset.id}-${theme}-${width}`;
    const item={id,theme,chartWidth:width,viewport:[width+40,900],inputRows:dataset.rows.length,
      baseline:dataset.id==='explicit-category'?null:`release-fix-visual-qa/pr-163-no-x/shots/${id}.png`,
      console:[],consoleErrors:[],pageErrors:[],failedRequests:[],requests:[],responses:[],unexpected:[]};
    const page=await browser.newPage({viewport:{width:width+40,height:900},deviceScaleFactor:1,serviceWorkers:'block'});
    page.on('console',m=>{item.console.push({type:m.type(),text:m.text()});if(m.type()==='error')item.consoleErrors.push(m.text());});
    page.on('pageerror',e=>item.pageErrors.push(String(e)));
    page.on('request',r=>item.requests.push({url:r.url(),method:r.method(),type:r.resourceType()}));
    page.on('response',r=>item.responses.push({url:r.url(),status:r.status()}));
    page.on('requestfailed',r=>item.failedRequests.push({url:r.url(),failure:r.failure()}));
    const started=Date.now();
    try {
      const spec={kind:'violin',y:'latency_ms',aggregation:'none',width,height:520,theme,title:dataset.title,...dataset.input};
      const artifact=source.render(dataset.rows,spec,'vega',{assets:localAssets});
      const native=artifact.renderer_spec.spec;
      assert.deepEqual(artifact.renderer_spec.normalized.records,dataset.rows);
      assert.equal(artifact.input_count,dataset.rows.length);assert.equal(artifact.output_count,dataset.rows.length);
      assert.equal(native.transform[0].density,'latency_ms');
      assert.deepEqual(native.transform[0].groupby,dataset.groups===3?['service']:undefined);
      assert.equal(native.encoding.column?.field,dataset.groups===3?'service':undefined);
      assert.equal(native.width,dataset.groups===3?(width===900?260:40):width-120);
      item.dataSha256=hash(Buffer.from(JSON.stringify(dataset.rows)));
      item.native={width:native.width,groups:dataset.groups,density:native.transform,encoding:native.encoding};
      await save(`raw/${id}.json`,{input:dataset.rows,spec,artifact});
      html=artifact.html;await writeFile(path.join(out,'raw',id+'.html'),html,{flag:'wx'});
      await page.route('**/*',route=>new URL(route.request().url()).origin===base?route.continue():
        (item.unexpected.push(route.request().url()),route.abort()));
      await page.goto(base,{waitUntil:'load'});
      await page.waitForFunction(()=>globalThis.deepvizReady===true);
      await page.locator('#chart-0 svg').waitFor();
      await page.evaluate(()=>document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))));
      item.renderState=await page.evaluate(()=>{
        const svg=document.querySelector('#chart-0 svg'),chart=document.querySelector('#chart-0');
        const box=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        return {ready:globalThis.deepvizReady,deepvizErrors:globalThis.deepvizErrors,svgCount:document.querySelectorAll('#chart-0 svg').length,
          chartWidth:svg.getBoundingClientRect().width,overflowX:document.documentElement.scrollWidth-innerWidth,
          chartScrollWidth:chart.scrollWidth,chartClientWidth:chart.clientWidth,svgBox:box(svg),
          background:getComputedStyle(document.body).backgroundColor,headings:[...document.querySelectorAll('h1,h2')].map(e=>({text:e.textContent,id:e.id,box:box(e)})),
          sectionLabel:document.querySelector('section').getAttribute('aria-labelledby'),summary:document.querySelector('summary').textContent,
          paragraphs:[...document.querySelectorAll('body>p')].map(e=>e.textContent),
          text:[...svg.querySelectorAll('text')].map(e=>({text:e.textContent,fill:getComputedStyle(e).fill,size:getComputedStyle(e).fontSize,opacity:getComputedStyle(e).opacity,box:box(e)})),
          grids:[...svg.querySelectorAll('.role-axis-grid line')].map(e=>getComputedStyle(e).stroke),
          densities:[...svg.querySelectorAll('g.mark-area.role-mark path')].map(e=>e.getAttribute('d'))};
      });
      item.screenshot=`shots/${id}.png`;
      await page.screenshot({path:path.join(out,item.screenshot),fullPage:true,animations:'disabled'});
      const png=await readFile(path.join(out,item.screenshot));
      item.screenshotSha256=hash(png);item.image={bytes:png.length,width:png.readUInt32BE(16),height:png.readUInt32BE(20)};
      await writeFile(path.join(out,'raw',id+'.svg'),await page.locator('#chart-0 svg').evaluate(e=>e.outerHTML),{flag:'wx'});
      await page.locator('summary').click();
      item.expanded=await page.evaluate(()=>({open:document.querySelector('details').open,rows:[...document.querySelectorAll('details tbody tr')].map(r=>[...r.cells].map(c=>c.textContent))}));
      assert.equal(item.expanded.open,true);assert.deepEqual(item.expanded.rows,dataset.rows.map(row=>Object.values(row).map(String)));
      const state=item.renderState;
      assert.equal(state.ready,true);assert.deepEqual(state.deepvizErrors,[]);assert.equal(state.svgCount,1);
      assert.equal(state.headings.length,1);assert.equal(state.headings[0].text,dataset.title);
      assert.equal(state.sectionLabel,state.headings[0].id);assert.ok(state.text.some(t=>t.text==='Latency ms'));
      assert.equal(state.densities.length,dataset.groups);assert.ok(state.densities.every(d=>d&&!/NaN|Infinity/.test(d)));
      assert.equal(state.overflowX,0);assert.ok(state.summary.includes(`${dataset.rows.length} input`)&&state.summary.includes('no reduction'));
      assert.deepEqual(item.consoleErrors,[]);assert.deepEqual(item.pageErrors,[]);assert.deepEqual(item.failedRequests,[]);assert.deepEqual(item.unexpected,[]);
      assert.ok(item.responses.length>0&&item.responses.every(r=>r.status<400));
      item.status='ok';
    } catch(error) {item.status='fail';item.error=String(error.stack??error);}
    finally {item.elapsedMs=Date.now()-started;await page.close();manifest.cases.push(item);
      await writeFile(path.join(out,'captures.json'),JSON.stringify(manifest,null,2)+'\n');}
    console.log(id,item.status);
  }
  const expectedIds=datasets.flatMap(d=>['light','dark'].flatMap(t=>[900,240].map(w=>`typescript-vega-violin-no-x-${d.id}-${t}-${w}`))).sort();
  assert.deepEqual(manifest.cases.map(c=>c.id).sort(),expectedIds);
  assert.equal(manifest.cases.length,12);assert.ok(manifest.cases.every(c=>c.status==='ok'),'Preserve failed captures; do not silently retry');
} finally {await browser.close();await new Promise(resolve=>server.close(resolve));}
