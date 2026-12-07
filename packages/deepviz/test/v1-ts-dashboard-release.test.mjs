import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec,render,normalize,validateSpec,createTools} from '@deepviz/agent-toolkit';
import {rows,regions,dashboard,cases} from './v1-ts-dashboard-release-fixtures.mjs';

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
  for(const [id,dims] of [['capped-columns',[900,460]],['minimum',[240,200]]]) {
    const item=cases.find(item=>item.id===id),children=buildRendererSpec(item.data,item.spec,'echarts').children;
    for(const child of children) assert.deepEqual([child.chart_spec.width,child.chart_spec.height],dims);
    if(id==='capped-columns') assert.equal(children[0].chart_spec.span,12);
  }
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
    const result=buildRendererSpec(rows,spec,'echarts'),option=kind==='dashboard'?result.children[0].spec:result.spec;
    for(const axis of [option.xAxis,option.yAxis]) {
      assert.equal(axis.axisLabel?.color,theme==='dark'?'#a4adbc':'#586174');
      assert.equal(axis.splitLine?.lineStyle.color,theme==='dark'?'#2b3243':'#e4e7ec');
    }
  });
}
