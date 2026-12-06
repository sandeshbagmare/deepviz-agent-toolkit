import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec} from '../dist/index.js';

// Python _histogram (engines.py) bins once with numpy.histogram: min(20, ceil(sqrt(n))) equal-width bins over
// [min, max], each bin [left, right) except the last, which also holds the maximum. Every engine draws those bins,
// and Python _echarts labels them `${left:g}\u2013${right:g}`.
// 401 values 0, 0.5, ..., 200 give 20 bins of width 10; the last bin also holds 200.
const values=Array.from({length:401},(_,i)=>({latency_ms:i/2}));
const spec={kind:'histogram',x:'latency_ms',aggregation:'none'};
const edges=Array.from({length:21},(_,i)=>i*10);
const centres=edges.slice(0,-1).map(left=>left+5);
const counts=[...Array(19).fill(20),21];
const labels=edges.slice(0,-1).map((left,i)=>`${left}\u2013${edges[i+1]}`);

test('ECharts histogram categories read as bin ranges like Python', () => {
  const {spec:option}=buildRendererSpec(values,spec,'echarts');
  assert.deepEqual(option.xAxis.data,labels);
  assert.deepEqual(option.series[0].data,counts);
});

test('constant values get two half-unit bins around the value like numpy', () => {
  const {spec:option}=buildRendererSpec([{v:5},{v:5},{v:5}],{kind:'histogram',x:'v',aggregation:'none'},'echarts');
  assert.deepEqual(option.xAxis.data,['4.5\u20135','5\u20135.5']);
  assert.deepEqual(option.series[0].data,[0,3]);
});

test('Plotly, Vega and AntV draw the same pre-computed bins', () => {
  const plotly=buildRendererSpec(values,spec,'plotly').spec;
  assert.equal(plotly.data[0].type,'bar');
  assert.deepEqual([plotly.data[0].x,plotly.data[0].y,plotly.data[0].width],[centres,counts,Array(20).fill(10)]);
  const vega=buildRendererSpec(values,spec,'vega').spec;
  assert.deepEqual(vega.data.values.map(bin=>[bin.left,bin.right,bin.y]),edges.slice(0,-1).map((left,i)=>[left,edges[i+1],counts[i]]));
  assert.deepEqual([vega.encoding.x.field,vega.encoding.x.bin,vega.encoding.x2.field,vega.encoding.y.field],['left','binned','right','y']);
  const antv=buildRendererSpec(values,spec,'antv').spec;
  assert.deepEqual(antv.data.map(bin=>[bin.bin,bin.count]),labels.map((label,i)=>[label,counts[i]]));
});

test('native SVG histogram bars carry the same ranges and counts', () => {
  const {svg}=buildRendererSpec(values,spec,'svg').spec;
  for(const i of [0,19]) assert.ok(svg.includes(`<title>${labels[i]}: ${counts[i]}</title>`),labels[i]);
});

test('Vega and Plotly color groups share one set of edges', () => {
  const rows=values.map((row,i)=>({...row,service:i%2?'api':'auth'}));
  const colored={...spec,color:'service'};
  const plotly=buildRendererSpec(rows,colored,'plotly').spec;
  assert.deepEqual(plotly.data.map(trace=>trace.x),[centres,centres]);
  assert.deepEqual(plotly.data[0].y.map((count,i)=>count+plotly.data[1].y[i]),counts);
  // Each group gets its share of the bin, side by side.
  assert.deepEqual(plotly.data.map(trace=>[trace.width[0],trace.offset[0]]),[[5,-5],[5,0]]);
  const vega=buildRendererSpec(rows,colored,'vega').spec;
  for(const group of ['auth','api']) assert.deepEqual(vega.data.values.filter(bin=>bin.group===group).map(bin=>bin.left),edges.slice(0,-1));
  assert.deepEqual([vega.encoding.color.field,vega.encoding.y.stack],['group','zero']);
});
