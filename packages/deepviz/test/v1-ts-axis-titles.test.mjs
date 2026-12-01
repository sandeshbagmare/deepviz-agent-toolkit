import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {buildRendererSpec,normalize,validateSpec} from '../dist/index.js';

const fixture=JSON.parse(await readFile(new URL('../../../tests/fixtures/v1-core-axis-titles.json',import.meta.url),'utf8'));
const titles=await import('../dist/axis-titles.js').catch(()=>({}));

// These literals are shared with Python; raw field names and lost reduction wording must fail.
for(const row of fixture.labels) test(`D-008 field label ${JSON.stringify(row.field)}`,()=>{
  assert.equal(typeof titles.fieldLabel,'function');
  assert.equal(titles.fieldLabel(row.field),row.label);
});
for(const row of fixture.measures) test(`D-008 measure ${row.field} ${row.reduction}`,()=>{
  assert.equal(typeof titles.measureLabel,'function');
  assert.equal(titles.measureLabel(row.field,row.reduction),row.title);
});
for(const row of fixture.cases) test(`shared axis fixture ${row.name}`,()=>{
  const spec=validateSpec(row.spec),data=normalize(fixture.datasets[row.data],spec);
  assert.equal(typeof titles.axisTitles,'function');
  assert.deepEqual(titles.axisTitles(data.records,spec),row.expected);
});

for(const engine of ['vega','echarts','antv','plotly','svg']) {
  test(`${engine} draws the shared aggregation-aware axis titles`,()=>{
    const {spec}=buildRendererSpec(fixture.datasets.orders,{kind:'bar',x:'region',y:'latency_ms',aggregation:'mean'},engine);
    if(engine==='vega') {assert.equal(spec.encoding.x.title,'Region');assert.equal(spec.encoding.y.title,'Mean of latency ms');}
    if(engine==='echarts') {assert.equal(spec.xAxis.name,'Region');assert.equal(spec.yAxis.name,'Mean of latency ms');}
    if(engine==='antv') {assert.equal(spec.axis.x.title,'Region');assert.equal(spec.axis.y.title,'Mean of latency ms');}
    if(engine==='plotly') {assert.equal(spec.layout.xaxis.title.text,'Region');assert.equal(spec.layout.yaxis.title.text,'Mean of latency ms');}
    if(engine==='svg') {assert.match(spec.svg,/>Region<\/text>/);assert.match(spec.svg,/>Mean of latency ms<\/text>/);}
  });
  test(`${engine} discloses sampled histogram counts on the axis`,()=>{
    const {spec}=buildRendererSpec(fixture.datasets.orders,{kind:'histogram',x:'latency_ms',max_points:10},engine);
    if(engine==='vega') {assert.equal(spec.encoding.x.title,'Latency ms');assert.equal(spec.encoding.y.title,'Count of sampled rows');}
    if(engine==='echarts') {assert.equal(spec.xAxis.name,'Latency ms');assert.equal(spec.yAxis.name,'Count of sampled rows');}
    if(engine==='antv') {assert.equal(spec.axis.x.title,'Latency ms');assert.equal(spec.axis.y.title,'Count of sampled rows');}
    if(engine==='plotly') {assert.equal(spec.layout.xaxis.title.text,'Latency ms');assert.equal(spec.layout.yaxis.title.text,'Count of sampled rows');}
    if(engine==='svg') {assert.match(spec.svg,/>Latency ms<\/text>/);assert.match(spec.svg,/>Count of sampled rows<\/text>/);}
  });
}

test('Vega heatmap uses coordinate titles and the aggregated color title',()=>{
  const {spec}=buildRendererSpec(fixture.datasets.orders,{kind:'heatmap',x:'hour',y:'weekday',color:'latency_ms',aggregation:'mean'},'vega');
  assert.equal(spec.encoding.x.title,'Hour');assert.equal(spec.encoding.y.title,'Weekday');
  assert.equal(spec.encoding.color.title,'Mean of latency ms');
});

for(const engine of ['vega','echarts','antv','plotly','svg']) {
  test(`${engine} inferred histogram titles name the numeric field actually binned`,()=>{
    const {spec}=buildRendererSpec(fixture.datasets.orders,{kind:'histogram',y:'revenue'},engine);
    if(engine==='vega')assert.equal(spec.encoding.x.field,'revenue');
    if(engine==='echarts')assert.equal(spec.xAxis.name,'Revenue');
    if(engine==='antv')assert.equal(spec.encode.x,'revenue');
    if(engine==='plotly')assert.deepEqual(spec.data[0].x,fixture.datasets.orders.map(row=>row.revenue));
    if(engine==='svg')assert.match(spec.svg,/>Revenue<\/text>/);
  });
}
