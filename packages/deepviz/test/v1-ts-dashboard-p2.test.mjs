import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {buildRendererSpec} from '@deepviz/agent-toolkit';
import {rows,dashboard} from './v1-ts-dashboard-release-fixtures.mjs';

const fixture=JSON.parse(await readFile(new URL('../../../tests/fixtures/v1-core-axis-titles.json',import.meta.url),'utf8'));
const escape=text=>text.replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&#34;',"'":'&#39;'}[ch]));
function checkTitles(result,engine,x,y) {
  const {spec}=result;
  if(engine==='echarts') assert.deepEqual([spec.xAxis.name,spec.yAxis.name],[x,y]);
  else if(engine==='plotly') assert.deepEqual([spec.layout.xaxis?.title.text,spec.layout.yaxis?.title.text],[escape(x),escape(y)]);
  else for(const title of [x,y].filter(Boolean)) assert.ok(spec.svg.includes(`>${escape(title).replaceAll('&#34;','&quot;')}</text>`),title);
}

for(const engine of ['echarts','plotly','svg']) {
  test(`${engine} dashboard axes describe inherited max and explicit sum`,()=>{
    const result=buildRendererSpec(rows,dashboard,engine);
    checkTitles(result.children[0],engine,'Region','Max of orders');
    checkTitles(result.children[2],engine,'Month','Sum of revenue');
  });
  for(const item of fixture.cases.filter(item=>['bar','line','area','scatter','bubble','histogram'].includes(item.spec.kind)&&!['histogram-y-only','histogram-text-x'].includes(item.name))) {
    // ECharts/native SVG require numeric bubble x values; the categorical case applies only to Plotly.
    if(engine!=='plotly'&&item.name==='bubble-sum-size-is-measure') continue;
    test(`${engine} public D-008 wording ${item.name}`,()=>{
      // Scalar histogram inference is a separate TS-7 concern; test titles for an explicit binned field.
      const spec=item.data==='latencies'?{...item.spec,x:'value'}:item.spec;
      checkTitles(buildRendererSpec(fixture.datasets[item.data],spec,engine),engine,item.expected.x,item.expected.y);
    });
  }
  for(const override of [null,'','<b>"custom" & value</b>']) test(`${engine} axis title override ${JSON.stringify(override)}`,()=>{
    const result=buildRendererSpec(rows,{kind:'bar',x:'region',y:'orders',aggregation:'max',x_title:override,y_title:override},engine);
    checkTitles(result,engine,override??'Region',override??'Max of orders');
    if(engine==='svg'&&override==='') for(const title of ['region','orders','Region','Max of orders']) assert.ok(!result.spec.svg.includes(`>${title}</text>`));
    if(engine==='svg'&&override) assert.ok(!result.spec.svg.includes('<b>'));
  });
}
