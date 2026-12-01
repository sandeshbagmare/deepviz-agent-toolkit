import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec, render} from '../dist/index.js';

// D-007: funnel stages keep the input order, first record at the top. D-029: the input is not
// decreasing, so a sort by value would reorder it (ECharts sorts funnel data descending by default).
const stages=[{stage:'Visited pricing',users:100},{stage:'Started trial',users:120},{stage:'Paid',users:80}];
const spec={kind:'funnel',x:'stage',y:'users',title:'Trial funnel'};

test('ECharts funnel series keeps a non-decreasing input in input order (sort none)', () => {
  const {spec:option}=buildRendererSpec(stages,spec,'echarts');
  const [series]=option.series;
  assert.equal(series.type,'funnel');
  assert.equal(series.sort,'none','without sort none ECharts draws 120, 100, 80 from the top');
  assert.deepEqual(series.data.map(item=>item.name),['Visited pricing','Started trial','Paid']);
  assert.deepEqual(series.data.map(item=>item.value),[100,120,80]);
});

test('ECharts funnel page embeds the unsorted series', () => {
  const artifact=render(stages,spec,'echarts');
  assert.equal(artifact.renderer_spec.spec.series[0].sort,'none');
  assert.match(artifact.html,/"sort":"none"/);
});

test('ECharts pie, treemap and sunburst series get no funnel sort', () => {
  for(const kind of ['pie','treemap','sunburst']) {
    const {spec:option}=buildRendererSpec(stages,{...spec,kind},'echarts');
    assert.equal(option.series[0].sort,undefined,kind);
  }
});
