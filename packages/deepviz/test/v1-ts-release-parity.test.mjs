import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec} from '../dist/index.js';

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
