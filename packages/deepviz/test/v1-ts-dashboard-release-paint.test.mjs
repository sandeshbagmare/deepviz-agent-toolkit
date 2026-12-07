import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright';
import {render} from '@deepviz/agent-toolkit';
import {rows,regions,dashboard} from './v1-ts-dashboard-release-fixtures.mjs';

const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
function contrast(a,b) {
  const luminance=color=>{
    if(color==='white') color='#ffffff';
    const rgb=color.startsWith('#')?color.slice(1).match(/../g).map(value=>parseInt(value,16)):color.match(/[\d.]+/g).slice(0,3).map(Number);
    const c=rgb.map(value=>value/255<=0.04045?value/255/12.92:((value/255+0.055)/1.055)**2.4);
    return c[0]*0.2126+c[1]*0.7152+c[2]*0.0722;
  };
  const x=luminance(a),y=luminance(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);
}

test('TS-1 real dashboards preserve max/sum data, theme contrast and grid boxes',async t=>{
  const root=resolve('.'),imported=fileURLToPath(import.meta.resolve('@deepviz/agent-toolkit'));
  assert.equal(imported,join(root,'packages/deepviz/dist/index.js'));
  const identity={source:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),node:process.version,imported,
    hashes:Object.fromEntries(await Promise.all(['src/render.ts','src/renderers.ts','dist/render.js','dist/renderers.js'].map(async name=>[name,hash(await readFile(join(root,'packages/deepviz',name)))])))};
  const runtimes=Object.fromEntries(await Promise.all(Object.entries({echarts:'echarts/dist/echarts.min.js',plotly:'plotly.js-dist-min/plotly.min.js'})
    .map(async([key,path])=>[key,await readFile(join(root,'node_modules',path))])));
  identity.runtimeHashes=Object.fromEntries(Object.entries(runtimes).map(([key,bytes])=>[key,hash(bytes)]));
  const save=process.env.GITHUB_WORKFLOW==='npm package' && process.versions.node.startsWith('24.');
  const output=save?join(process.env.RUNNER_TEMP,'packed','ts-dashboard-release'):null;
  if(output) await mkdir(output,{recursive:true});
  const browser=await chromium.launch({headless:true}),observations=[];
  identity.chromium=browser.version();
  try {
    for(const engine of ['echarts','plotly','svg']) for(const theme of ['light','dark']) for(const width of [1280,1920,320]) {
       await t.test(`${engine}/${theme}/${width}`,async t=>{
        const viewport={width,height:width===1280?800:1080},spec={...dashboard,theme,width:width===320?240:1100,height:width===320?200:700};
        const artifact=render(rows,spec,engine,{assets:{echarts:'/echarts.js',plotly:'/plotly.js'}});
        if(width===320) for(const child of artifact.renderer_spec.children) assert.deepEqual([child.chart_spec.width,child.chart_spec.height],[240,280]);
        const id=`${engine}-${theme}-${width}`,record={id,viewport,spec,identity,renderer:artifact.renderer_spec,
          counts:{input:artifact.input_count,output:artifact.output_count},errors:[],external:[],failed:[]};
        observations.push(record);
        const page=await browser.newPage({viewport,deviceScaleFactor:1,locale:'en-US',timezoneId:'UTC'});
        try {
          await page.addInitScript(()=>{
            globalThis.dashboardText=[];
             globalThis.dashboardPieText=[];
             globalThis.dashboardAxes=[];
            const original=CanvasRenderingContext2D.prototype.fillText;
            CanvasRenderingContext2D.prototype.fillText=function(text,...args){
               const chart=this.canvas.closest('.chart');
               if(['chart-0','chart-2'].includes(chart?.id)) {
                 const value=String(text),m=this.measureText(value),transform=this.getTransform();
                 const left=args[0]-(this.textAlign==='center'?m.width/2:['right','end'].includes(this.textAlign)?m.width:0);
                 const points=[[left,args[1]-m.actualBoundingBoxAscent],[left+m.width,args[1]-m.actualBoundingBoxAscent],
                   [left,args[1]+m.actualBoundingBoxDescent],[left+m.width,args[1]+m.actualBoundingBoxDescent]].map(([x,y])=>transform.transformPoint({x,y}));
                 const bounds=this.canvas.getBoundingClientRect(),sx=bounds.width/this.canvas.width,sy=bounds.height/this.canvas.height;
                 globalThis.dashboardAxes.push({chart:chart.id,text:value,fill:this.fillStyle,alpha:this.globalAlpha,
                   left:bounds.left+Math.min(...points.map(p=>p.x))*sx,right:bounds.left+Math.max(...points.map(p=>p.x))*sx,
                   top:bounds.top+Math.min(...points.map(p=>p.y))*sy,bottom:bounds.top+Math.max(...points.map(p=>p.y))*sy});
               }
              if(chart?.id==='chart-0') globalThis.dashboardText.push({text:String(text),fill:this.fillStyle,alpha:this.globalAlpha});
              if(chart?.id==='chart-1') {
                const value=String(text),metrics=this.measureText(value),transform=this.getTransform(),scale=this.canvas.width/this.canvas.getBoundingClientRect().width;
                const start=this.textAlign==='center'?args[0]-metrics.width/2:this.textAlign==='right'?args[0]-metrics.width:args[0];
                const end=start+metrics.width,left=(transform.a*start+transform.e)/scale,right=(transform.a*end+transform.e)/scale;
                const heightScale=this.canvas.height/this.canvas.getBoundingClientRect().height;
                const top=(transform.d*(args[1]-metrics.actualBoundingBoxAscent)+transform.f)/heightScale;
                const bottom=(transform.d*(args[1]+metrics.actualBoundingBoxDescent)+transform.f)/heightScale;
                globalThis.dashboardPieText.push({text:value,fill:this.fillStyle,alpha:this.globalAlpha,left,right,top,bottom});
              }
              return original.call(this,text,...args);
            };
          });
          page.on('pageerror',error=>record.errors.push(String(error)));
          page.on('console',message=>{if(message.type()==='error')record.errors.push(message.text());});
          page.on('requestfailed',request=>record.failed.push(request.url()));
          await page.route('**/*',route=>{
            const url=new URL(route.request().url());
            if(url.origin!=='http://deepviz.test') {record.external.push(url.href);return route.abort();}
            const runtime=runtimes[url.pathname.slice(1).replace('.js','')];
            return route.fulfill({contentType:runtime?'text/javascript':'text/html',body:runtime??artifact.html});
          });
          await page.goto('http://deepviz.test');
          await page.waitForFunction(()=>globalThis.deepvizReady===true);
          await page.evaluate(()=>document.fonts.ready);
          record.metrics=await page.evaluate(({engine,width})=>{
            const box=node=>{const r=node.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};};
            const chart=document.getElementById('chart-0'),option=engine==='echarts'?echarts.getInstanceByDom(chart).getOption():null;
            const pie=engine==='echarts'&&width===320?document.getElementById('chart-1'):null;
            const pieOption=pie?echarts.getInstanceByDom(pie).getOption():null;
            const texts=engine==='echarts'?globalThis.dashboardText:[...chart.querySelectorAll(engine==='plotly'?'.xtick text,.ytick text':'svg text')]
              .map(node=>({text:engine==='svg'?[...node.childNodes].filter(child=>child.nodeType===3).map(child=>child.textContent).join(''):node.textContent,
                fill:getComputedStyle(node).fill,alpha:1,box:box(node)}));
            const marks=engine==='echarts'?echarts.getInstanceByDom(chart).getModel().getSeriesByIndex(0).getData():null;
            const painted=engine==='echarts'?Array.from({length:marks.count()},(_,i)=>marks.getItemLayout(i)):
              [...chart.querySelectorAll(engine==='plotly'?'.barlayer .point path':'rect.mark')].map(box);
             const axisTitles=engine==='echarts'?globalThis.dashboardAxes:[0,2].flatMap(index=>[...document.getElementById(`chart-${index}`).querySelectorAll(engine==='plotly'?'.xtitle,.ytitle':'svg text')]
               .map(node=>({chart:`chart-${index}`,text:node.textContent,fill:getComputedStyle(node).fill,alpha:1,...box(node)})));
             return {ready:globalThis.deepvizErrors,body:getComputedStyle(document.body).backgroundColor,
              background:option?.backgroundColor??(engine==='plotly'?chart._fullLayout?.plot_bgcolor:getComputedStyle(document.body).backgroundColor),
              texts,painted,values:option?option.series[0].data:engine==='plotly'?chart.data?.[0]?.y??[]:[...chart.querySelectorAll('rect.mark title')].map(node=>Number(node.textContent.split(': ').at(-1))),
               axisTitles,heading:box(document.querySelector('h1')),viewportWidth:innerWidth,
               main:box(document.querySelector('main')),panels:[...document.querySelectorAll('.chart')].map(node=>({box:box(node),scroll:node.scrollWidth,client:node.clientWidth})),
              overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,
              pie:pie?{data:pieOption.series[0].data.map(item=>({name:item.name,value:item.value})),texts:globalThis.dashboardPieText,panel:{...box(pie),scroll:pie.scrollWidth,client:pie.clientWidth}}:null};
          },{engine,width});
          if(output) {
            const png=await page.screenshot({fullPage:true});
            await writeFile(join(output,`${id}.png`),png);await writeFile(join(output,`${id}.html`),artifact.html);
            record.png={sha256:hash(png),bytes:png.length};
            const copy=await page.evaluate(async encoded=>{
              const image=new Image();image.src=`data:image/png;base64,${encoded}`;await image.decode();
              const canvas=document.createElement('canvas');canvas.width=Math.min(1600,image.width);
              canvas.height=Math.round(image.height*canvas.width/image.width);
              canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height);
              return {width:canvas.width,height:canvas.height,data:canvas.toDataURL('image/png').split(',')[1]};
            },png.toString('base64'));
            const bytes=Buffer.from(copy.data,'base64');assert.ok(bytes.length<=300000,'bounded publication copy');
            await writeFile(join(output,`pub-${id}.png`),bytes);
            record.publication={width:copy.width,height:copy.height,bytes:bytes.length,sha256:hash(bytes),transform:'browser canvas proportional downscale to <=1600px; originals retained'};
          }
          const {metrics}=record;
          assert.deepEqual(metrics.ready,[]);assert.deepEqual(record.errors,[]);assert.deepEqual(record.failed,[]);assert.deepEqual(record.external,[]);
          assert.deepEqual(metrics.values,[44,46,51,59],'painted bar values are maxima, never default sums');
          assert.equal(artifact.input_count,24);assert.equal(artifact.output_count,11);
          assert.equal(metrics.main.width,spec.width,'actual grid honors the requested dashboard width');
          assert.ok(metrics.overflow<=0);assert.ok(metrics.panels.every(panel=>panel.scroll<=panel.client),'no native child clipped inside a scroll area');
          assert.equal(metrics.painted.length,4);
          const labels=metrics.texts.filter(node=>regions.includes(node.text)||/^\d[\d,.]*$/.test(node.text));
          for(const region of regions) assert.ok(labels.some(node=>node.text===region),`${region} remains visible`);
          for(const label of labels) assert.ok(label.alpha===1 && contrast(label.fill,metrics.background)>=4.5,`${label.text}: actual painted ${label.fill} on ${metrics.background}`);
          for(const mark of metrics.painted) assert.ok(Object.values(mark).every(value=>typeof value!=='number'||Number.isFinite(value)));
           if(engine==='echarts'&&width===320) {
            const expected=regions.map((name,index)=>({name,value:[44,46,51,59][index]}));
            assert.deepEqual(metrics.pie.data,expected,'each legend category stays associated with its source slice value');
            for(const {name,value} of expected) {
              const label=metrics.pie.texts.find(item=>item.text===`${name} · ${value}`);
              assert.ok(label,`minimum-width pie visibly identifies ${name} and its value ${value}`);
              assert.ok(label.left>=0&&label.right<=metrics.pie.panel.width&&label.top>=0&&label.bottom<=metrics.pie.panel.height,`${name} stays within the pie canvas`);
              assert.ok(label.alpha===1&&contrast(label.fill,metrics.background)>=4.5,`${name} remains readable in ${theme} theme`);
             }
           }
           await t.test('painted D-008 titles fit each Cartesian panel',()=>{
            for(const [index,titles] of [[0,['Region','Max of orders']],[2,['Month','Sum of revenue']]]) for(const text of titles) {
             const title=metrics.axisTitles.find(item=>item.chart===`chart-${index}`&&item.text===text),panel=metrics.panels[index].box;
             assert.ok(title,`chart-${index} paints axis title ${text}`);
             assert.ok(title.alpha===1&&contrast(title.fill,metrics.background)>=4.5,`${text} readable in ${theme}`);
             assert.ok(title.left>=panel.left&&title.right<=panel.right&&title.top>=panel.top&&title.bottom<=panel.bottom,`${text} fits inside its chart`);
            }
           });
           if(width===1920) await t.test('wide dashboard header and grid are centered together',()=>{
             assert.ok(Math.abs(metrics.main.left-(metrics.viewportWidth-metrics.main.right))<=1,'whole dashboard has balanced wide-page margins');
             assert.ok(Math.abs(metrics.heading.left-metrics.main.left)<=1&&Math.abs(metrics.heading.right-metrics.main.right)<=1,'header and grid share the centered content block');
           });
        } catch(error) {record.failure=String(error);throw error;}
        finally {if(output)await writeFile(join(output,'observations.json'),JSON.stringify(observations,null,2));await page.close();}
      });
    }
  } finally {await browser.close();console.log('TS dashboard source/import/runtime identity:',JSON.stringify(identity));}
});
