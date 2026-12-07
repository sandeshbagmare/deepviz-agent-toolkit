// Original #116 fixture/seed: four per-region maxima must be 44, 46, 51, 59, never sums.
export const regions=['North','South','East','West'];
let seed=7;
const rnd=()=>(seed=seed*16807%2147483647)/2147483647;
export const rows=regions.flatMap((region,r)=>['2026-01','2026-02','2026-03'].flatMap((month,m)=>['Web','Store'].map((channel,c)=>({
  region,month,channel,orders:Math.round(20+r*6+m*4+c*9+rnd()*10),revenue:Math.round(900+r*150+m*80+c*300+rnd()*200),
}))));
export const dashboard={kind:'dashboard',title:'Regional orders',theme:'dark',x:'region',y:'orders',aggregation:'max',
  max_points:50,width:1100,height:700,columns:2,charts:[{kind:'bar',title:'Largest order count by region'},
    {kind:'pie',title:'Share of largest order counts'},
    {kind:'line',title:'Revenue by month',x:'month',y:'revenue',aggregation:'sum'}]};
export const cases=[
  {id:'inherit',data:rows,spec:dashboard},
  {id:'explicit-defaults',data:rows,spec:{...dashboard,color:'channel',charts:[{kind:'bar',x:null,y:null,color:null,size:null,
    data_path:null,format:'auto',aggregation:'auto',max_points:2000,theme:'light',width:900,height:520,span:12,x_title:'',unit:'ms',number_format:'compact'}]}},
  {id:'size-color',data:[{a:1,b:4,s:2,c:'west'},{a:2,b:8,s:5,c:'east'}],spec:{kind:'dashboard',x:'a',y:'b',size:'s',color:'c',
    aggregation:'none',theme:'dark',charts:[{kind:'bubble'},{kind:'scatter',size:null}]}},
  {id:'paths-counts',data:{page:{items:rows},other:{items:rows.slice(0,2)}},spec:{...dashboard,data_path:'page.items',format:'json',
    charts:[{kind:'bar'},{kind:'bar',data_path:'other.items',format:'auto'}]}},
  {id:'null-path',data:{values:[3,6,9],measure:[10,20,30]},spec:{kind:'dashboard',data_path:'values',aggregation:'none',
    charts:[{kind:'bar',x:'index',y:'value'},{kind:'bar',data_path:null,x:'values',y:'measure'}]}},
  {id:'capped-columns',data:rows,spec:{...dashboard,width:900,height:520,columns:6,charts:[{kind:'bar',span:12}]}},
  {id:'minimum',data:rows,spec:{...dashboard,width:240,height:200,columns:6}},
  {id:'validated',data:rows,spec:dashboard,validated:true},
  {id:'single',data:rows,spec:{kind:'bar',x:'region',y:'orders',aggregation:'max',theme:'dark'}},
];
