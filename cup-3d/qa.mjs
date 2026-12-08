import { chromium } from 'playwright';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createServer} from 'node:http';
import {resolve,dirname} from 'node:path';
const root=resolve('cup-3d'),out=resolve(process.argv[2]),mode=process.argv[3],input=process.argv[4]?JSON.parse(await readFile(process.argv[4],'utf8')):null;
await mkdir(out,{recursive:true});
const server=createServer(async(req,res)=>{try{const path=new URL(req.url,'http://localhost').pathname;const f=path==='/'?'index.html':path==='/model.json'?'model.json':null;if(!f){res.writeHead(404);return res.end();}res.setHeader('Content-Type',f.endsWith('.html')?'text/html':'application/json');res.end(await readFile(resolve(root,f)));}catch{res.writeHead(500);res.end();}});
await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const port=server.address().port;
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
try{
const page=await browser.newPage({viewport:{width:900,height:780},deviceScaleFactor:1});const errors=[];page.on('pageerror',e=>errors.push(String(e)));
await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',async route=>{const part=route.request().url().split('three@0.160.1/')[1];if(!part||part.includes('..'))return route.abort();await route.fulfill({path:resolve('cup-3d/node_modules/three',part),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}});});
await page.goto('http://127.0.0.1:'+port);await page.waitForFunction(()=>window.cupReady===true,{timeout:45000});
const result=await page.evaluate(({mode,input})=>{const lab=window.cupLab;return mode==='optimize'?lab.optimize(input||lab.base,3):{parameters:input||lab.base,metrics:lab.score(input||lab.base)};},{mode,input});
await page.evaluate(p=>window.cupLab.apply(p),result.parameters);await page.waitForTimeout(300);
await page.screenshot({path:resolve(out,mode+'-front.png')});
const before=await page.evaluate(()=>window.cupLab.info());await page.click('#top');await page.waitForTimeout(250);const top=await page.evaluate(()=>window.cupLab.info());await page.screenshot({path:resolve(out,mode+'-inside.png')});
await page.click('#side');await page.waitForTimeout(250);const side=await page.evaluate(()=>window.cupLab.info());await page.screenshot({path:resolve(out,mode+'-side.png')});await page.click('#reset');const pos=await page.evaluate(()=>window.cupLab.info());await page.click('#zoomIn');const zoom=await page.evaluate(()=>window.cupLab.info());
const cv=await page.locator('canvas').boundingBox();await page.mouse.move(cv.x+cv.width*.5,cv.y+cv.height*.5);await page.mouse.down();await page.mouse.move(cv.x+cv.width*.65,cv.y+cv.height*.55,{steps:12});await page.mouse.up();await page.waitForTimeout(200);const orbit=await page.evaluate(()=>window.cupLab.info());
const distance=(a,b)=>Math.hypot(...a.position.map((v,i)=>v-b.position[i]));
const checks={webgl:typeof before.webgl==='string',hollow_lathe_and_handle:before.meshes.some(m=>m.type==='LatheGeometry')&&before.meshes.some(m=>m.type==='TubeGeometry'),mesh_detail:before.meshes.reduce((a,b)=>a+b.vertices,0)>5000,top_view:distance(before,top)>1,side_view:distance(top,side)>1,zoom:distance(pos,zoom)>.2,drag:distance(zoom,orbit)>.2,finite_score:Number.isFinite(result.metrics.score),no_page_errors:errors.length===0};
const mobile=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
await mobile.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',async route=>{const part=route.request().url().split('three@0.160.1/')[1];if(!part||part.includes('..'))return route.abort();await route.fulfill({path:resolve('cup-3d/node_modules/three',part),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}});});
await mobile.goto('http://127.0.0.1:'+port);await mobile.waitForFunction(()=>window.cupReady===true,{timeout:45000});await mobile.evaluate(p=>window.cupLab.apply(p),result.parameters);await mobile.waitForTimeout(250);await mobile.screenshot({path:resolve(out,mode+'-mobile.png')});checks.mobile_layout=await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&document.querySelector('canvas').getBoundingClientRect().height>250);await mobile.close();
result.checks=checks;result.errors=errors;result.geometry=before.meshes;result.passed=Object.values(checks).every(Boolean);await writeFile(resolve(out,mode+'.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({mode,metrics:result.metrics,checks}));if(!result.passed)process.exitCode=1;
}finally{await browser.close();server.close();}