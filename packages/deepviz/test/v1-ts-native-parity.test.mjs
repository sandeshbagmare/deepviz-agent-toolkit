import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec, render} from '../dist/index.js';

// Spec-level parity between the npm browser renderers and Python engines.py for the same ChartSpec.
const skills=[{skill:'Speed',score:80},{skill:'Power',score:45},{skill:'Range',score:60},{skill:'Accuracy',score:90}];
const stages=[{stage:'Activate',users:2600},{stage:'Renew',users:610},{stage:'Signup',users:4200},{stage:'Visit',users:10000}];
const latency=['api','auth','search'].flatMap((service,s)=>Array.from({length:12},(_,i)=>({service,latency_ms:50+40*s+i*3})));

test('ECharts radar axes share one maximum so unequal scores draw an irregular polygon', () => {
  const {spec}=buildRendererSpec(skills,{kind:'radar',x:'skill',y:'score'},'echarts');
  const maxima=spec.radar.indicator.map(axis=>axis.max);
  // Python _echarts: every indicator max is max(1, max(values)). Per-value maxima put every vertex at the same radius.
  assert.equal(new Set(maxima).size,1,`per-axis maxima ${maxima.join(', ')} hide the differences between scores`);
  assert.ok(maxima[0]>=90);
});

test('ECharts funnel keeps the input stage order like Python (sort none)', () => {
  const {spec}=buildRendererSpec(stages,{kind:'funnel',x:'stage',y:'users'},'echarts');
  assert.equal(spec.series[0].sort,'none','ECharts sorts funnel stages by value unless sort is none');
  assert.deepEqual(spec.series[0].data.map(item=>item.name),stages.map(row=>row.stage));
});

test('Plotly funnel puts stages on the y axis and values on the x axis like Python', () => {
  const {spec}=buildRendererSpec(stages,{kind:'funnel',x:'stage',y:'users'},'plotly');
  assert.deepEqual(spec.data[0].y,stages.map(row=>row.stage));
  assert.deepEqual(spec.data[0].x,stages.map(row=>row.users));
});

test('Vega violin estimates one density per x category like Python', () => {
  const {spec}=buildRendererSpec(latency,{kind:'violin',x:'service',y:'latency_ms',aggregation:'none'},'vega');
  assert.deepEqual(spec.transform?.[0]?.groupby,['service'],'one density over all services merges the categories');
  assert.equal(spec.encoding.column?.field ?? spec.encoding.xOffset?.field ?? spec.encoding.row?.field,'service');
});

test('Vega keeps source order on nominal axes like Python (#76)', () => {
  const months=[{month:'Jan',revenue:12},{month:'Feb',revenue:18},{month:'Mar',revenue:15}];
  const {spec}=buildRendererSpec(months,{kind:'bar',x:'month',y:'revenue',aggregation:'none'},'vega');
  assert.equal(spec.encoding.x.sort,null,'Vega-Lite sorts nominal domains alphabetically (Feb, Jan, Mar) without sort null');
});

test('ECharts and Plotly charts title their axes with the mapped fields like Python', () => {
  const rows=[{region:'North',revenue:12},{region:'South',revenue:18}];
  const echarts=buildRendererSpec(rows,{kind:'bar',x:'region',y:'revenue'},'echarts').spec;
  assert.deepEqual([echarts.xAxis?.name,echarts.yAxis?.name],['region','revenue']);
  const plotly=buildRendererSpec(rows,{kind:'bar',x:'region',y:'revenue'},'plotly').spec;
  assert.deepEqual([plotly.layout.xaxis?.title?.text,plotly.layout.yaxis?.title?.text],['region','revenue']);
});

test('ECharts histogram categories read as bin ranges like Python', () => {
  const values=Array.from({length:100},(_,i)=>({latency_ms:100+i*1.7}));
  const {spec}=buildRendererSpec(values,{kind:'histogram',x:'latency_ms',aggregation:'none'},'echarts');
  for(const label of spec.xAxis.data) assert.match(String(label),/^-?[\d.]+(e[+-]?\d+)?\s*[–-]\s*-?[\d.]+(e[+-]?\d+)?$/,`bin label ${label} is a bin centre, not a range`);
});

test('HTML that loads default CDN scripts says so in the artifact warnings like Python', () => {
  for(const engine of ['vega','echarts','antv','plotly']) {
    const artifact=render([{x:'A',y:2}],{x:'x',y:'y'},engine);
    assert.ok(artifact.html.includes('https://cdn.jsdelivr.net/'),engine);
    assert.ok(artifact.warnings.some(warning=>/network|jsDelivr|CDN/i.test(warning)),`${engine}: network dependency not disclosed`);
  }
  assert.deepEqual(render([{x:'A',y:2}],{x:'x',y:'y'},'svg').warnings,[],'native SVG needs no network');
});
