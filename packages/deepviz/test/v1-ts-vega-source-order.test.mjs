import test from 'node:test';
import assert from 'node:assert/strict';
import {buildRendererSpec} from '../dist/index.js';

// Python _vega (#76) sets sort null on nominal and ordinal x, y, column and color channels that have no sort,
// because Vega-Lite otherwise sorts discrete domains alphabetically.
const months=[{month:'Jan',revenue:12},{month:'Feb',revenue:18},{month:'Mar',revenue:15}];

test('Vega bar keeps the source order of nominal x categories like Python (#76)', () => {
  const {spec}=buildRendererSpec(months,{kind:'bar',x:'month',y:'revenue',aggregation:'none'},'vega');
  assert.equal(spec.encoding.x.type,'nominal');
  assert.equal(spec.encoding.x.sort,null,'Vega-Lite sorts nominal domains alphabetically (Feb, Jan, Mar) without sort null');
});

test('Vega heatmap keeps the source order of both nominal axes', () => {
  const cells=['Mon','Tue','Wed','Thu','Fri'].flatMap((day,d)=>['Morning','Evening'].map((part,p)=>({day,part,visits:10+d+p})));
  const {spec}=buildRendererSpec(cells,{kind:'heatmap',x:'day',y:'part',color:'visits'},'vega');
  assert.deepEqual([spec.encoding.x.sort,spec.encoding.y.sort],[null,null]);
  assert.equal('sort' in spec.encoding.color,false,'the quantitative color scale has no domain order');
});

test('Vega color groups and pie legends keep source order', () => {
  const rows=months.flatMap(row=>[{...row,channel:'Web'},{...row,channel:'Store',revenue:row.revenue-5}]);
  const line=buildRendererSpec(rows,{kind:'line',x:'month',y:'revenue',color:'channel',aggregation:'none'},'vega').spec;
  assert.deepEqual([line.encoding.x.sort,line.encoding.color.sort],[null,null]);
  const pie=buildRendererSpec(months,{kind:'pie',x:'month',y:'revenue'},'vega').spec;
  assert.equal(pie.encoding.color.sort,null);
});

test('Vega leaves quantitative channels unsorted', () => {
  const {spec}=buildRendererSpec([{n:3,revenue:1},{n:1,revenue:2}],{kind:'scatter',x:'n',y:'revenue'},'vega');
  assert.equal('sort' in spec.encoding.x,false);
  assert.equal('sort' in spec.encoding.y,false);
});
