import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec,render,renderStream} from '../dist/index.js';

test('Vega violin with a separate x field groups and facets by category', () => {
  const values=['api','auth','search'].flatMap((service,index)=>
    Array.from({length:12},(_,i)=>({service,latency_ms:50+40*index+i*3})));
  const {spec}=buildRendererSpec(values,{kind:'violin',x:'service',y:'latency_ms',aggregation:'none'},'vega');

  assert.deepEqual(spec.transform?.[0]?.groupby,['service']);
  assert.equal(spec.encoding.column?.field,'service');
  assert.equal(spec.width,260,'three category facets share the 780px plot width');
});

test('Vega violin without x infers a category after a leading numeric measure', () => {
  const values=['api','auth','search'].flatMap((service,index)=>
    Array.from({length:12},(_,i)=>({latency_ms:50+40*index+i*3,service})));
  const {spec}=buildRendererSpec(values,{kind:'violin',y:'latency_ms',aggregation:'none'},'vega');

  assert.deepEqual(spec.transform?.[0]?.groupby,['service']);
  assert.equal(spec.encoding.column?.field,'service');
  assert.equal(spec.width,260,'three inferred category facets share the 780px plot width');
});

test('Vega violin without x draws one density across the full plot', () => {
  const values=Array.from({length:150},(_,i)=>({latency_ms:40+(i*37)%101}));
  const {spec}=buildRendererSpec(values,{kind:'violin',y:'latency_ms',aggregation:'none'},'vega');

  assert.equal(spec.transform?.[0]?.groupby,undefined,'the measure itself must not become a facet group');
  assert.equal(spec.encoding.column,undefined,'the measure itself must not become a facet column');
  assert.equal(spec.width,780,'an ungrouped violin keeps the 900px chart width minus margins');
});

for(const engine of ['svg','vega','echarts','antv','plotly']) {
  test(`${engine} standalone HTML has one visible title and a named chart section`,()=>{
    const artifact=render([{service:'api',latency_ms:50},{service:'auth',latency_ms:80}],
      {kind:'bar',x:'service',y:'latency_ms',title:'Latency <report>',description:'Measured response time',aggregation:'none'},engine);
    const headings=[...artifact.html.matchAll(/<(h[12])\b([^>]*)>(.*?)<\/\1>/g)];
    assert.equal(headings.length,1,'standalone page and panel must not repeat the chart title');
    assert.equal(headings[0][1],'h1');
    assert.equal(headings[0][3],'Latency &lt;report&gt;');
    const id=headings[0][2].match(/\bid="([^"]+)"/)?.[1];
    assert.ok(id,'the visible page title remains an accessible section label');
    assert.ok(artifact.html.includes(`<section aria-labelledby="${id}">`));
    assert.equal((artifact.html.match(/Measured response time/g)||[]).length,1);
    assert.deepEqual(artifact.renderer_spec.normalized.records,[{service:'api',latency_ms:50},{service:'auth',latency_ms:80}]);
  });
}

test('Vega violin axes name the actual measure without changing its transform or groups',()=>{
  for(const field of ['latency_ms','response_μs']) {
    const rows=[{[field]:50,service:'api'},{[field]:55,service:'api'},{[field]:80,service:'auth'}];
    const {spec}=buildRendererSpec(rows,{kind:'violin',y:field,aggregation:'none'},'vega');
    assert.equal(spec.encoding.y.title,field==='latency_ms'?'Latency ms':'Response μs');
    assert.equal(spec.encoding.y.field,'value');
    assert.equal(spec.transform[0].density,field);
    assert.deepEqual(spec.transform[0].groupby,['service']);
    assert.equal(spec.encoding.column.field,'service');
  }
});

test('HTML data disclosure reports actual input/chart counts and the applied reduction',async()=>{
  const rows=Array.from({length:100},(_,i)=>({x:i,y:i}));
  const sampled=render(rows,{kind:'scatter',x:'x',y:'y',max_points:10},'svg');
  const streamed=await renderStream(rows,{kind:'scatter',x:'x',y:'y',max_points:10},'svg');
  for(const artifact of [sampled,streamed]) {
    const summary=artifact.html.match(/<summary>(.*?)<\/summary>/)?.[1];
    assert.match(summary,/100 input.*10 chart rows.*sample/);
    assert.equal(artifact.input_count,100);
    assert.equal(artifact.output_count,10);
    assert.equal(artifact.strategy,'sample');
    assert.ok(artifact.warnings.length>0);
    for(const warning of artifact.warnings) assert.ok(artifact.html.includes(warning));
  }
  const aggregated=render([{group:'api',v:10},{group:'api',v:20},{group:'auth',v:40}],
    {kind:'bar',x:'group',y:'v',aggregation:'mean'},'vega');
  assert.match(aggregated.html.match(/<summary>(.*?)<\/summary>/)?.[1],/3 input.*2 chart rows.*mean/);
  assert.deepEqual(aggregated.renderer_spec.normalized.records,[{group:'api',v:15},{group:'auth',v:40}]);
});

test('asset disclosure distinguishes default network, site-local and no external scripts',()=>{
  const rows=[{x:'api',y:50}];
  const spec={kind:'bar',x:'x',y:'y'};
  const visible=html=>html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/g,'').replace(/<[^>]+>/g,' ');
  assert.match(visible(render(rows,spec,'vega').html),/Browser assets.*network/i);
  const local=render(rows,spec,'vega',{assets:{vega:'/vega.js',vegaLite:'/vega-lite.js',vegaEmbed:'/vega-embed.js'}});
  assert.match(visible(local.html),/Browser assets.*site-local/i);
  assert.doesNotMatch(visible(local.html),/network required|require network/i);
  assert.match(visible(render(rows,spec,'svg').html),/No external browser assets/i);
  assert.match(visible(render(rows,{kind:'table'},'vega').html),/No external browser assets/i);
});

test('dashboard headings and standalone native SVG title/data semantics are preserved',()=>{
  const rows=[{x:'api',y:50},{x:'auth',y:80}];
  const dashboard=render(rows,{kind:'dashboard',title:'Overview',charts:[
    {kind:'bar',x:'x',y:'y',title:'Bars'},{kind:'line',x:'x',y:'y',title:'Trend'},
  ]},'svg');
  const headings=[...dashboard.html.matchAll(/<(h[12])\b[^>]*>(.*?)<\/\1>/g)].map(match=>[match[1],match[2]]);
  assert.deepEqual(headings,[['h1','Overview'],['h2','Bars'],['h2','Trend']]);
  for(const index of [0,1]) {
    assert.ok(dashboard.html.includes(`aria-labelledby="heading-${index}"`));
    assert.ok(dashboard.html.includes(`id="heading-${index}"`));
  }
  const {spec}=buildRendererSpec(rows,{kind:'bar',x:'x',y:'y',title:'Native <latency>',aggregation:'none'},'svg');
  assert.match(spec.svg,/role="img" aria-label="Native &lt;latency&gt;"/);
  assert.match(spec.svg,/<title>Native &lt;latency&gt;<\/title>/);
  assert.equal((spec.svg.match(/<rect class="mark"/g)||[]).length,2);
  assert.match(spec.svg,/<title>api: 50<\/title>/);
  assert.match(spec.svg,/<title>auth: 80<\/title>/);
});
