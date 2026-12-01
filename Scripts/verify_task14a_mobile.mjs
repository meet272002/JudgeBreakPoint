// Bounded local-only provider registration journey using TASK09's CDP pattern.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),out=root+'/docs/task14a',base='http://localhost:5173';
const id='task13',finishOnly=process.argv.includes('--finish-mock');
if(finishOnly){const prior=JSON.parse(await fs.readFile(out+'/BROWSER_INITIAL_EVIDENCE.json','utf8'));globalThis.priorJourney=prior;}
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-address=127.0.0.1','--remote-debugging-port=9237','--user-data-dir='+root+'/.local-tmp/task14a/mobile-headless','about:blank'],{windowsHide:true,stdio:'ignore'});
const result={status:'RUNNING',synthetic:false,actual_institution_calls:0,hosted_completions:0,pages:[],checks:[],console_errors:[],exceptions:[]};let ws,serial=0;const pending=new Map();
const pause=n=>new Promise(r=>setTimeout(r,n));
function send(method,params={}){const n=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('CDP timeout '+method)),15000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expression,label){for(let i=0;i<120;i++){if(await evaluate(expression))return;await pause(100)}throw Error('Timeout '+label)}
function check(name,value){result.checks.push({name,passed:!!value});assert.ok(value,name)}
try{
 let targets;for(let i=0;i<40;i++){try{targets=await(await fetch('http://127.0.0.1:9237/json/list')).json();break}catch{await pause(100)}}
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 ws.addEventListener('message',e=>{const m=JSON.parse(String(e.data));if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}
 if(m.method==='Runtime.exceptionThrown')result.exceptions.push(m.params.exceptionDetails.text);
 if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')result.console_errors.push(m.params.args.map(a=>a.value??a.description).join(' '));});
 await send('Runtime.enable');await send('Page.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:base+'/#overview'});
 await wait(`document.querySelector('option[value="task13"]')!==null`,'snapshot');
 await evaluate(`(()=>{const el=document.querySelector('[aria-label="Research snapshot"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'task13');el.dispatchEvent(new Event('change',{bubbles:true}));location.hash='reliability'})()`);
 await wait(`document.querySelector('.scientific-status-grid')!==null`,'scientific status');
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
 check('Scientific status cards stack at 390px',await evaluate(`getComputedStyle(document.querySelector('.scientific-status-grid')).gridTemplateColumns.split(' ').length===1`));
 check('Scientific value labels fit without word fragmentation',await evaluate(`[...document.querySelectorAll('.scientific-status-grid .stat strong')].every(e=>e.scrollWidth<=e.clientWidth+1)`));
 check('No viewport overflow at 390px',await evaluate(`document.documentElement.scrollWidth<=innerWidth+2`));
 const shot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(out+'/RESPONSIVE_SCIENTIFIC_STATUS.png',Buffer.from(shot.data,'base64'));
 check('No browser exceptions or console errors',result.exceptions.length===0&&result.console_errors.length===0);result.status='PASS';
}catch(error){result.status='PARTIAL';result.failure=error.message}
finally{await fs.writeFile(out+'/BROWSER_MOBILE_FINAL.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({status:result.status,checks:result.checks.length,failure:result.failure}));if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()};chrome.kill()}
if(result.status!=='PASS')process.exitCode=1;
