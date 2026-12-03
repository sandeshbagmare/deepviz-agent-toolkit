import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {chromium} from 'playwright';
import {buildRendererSpec,render} from '../dist/index.js';

const grouped=['api','auth','search'].flatMap((service,index)=>
  Array.from({length:12},(_,i)=>({latency_ms:50+40*index+i*3,service})));
const single=Array.from({length:150},(_,i)=>({latency_ms:40+(i*37)%101}));
const fixtures=[
  {name:'inferred-category',rows:grouped,input:{},groups:3},
  {name:'explicit-category',rows:grouped,input:{x:'service'},groups:3},
  {name:'single-density',rows:single,input:{},groups:1},
];
const themes={
  light:{text:'rgb(55, 65, 81)',grid:'#e4e7ec',gridRgb:'rgb(228, 231, 236)'},
  dark:{text:'rgb(229, 231, 235)',grid:'#2b3243',gridRgb:'rgb(43, 50, 67)'},
};
const input=(fixture,theme,width)=>({kind:'violin',y:'latency_ms',aggregation:'none',theme,width,...fixture.input});

for(const fixture of fixtures) for(const theme of Object.keys(themes)) for(const width of [900,240]) {
  test(`Vega ${fixture.name} ${theme} ${width}: native theme retains readable facet text and data`,()=>{
    const result=buildRendererSpec(fixture.rows,input(fixture,theme,width),'vega');
    const {spec}=result;
    assert.deepEqual(result.normalized.records,fixture.rows);
    assert.equal(spec.transform[0].density,'latency_ms');
    assert.deepEqual(spec.transform[0].groupby,fixture.groups===3?['service']:undefined);
    assert.equal(spec.encoding.column?.field,fixture.groups===3?'service':undefined);
    assert.equal(spec.width,fixture.groups===3?(width===900?260:40):width-120);
    assert.equal(spec.config.header?.labelColor,spec.config.axis.labelColor,'facet labels use the existing axis text token');
    assert.equal(spec.config.header?.titleColor,spec.config.axis.titleColor,'facet titles use the existing axis title token');
    assert.equal(spec.config.axis.gridColor,themes[theme].grid,'grid uses the established light/dark theme token');
  });
}

function contrast(foreground,background) {
  const luminance=color=>{
    const channels=color.match(/[\d.]+/g).slice(0,3).map(Number).map(value=>{
      const channel=value/255;
      return channel<=0.04045?channel/12.92:((channel+0.055)/1.055)**2.4;
    });
    return channels[0]*0.2126+channels[1]*0.7152+channels[2]*0.0722;
  };
  const a=luminance(foreground),b=luminance(background);
  return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
}

test('Vega facet headers, axes and density controls paint readably in both themes and widths',async t=>{
  const origin='http://deepviz.test';
  const assets={vega:'/assets/vega',vegaLite:'/assets/vegaLite',vegaEmbed:'/assets/vegaEmbed'};
  const paths={vega:'vega/build/vega.min.js',vegaLite:'vega-lite/build/vega-lite.min.js',vegaEmbed:'vega-embed/build/vega-embed.min.js'};
  const scripts=new Map(await Promise.all(Object.entries(paths).map(async([key,path])=>
    [`/assets/${key}`,await readFile(new URL(`../../../node_modules/${path}`,import.meta.url))])));
  const browser=await chromium.launch({headless:true});
  try {
    for(const fixture of fixtures) for(const theme of Object.keys(themes)) for(const width of [900,240]) {
      await t.test(`${fixture.name} ${theme} ${width}`,async()=>{
        const page=await browser.newPage({viewport:{width:width+40,height:900}});
        const errors=[],external=[];
        try {
          const artifact=render(fixture.rows,input(fixture,theme,width),'vega',{assets});
          page.on('pageerror',error=>errors.push(String(error)));
          page.on('console',message=>{if(message.type()==='error')errors.push(message.text());});
          await page.route('**/*',route=>{
            const url=new URL(route.request().url());
            if(url.origin!==origin) {external.push(url.href);return route.abort();}
            const script=scripts.get(url.pathname);
            return route.fulfill({contentType:script?'text/javascript':'text/html',body:script??artifact.html});
          });
          await page.goto(origin);
          await page.waitForFunction(()=>globalThis.deepvizReady===true);
          assert.deepEqual(await page.evaluate(()=>globalThis.deepvizErrors),[]);
          const painted=await page.evaluate(()=>{
            const svg=document.querySelector('#chart-0 svg');
            return {
              background:getComputedStyle(document.body).backgroundColor,
              headings:[...document.querySelectorAll('h1,h2')].map(node=>({text:node.textContent,id:node.id})),
              sectionLabel:document.querySelector('section').getAttribute('aria-labelledby'),
              summary:document.querySelector('summary').textContent,
              assetNote:[...document.querySelectorAll('p')].map(node=>node.textContent).find(text=>text.includes('Browser assets')),
              text:[...svg.querySelectorAll('text')].filter(node=>node.textContent.trim()).map(node=>({
                text:node.textContent,fill:getComputedStyle(node).fill,
                size:parseFloat(getComputedStyle(node).fontSize),opacity:getComputedStyle(node).opacity,
                width:node.getBoundingClientRect().width,height:node.getBoundingClientRect().height,
              })),
              grid:[...svg.querySelectorAll('.role-axis-grid line')].map(node=>getComputedStyle(node).stroke),
              densities:[...svg.querySelectorAll('g.mark-area.role-mark path')].map(node=>node.getAttribute('d')),
            };
          });
          const headers=painted.text.filter(node=>['service','api','auth','search'].includes(node.text));
          assert.deepEqual(headers.map(node=>node.text).sort(),fixture.groups===3?['api','auth','search','service']:[]);
          assert.ok(painted.text.length>4,'real axis tick text must be painted');
          for(const node of painted.text) {
            assert.equal(node.fill,themes[theme].text,`${node.text}: native text uses the theme token`);
            assert.ok(contrast(node.fill,painted.background)>=4.5,`${node.text}: text contrast must be at least 4.5:1`);
            assert.ok(node.size>=10 && Number(node.opacity)>0 && node.width>0 && node.height>0,'text is not hidden or shrunk');
          }
          assert.ok(painted.grid.length>0,'real grid lines must be painted');
          assert.ok(painted.grid.every(color=>color===themes[theme].gridRgb),'painted grid uses the theme token');
          assert.equal(painted.densities.length,fixture.groups);
          assert.ok(painted.densities.every(path=>path && !/NaN|Infinity/.test(path)),'all densities have finite geometry');
          assert.equal(painted.headings.length,1,'standalone chart title is not repeated');
          assert.ok(painted.headings[0].id && painted.sectionLabel===painted.headings[0].id,'section keeps its visible accessible title');
          assert.ok(painted.text.some(node=>node.text==='Latency ms'),'the native axis names the input measure');
          assert.ok(!painted.text.some(node=>node.text==='value'),'internal transform names are not axis titles');
          assert.match(painted.summary,fixture.groups===3?/36 input.*36 chart rows.*no reduction/:/150 input.*150 chart rows.*no reduction/);
          assert.match(painted.assetNote,/site-local/);
          await page.locator('summary').click();
          assert.equal(await page.locator('details tbody tr').count(),fixture.rows.length,'all retained records remain available');
          assert.equal(await page.locator('details').evaluate(node=>node.open),true);
          assert.deepEqual(errors,[]);
          assert.deepEqual(external,[]);
        } finally {await page.close();}
      });
    }
  } finally {await browser.close();}
});
