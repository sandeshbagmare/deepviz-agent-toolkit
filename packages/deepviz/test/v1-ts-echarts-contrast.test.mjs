import assert from 'node:assert/strict';
import test from 'node:test';
import {buildRendererSpec} from '../dist/index.js';

function luminance(hex) {
  const channels=hex.replace('#','').match(/../g).map(value=>parseInt(value,16)/255).map(value=>value<=0.04045?value/12.92:((value+0.055)/1.055)**2.4);
  return channels[0]*0.2126+channels[1]*0.7152+channels[2]*0.0722;
}
function contrast(a,b) {
  const values=[luminance(a),luminance(b)].sort((x,y)=>y-x);
  return (values[0]+0.05)/(values[1]+0.05);
}
const rows=[{region:'North',orders:44,revenue:90},{region:'South',orders:46,revenue:130}];
for(const theme of ['light','dark']) {
  for(const kind of ['bar','line','area','scatter','bubble','histogram','heatmap']) {
    test(`ECharts ${theme} ${kind} emits readable axis text and subdued theme grids`,()=>{
      const numeric=['scatter','bubble','histogram'].includes(kind);
      const spec={kind,theme,x:numeric?'orders':'region',y:'revenue',aggregation:'none',...(kind==='heatmap'?{y:'region',color:'orders'}:{})};
      const option=buildRendererSpec(rows,spec,'echarts').spec;
      const surface=option.backgroundColor==='white'?'#ffffff':option.backgroundColor;
      for(const axis of [option.xAxis,option.yAxis]) {
        assert.match(axis.axisLabel?.color??'',/^#[0-9a-f]{6}$/i,'emit an explicit label color rather than ECharts low-contrast default');
        assert.ok(contrast(axis.axisLabel.color,surface)>=4.5,'normal axis labels need at least 4.5:1');
        assert.ok(contrast(axis.nameTextStyle.color,surface)>=4.5,'axis titles need at least 4.5:1');
        assert.equal(axis.splitLine.lineStyle.color,theme==='dark'?'#2b3243':'#e4e7ec');
        assert.equal(axis.axisLine.lineStyle.color,theme==='dark'?'#475066':'#c3c8d0');
        assert.equal(axis.axisTick.lineStyle.color,axis.axisLine.lineStyle.color);
      }
    });
  }
  test(`ECharts ${theme} dashboard inheritance retains readable ticks and max values`,()=>{
    const result=buildRendererSpec([...rows,{region:'North',orders:40,revenue:30}],{kind:'dashboard',theme,x:'region',y:'orders',aggregation:'max',charts:[{kind:'bar'}]},'echarts');
    const child=result.children[0];
    assert.equal(child.chart_spec.theme,theme);
    assert.deepEqual(child.normalized.records.map(row=>row.orders),[44,46]);
    const option=child.spec;
    const surface=option.backgroundColor==='white'?'#ffffff':option.backgroundColor;
    for(const axis of [option.xAxis,option.yAxis])assert.ok(contrast(axis.axisLabel?.color??'#6e7079',surface)>=4.5,'inherited dark panels must not inherit dim default ticks');
  });
}
