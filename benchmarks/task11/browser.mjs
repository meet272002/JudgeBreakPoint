// Reuses TASK09's native CDP approach with a new headless-only private profile.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),base='http://127.0.0.1:8011',probe=process.argv.includes('--probe'),out=root+'/docs/task11';
const profile=root+'/.local-tmp/task11/browser-'+(probe?'probe':'final');
const browser=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-address=127.0.0.1','--remote-debugging-port=9231','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
const report={status:'RUNNING',synthetic:true,method:'Isolated installed Chrome headless/native CDP; actual synthetic localhost API',checks:[],requests:[],console_errors:[],exceptions:[],hosted_calls:0};
const pause=ms=>new Promise(r=>setTimeout(r,ms));let ws,serial=0;const pending=new Map();let selected=false;
async function send(method,params={}){const id=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('CDP timeout '+method)),15000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expression,name){for(let i=0;i<100;i++){if(await evaluate(expression))return;await pause(100)}throw Error('Timeout '+name)}
async function check(name,value){report.checks.push({name,passed:!!value});assert.ok(value,name)}
async function screenshot(name){const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(out+'/'+name,Buffer.from(r.data,'base64'))}
async function select(count){await evaluate(`(()=>{const el=document.querySelector('[aria-label="Research snapshot"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'api_synthetic_${count}');el.dispatchEvent(new Event('change',{bubbles:true}))})()`)}
try{
 let targets;for(let i=0;i<40;i++){try{targets=await(await fetch('http://127.0.0.1:9231/json/list')).json();break}catch{await pause(100)}}
 assert.ok(targets?.[0]);ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 ws.addEventListener('message',event=>{const m=JSON.parse(String(event.data));if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}
 if(selected&&m.method==='Runtime.exceptionThrown')report.exceptions.push(m.params.exceptionDetails.text);
 if(selected&&m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')report.console_errors.push(m.params.args.map(x=>x.value??x.description).join(' '));
 if(m.method==='Network.requestWillBeSent'&&m.params.request.url.startsWith(base+'/api/'))report.requests.push(new URL(m.params.request.url).pathname+new URL(m.params.request.url).search);
 });
 await send('Runtime.enable');await send('Page.enable');await send('Network.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await send('Page.navigate',{url:base+'/#overview'});
 await wait(`document.querySelector('[aria-label="Research snapshot"] option[value="api_synthetic_50000"]')!==null`,'synthetic history');
 selected=true;await select(200);await wait(`document.querySelector('.section-label')?.innerText.includes('200 evaluation records')`,'200 rows');
 await check('Small synthetic charts render with complete n=200',await evaluate(`document.querySelectorAll('.recharts-surface').length>0&&document.body.innerText.includes('MOCK')`));
 await select(50000);await wait(`document.querySelector('[role="alert"]')?.textContent.includes('5000')`,'large chart guard');
 await check('Large charts reject oversize data explicitly rather than label one page as total',await evaluate(`document.querySelectorAll('.recharts-surface').length===0`));
 await evaluate(`location.hash='responses'`);await pause(600);
 if(probe){
   report.observed=await evaluate('document.body.innerText.slice(-1800)');
   report.defect=await evaluate(`document.querySelector('.table-wrap')===null&&document.body.innerText.includes('5000')`);
   await screenshot('dashboard_before.png');report.status='OBSERVED_DEFECT';
 }else{
   await wait(`document.querySelectorAll('tbody tr').length===10`,'large paginated explorer');
   await check('50,000-row explorer renders bounded ten-row page',await evaluate(`document.querySelector('.pagination').innerText.includes('50,000')||document.querySelector('.pagination').innerText.includes('50000')`));
   const first=await evaluate(`document.querySelector('tbody tr').innerText`);
   await evaluate(`document.querySelector('button[aria-label="Next page"]').click()`);await wait(`document.querySelector('tbody tr')&&document.querySelector('tbody tr').innerText!==${JSON.stringify(first)}`,'next page');
   await check('Next page makes offset=10 HTTP request',report.requests.some(u=>u.includes('api_synthetic_50000/results?')&&u.includes('offset=10')));
   await evaluate(`(()=>{const el=document.querySelector('[aria-label="Filter candidate"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'SIM_CANDIDATE_0');el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
   await wait(`document.querySelector('.pagination')?.innerText.replaceAll(',','').includes('25000')`,'candidate filter');
   await check('Candidate filtering resets pagination and returns 25,000 matching rows',report.requests.some(u=>u.includes('candidate=SIM_CANDIDATE_0')&&u.includes('offset=0')));
   await screenshot('dashboard_large_explorer.png');
   report.responsiveness_ms=await evaluate(`new Promise(r=>{const t=performance.now();requestAnimationFrame(()=>r(performance.now()-t))})`);
   await check('Animation frame responds within 500 ms after large page load',report.responsiveness_ms<500);
   await check('No page overflow at 1440 px',await evaluate('document.documentElement.scrollWidth<=innerWidth+1'));
   const urls=report.requests.filter(u=>u.includes('api_synthetic_50000/results'));
   await check('All large result requests bounded to <=100 rows',urls.every(u=>Number(new URL(u,base).searchParams.get('limit'))<=100));
   await check('Large snapshot request count bounded',urls.length<15);
   await check('No post-selection JavaScript exceptions/console errors',!report.exceptions.length&&!report.console_errors.length);
   report.status='PASS';
 }
}catch(error){report.status='PARTIAL';report.failure=error.message;try{report.context=await evaluate('document.body.innerText.slice(-1400)')}catch{}}
finally{
 await fs.writeFile(out+'/browser'+(probe?'_before':'')+'.json',JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify({status:report.status,checks:report.checks.length,defect:report.defect,failure:report.failure,context:report.context}));
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()};browser.kill();
}
if(report.status==='PARTIAL')process.exitCode=1;
