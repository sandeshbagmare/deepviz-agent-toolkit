import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtemp,mkdir,readFile,writeFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {buildRendererSpec,render,normalize,validateSpec,createTools} from '@deepviz/agent-toolkit';
import {rows,regions,dashboard,cases} from './v1-ts-dashboard-release-fixtures.mjs';

test('materialized current tarball public consumer retains dashboard inheritance',async()=>{
  const scratch=await mkdtemp(join(tmpdir(),'deepviz-dashboard-port-'));
  try {
    const packed=JSON.parse(execFileSync(process.execPath,[process.env.npm_execpath,'pack','--ignore-scripts','--json',
      '--workspace','@deepviz/agent-toolkit','--pack-destination',scratch],{encoding:'utf8'}))[0];
    const installed=join(scratch,'node_modules/@deepviz/agent-toolkit');await mkdir(installed,{recursive:true});
    execFileSync('tar',['-xzf',join(scratch,packed.filename),'-C',installed,'--strip-components=1']);
    for(const module of ['render','renderers']) assert.deepEqual(await readFile(join(installed,`dist/${module}.js`)),await readFile(resolve(`packages/deepviz/dist/${module}.js`)));
    await writeFile(join(scratch,'package.json'),JSON.stringify({type:'module'}));
    await writeFile(join(scratch,'input.json'),JSON.stringify({rows,dashboard}));
    const result=JSON.parse(execFileSync(process.execPath,['--input-type=module','--eval',
      `import {readFileSync} from 'node:fs';import {render} from '@deepviz/agent-toolkit';
       const {rows,dashboard}=JSON.parse(readFileSync('input.json'));const result=render(rows,dashboard,'svg');
       console.log(JSON.stringify({imported:import.meta.resolve('@deepviz/agent-toolkit'),values:result.renderer_spec.children[0].normalized.records.map(row=>row.orders),counts:[result.input_count,result.output_count]}));`],
      {cwd:scratch,encoding:'utf8'}));
    assert.ok(result.imported.endsWith('/node_modules/@deepviz/agent-toolkit/dist/index.js'));
    assert.deepEqual(result.values,[44,46,51,59]);assert.deepEqual(result.counts,[24,11]);
  } finally {await rm(scratch,{recursive:true,force:true});}
});

test('public built package inherits dashboard mappings/max/theme/grid and preserves line overrides',async()=>{
  const result=render(rows,dashboard,'echarts');
  const [bar,pie,line]=result.renderer_spec.children;
  for(const child of [bar,pie]) {
    assert.deepEqual([child.chart_spec.x,child.chart_spec.y,child.chart_spec.aggregation,child.chart_spec.theme,child.chart_spec.max_points],
      ['region','orders','max','dark',50]);
    assert.deepEqual(child.normalized.records,regions.map((region,i)=>({region,orders:[44,46,51,59][i]})));
  }
  assert.deepEqual([line.chart_spec.x,line.chart_spec.y,line.chart_spec.aggregation],['month','revenue','sum']);
  assert.deepEqual(line.normalized.records,['2026-01','2026-02','2026-03'].map(month=>({month,revenue:rows.filter(row=>row.month===month).reduce((sum,row)=>sum+row.revenue,0)})));
  assert.deepEqual(result.renderer_spec.children.map(child=>[child.chart_spec.width,child.chart_spec.height]),[[540,310],[540,310],[540,310]]);
  assert.equal(result.input_count,24);assert.equal(result.output_count,11);assert.equal(result.strategy,'dashboard');
  assert.deepEqual((await createTools().find(tool=>tool.name==='render_echarts').invoke({data:rows,spec:dashboard})).renderer_spec.children, result.renderer_spec.children);
});

test('explicit defaults/nulls win, and prevalidated full inputs keep their explicit keys',()=>{
  const explicit=cases.find(item=>item.id==='explicit-defaults');
  const child=buildRendererSpec(explicit.data,explicit.spec,'echarts').children[0];
  for(const [key,value] of Object.entries(explicit.spec.charts[0])) assert.deepEqual(child.chart_spec[key],value,key);
  const validated=buildRendererSpec(rows,validateSpec(dashboard),'echarts');
  assert.deepEqual(validated.children.map(child=>child.chart_spec),validateSpec(dashboard).charts);
  const sized=buildRendererSpec(rows,{...dashboard,charts:[{kind:'bar',width:900,height:520}]},'svg');
  assert.deepEqual([sized.children[0].chart_spec.width,sized.children[0].chart_spec.height],[900,520]);
});

test('path selection and explicit null use the effective child spec and honest count metadata',()=>{
  for(const id of ['paths-counts','null-path']) {
    const item=cases.find(item=>item.id===id),result=render(item.data,item.spec,'echarts');
    for(const child of result.renderer_spec.children) assert.deepEqual(child.normalized,normalize(item.data,child.chart_spec));
    assert.equal(result.input_count,Math.max(...result.renderer_spec.children.map(child=>child.normalized.input_count)));
    assert.equal(result.output_count,result.renderer_spec.children.reduce((sum,child)=>sum+child.normalized.records.length,0));
    if(id==='paths-counts') {assert.equal(result.input_count,24);assert.equal(result.output_count,5);assert.ok(result.warnings.some(note=>note.includes('maximum child count')));}
    else assert.deepEqual(result.renderer_spec.children[1].normalized.records,[{values:3,measure:10},{values:6,measure:20},{values:9,measure:30}]);
  }
});

test('minimum/capped-column grids and inherited size/color preserve current additive fields',()=>{
  for(const [id,dims] of [['capped-columns',[900,460]],['minimum',[240,280]]]) {
    const item=cases.find(item=>item.id===id),children=buildRendererSpec(item.data,item.spec,'echarts').children;
    for(const child of children) assert.deepEqual([child.chart_spec.width,child.chart_spec.height],dims);
    if(id==='capped-columns') assert.equal(children[0].chart_spec.span,12);
  }
  const minimum=cases.find(item=>item.id==='minimum');
  const explicit=buildRendererSpec(minimum.data,{...minimum.spec,charts:[{kind:'bar',height:200}]},'echarts');
  assert.equal(explicit.children[0].chart_spec.height,200,'an explicit child height overrides the unsized minimum');
  const single=buildRendererSpec(minimum.data,{kind:'pie',x:'region',y:'orders',aggregation:'max',width:240,height:200},'echarts');
  assert.equal(single.spec.series[0].label,undefined,'standalone pie output stays unchanged');
  const item=cases.find(item=>item.id==='size-color'),result=buildRendererSpec(item.data,item.spec,'echarts');
  assert.deepEqual(result.children.map(child=>[child.chart_spec.x,child.chart_spec.y,child.chart_spec.color,child.chart_spec.size]),[['a','b','c','s'],['a','b','c',null]]);
});

test('inherited point limits keep normalization warnings; single charts and combined byte guards stay intact',()=>{
  const data=Array.from({length:100},(_,x)=>({x,y:x*2}));
  const result=buildRendererSpec(data,{kind:'dashboard',x:'x',y:'y',aggregation:'none',max_points:10,charts:[{kind:'scatter'},{kind:'scatter'}]},'plotly');
  for(const child of result.children) {assert.equal(child.normalized.records.length,10);assert.equal(child.normalized.strategy,'sample');assert.ok(child.normalized.warnings.length);}
  assert.ok(result.normalized.warnings.length);
  const item=cases.find(item=>item.id==='single'),single=buildRendererSpec(item.data,item.spec,'echarts');
  assert.deepEqual(single.normalized,normalize(item.data,item.spec));assert.equal(single.children.length,0);
  const wide=Array.from({length:110},(_,x)=>({x,y:x+1,...Object.fromEntries(Array.from({length:6},(_,i)=>[`text${i}`,'界'.repeat(3000)]))}));
  assert.throws(()=>buildRendererSpec(wide,{kind:'dashboard',x:'x',y:'y',aggregation:'none',charts:[{kind:'geo'},...Array.from({length:5},()=>({kind:'scatter'}))]},'svg'),/Combined.*32 MiB/);
});

for(const theme of ['light','dark']) for(const kind of ['bar','line','area','scatter','bubble','histogram','heatmap','dashboard']) {
  test(`related ECharts ${kind}/${theme} emits explicit readable ticks and theme grids`,()=>{
    const spec=kind==='dashboard'?{...dashboard,theme}:{kind,theme,x:['scatter','bubble','histogram'].includes(kind)?'orders':'region',y:kind==='heatmap'?'channel':'revenue',color:kind==='heatmap'?'orders':null,aggregation:'none'};
    const result=buildRendererSpec(kind==='heatmap'?rows.slice(0,2):rows,spec,'echarts'),option=kind==='dashboard'?result.children[0].spec:result.spec;
    for(const axis of [option.xAxis,option.yAxis]) {
      assert.equal(axis.axisLabel?.color,theme==='dark'?'#a4adbc':'#586174');
      assert.equal(axis.splitLine?.lineStyle.color,theme==='dark'?'#2b3243':'#e4e7ec');
    }
  });
}
