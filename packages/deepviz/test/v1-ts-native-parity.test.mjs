import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec} from '../dist/index.js';

// Spec-level parity between the npm browser renderers and Python engines.py for the same ChartSpec.
const skills=[{skill:'Speed',score:80},{skill:'Power',score:45},{skill:'Range',score:60},{skill:'Accuracy',score:90}];
// D-007: a realistic, decreasing funnel whose stages keep input order.
const stages=[{stage:'Visit',users:10000},{stage:'Signup',users:4200},{stage:'Activate',users:2600},{stage:'Renew',users:610}];
const latency=['api','auth','search'].flatMap((service,s)=>Array.from({length:12},(_,i)=>({service,latency_ms:50+40*s+i*3})));

test('ECharts radar axes share one maximum so unequal scores draw an irregular polygon', () => {
  const {spec}=buildRendererSpec(skills,{kind:'radar',x:'skill',y:'score'},'echarts');
  const maxima=spec.radar.indicator.map(axis=>axis.max);
  // Python _echarts: every indicator max is max(1, max(values)). Per-value maxima put every vertex at the same radius.
  assert.deepEqual(maxima,[90,90,90,90],`per-axis maxima ${maxima.join(', ')} hide the differences between scores`);
  assert.deepEqual(spec.series[0].data[0].value,[80,45,60,90]);
});

test('Plotly funnel puts stages on the y axis in input order and values on the x axis like Python', () => {
  const {spec}=buildRendererSpec(stages,{kind:'funnel',x:'stage',y:'users'},'plotly');
  assert.equal(spec.data[0].type,'funnel');
  assert.deepEqual(spec.data[0].y,stages.map(row=>row.stage));
  assert.deepEqual(spec.data[0].x,stages.map(row=>row.users));
});

test('Vega violin estimates one density per x category and facets by it like Python', () => {
  const {spec}=buildRendererSpec(latency,{kind:'violin',x:'service',y:'latency_ms',aggregation:'none'},'vega');
  assert.deepEqual(spec.transform?.[0]?.groupby,['service'],'one density over all services merges the categories');
  assert.equal(spec.encoding.column?.field,'service');
  // Python sizes each facet column so the whole row stays inside the requested width.
  assert.ok(spec.width*3<=900-120,`column width ${spec.width} for 3 services overflows the 900 px chart`);
});

test('Plotly heatmap keeps rows and columns as categories, not dates', () => {
  const bands=['00-04','04-08','08-12','12-16','16-20','20-24'];
  const cells=['Mon','Tue','Wed'].flatMap((day,d)=>bands.map((band,b)=>({day,band,visits:10+d*5+b*3})));
  const {spec}=buildRendererSpec(cells,{kind:'heatmap',x:'day',y:'band',color:'visits'},'plotly');
  // Without type category Plotly autotypes the band labels as dates and labels the rows as years.
  assert.equal(spec.layout.yaxis?.type,'category');
  assert.equal(spec.layout.xaxis?.type,'category');
  assert.deepEqual(spec.data[0].y,bands);
});
