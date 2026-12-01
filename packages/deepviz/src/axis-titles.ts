import type {ChartSpec,DataRecord} from './models.js';

export interface AxisTitles {x:string;y:string;color:string|null;size:string|null}
const reductions:Record<string,string>={sum:'Sum',mean:'Mean',min:'Min',max:'Max'};
const phrase=(name:string)=>name.replaceAll('_',' ').trim()||name;
export function fieldLabel(name:string|null):string {
  if(!name)return '';
  const [first,...rest]=Array.from(phrase(name));
  return (first?.toUpperCase()??'')+rest.join('');
}
export function measureLabel(field:string|null,reduction:string|null):string {
  if(reduction==='count' || field===null)return 'Count';
  const name=reductions[reduction??''];
  return name?`${name} of ${phrase(field)}`:fieldLabel(field);
}
// Resolve once like Python _fields, so inferred titles name the fields actually drawn.
export function axisFields(records:DataRecord[],spec:ChartSpec):{x:string|null;y:string|null;heat:string|null} {
  const fields=[...new Set(records.flatMap(row=>Object.keys(row)))];
  const numeric=fields.filter(key=>records.some(row=>typeof row[key]==='number'));
  let x=spec.x??fields.find(key=>!numeric.includes(key))??fields[0]??null;
  let y=spec.y??numeric.find(key=>key!==x)??numeric[0]??null;
  if(spec.aggregation==='count' && spec.y===null && spec.kind!=='heatmap')y='count';
  if(spec.kind==='histogram' && spec.x===null)x=spec.y??numeric.find(key=>key!=='index')??x;
  return {x,y,heat:spec.color??(spec.kind==='heatmap'?'count':y)};
}
function appliedReduction(records:DataRecord[],spec:ChartSpec):string|null {
  if(spec.aggregation==='count' || spec.aggregation in reductions)return spec.aggregation;
  if(spec.aggregation!=='auto')return null;
  if(spec.kind==='heatmap')return spec.color===null?'count':'sum';
  if(!['bar','pie','radar','treemap','sunburst','funnel'].includes(spec.kind))return null;
  const prefix=records.slice(0,32);
  const categorical=prefix.flatMap(row=>Object.keys(row).filter(key=>['string','boolean'].includes(typeof row[key])));
  const numeric=prefix.flatMap(row=>Object.keys(row).filter(key=>typeof row[key]==='number'));
  const scalar=prefix.length>0 && prefix.every(row=>Object.keys(row).length===2 && Object.hasOwn(row,'index') && Object.hasOwn(row,'value'));
  const x=spec.x===null && scalar?(categorical.includes('value') && !numeric.includes('value')?'value':null):spec.x??categorical[0]??null;
  if(x===null || !categorical.includes(x))return null;
  if(spec.y!==null)return 'sum';
  const measure=Object.keys(prefix[0]??{}).find(key=>key!==x && key!==spec.color);
  return measure===undefined || measure==='count'?'count':'sum';
}
/** Exact D-008/D-008a wording; pinned by the shared Python/TS fixture. */
export function axisTitles(records:DataRecord[],spec:ChartSpec):AxisTitles {
  const {x,y,heat}=axisFields(records,spec),reduction=appliedReduction(records,spec);
  const color=spec.color?fieldLabel(spec.color):null;
  const size=spec.size?(reduction && spec.size===y?measureLabel(spec.size,reduction):fieldLabel(spec.size)):null;
  if(spec.kind==='geo')return {x:'Longitude',y:'Latitude',color,size};
  if(spec.kind==='heatmap')return {x:fieldLabel(x),y:fieldLabel(y),color:measureLabel(heat,reduction),size};
  if(spec.kind==='histogram') {
    const binnedX=!x || records.some(row=>typeof row[x]==='number');
    return {x:fieldLabel(binnedX?x:y),y:reduction===null && records.length>=spec.max_points?'Count of sampled rows':'Count',color,size};
  }
  return {x:fieldLabel(x),y:measureLabel(y,reduction),color,size};
}
