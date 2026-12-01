import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec, render} from '../dist/index.js';

// Python render() fills each dashboard child's unset x, y, color, size, data_path, format,
// aggregation, max_points and theme from the parent, and sizes unsized children to the grid.
const rows=[{region:'North',revenue:10,orders:3},{region:'South',revenue:20,orders:9},{region:'North',revenue:5,orders:1}];

test('dashboard children inherit unset parent mappings, reduction and theme like Python', () => {
  const result=buildRendererSpec(rows,{kind:'dashboard',theme:'dark',x:'region',y:'orders',aggregation:'max',max_points:50,
    charts:[{kind:'bar',title:'Orders'},{kind:'pie',title:'Share'}]},'echarts');
  for(const child of result.children) {
    const {theme,x,y,aggregation,max_points}=child.chart_spec;
    assert.deepEqual({theme,x,y,aggregation,max_points},{theme:'dark',x:'region',y:'orders',aggregation:'max',max_points:50});
    assert.deepEqual(child.normalized.records,[{region:'North',orders:3},{region:'South',orders:9}]);
    assert.equal(child.normalized.strategy,'max');
  }
});

test('explicit dashboard child settings win over the parent, including explicit defaults', () => {
  const result=buildRendererSpec(rows,{kind:'dashboard',theme:'dark',x:'region',y:'orders',aggregation:'max',
    charts:[{kind:'bar',y:'revenue',aggregation:'sum',theme:'light'},{kind:'bar',aggregation:'auto'}]},'svg');
  const [first,second]=result.children;
  assert.deepEqual([first.chart_spec.theme,first.chart_spec.x,first.chart_spec.y,first.chart_spec.aggregation],['light','region','revenue','sum']);
  assert.deepEqual(first.normalized.records,[{region:'North',revenue:15},{region:'South',revenue:20}]);
  assert.equal(second.chart_spec.aggregation,'auto');
  assert.equal(second.chart_spec.y,'orders');
});

test('unsized dashboard children share the parent grid like Python', () => {
  // Python: width=max(240,(W-20*(cols-1))//cols), height=max(200,(H-60-20*(rows-1))//rows), cols=min(columns,len(charts)).
  const result=buildRendererSpec(rows,{kind:'dashboard',width:1100,height:700,columns:2,charts:[
    {kind:'bar',x:'region',y:'revenue'},{kind:'bar',x:'region',y:'orders'},{kind:'bar',x:'region',y:'revenue',width:600,height:300}]},'plotly');
  assert.deepEqual(result.children.map(child=>[child.chart_spec.width,child.chart_spec.height]),[[540,310],[540,310],[600,300]]);
  const single=buildRendererSpec(rows,{kind:'dashboard',width:900,height:520,columns:3,charts:[{kind:'bar',x:'region',y:'revenue'}]},'plotly');
  assert.deepEqual([single.children[0].chart_spec.width,single.children[0].chart_spec.height],[900,460]);
});

test('a dark dashboard renders dark chart panels in every browser engine', () => {
  for(const engine of ['vega','echarts','antv','plotly','svg']) {
    const {renderer_spec}=render(rows,{kind:'dashboard',theme:'dark',x:'region',y:'revenue',charts:[{kind:'bar'},{kind:'line'}]},engine);
    assert.deepEqual(renderer_spec.children.map(child=>child.chart_spec.theme),['dark','dark'],engine);
  }
});
