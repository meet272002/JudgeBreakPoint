// Bounded local-only provider registration journey using TASK09's CDP pattern.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),out=root+'/docs/task10b',base='http://127.0.0.1:8012';
const fixture=JSON.parse(await fs.readFile(out+'/OFFLINE_SMOKE.json','utf8')),id=fixture.experiment_id;
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-address=127.0.0.1','--remote-debugging-port=9232','--user-data-dir='+root+'/.local-tmp/task10b/headless','about:blank'],{windowsHide:true,stdio:'ignore'});
const result={status:'RUNNING',synthetic:true,actual_institution_calls:0,hosted_completions:0,checks:[],console_errors:[],exceptions:[]};let ws,serial=0;const pending=new Map();
const pause=n=>new Promise(r=>setTimeout(r,n));
function send(method,params={}){const n=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('CDP timeout '+method)),15000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expression,label){for(let i=0;i<120;i++){if(await evaluate(expression))return;await pause(100)}throw Error('Timeout '+label)}
function check(name,value){result.checks.push({name,passed:!!value});assert.ok(value,name)}
try{
 let targets;for(let i=0;i<40;i++){try{targets=await(await fetch('http://127.0.0.1:9232/json/list')).json();break}catch{await pause(100)}}
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 ws.addEventListener('message',e=>{const m=JSON.parse(String(e.data));if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}
 if(m.method==='Runtime.exceptionThrown')result.exceptions.push(m.params.exceptionDetails.text);
 if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')result.console_errors.push(m.params.args.map(a=>a.value??a.description).join(' '));});
 await send('Runtime.enable');await send('Page.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:base+'/#overview'});
 await wait(`document.querySelector('[aria-label="Research snapshot"] option[value="${id}"]')!==null`,'registered provider option');
 check('Read-only Sheshnag snapshot appears without source changes',await evaluate(`document.querySelector('[aria-label="Research snapshot"] option[value="${id}"]').textContent.includes('SHESHNAG')`));
 await evaluate(`(()=>{const el=document.querySelector('[aria-label="Research snapshot"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'${id}');el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
 await wait(`document.querySelector('.section-label')?.innerText.includes('3 evaluation records')`,'mock chart data');
 check('Mock provider provenance is explicit',await evaluate(`document.querySelector('.provenance').innerText.includes('MOCK')`));
 check('Synthetic evaluation count label is accurate',await evaluate(`document.body.innerText.includes('Synthetic evaluations')`));
 check('Actual registered three-row charts render',await evaluate(`document.querySelectorAll('.recharts-surface').length>0`));
 const image=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(out+'/SHESHNAG_MOCK_DASHBOARD.png',Buffer.from(image.data,'base64'));
 await evaluate(`location.hash='experiments'`);await wait(`document.querySelector('.history-list')?.textContent.includes('${id}')`,'provider history');
 await evaluate(`([...document.querySelectorAll('.history-list button')].find(b=>b.innerText.includes('${id}'))).click()`);
 await wait(`document.querySelector('.experiment-grid>.panel:nth-child(2) h2')?.textContent==='${id}'`,'read-only detail');
 check('Registered result cannot trigger local run/resume',await evaluate(`!document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('Run MOCK')&&!document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('Resume existing run')`));
 const provider=await(await fetch(base+'/api/v1/providers/sheshnag')).json();check('Provider status is local and campus verification deferred',!provider.network_called&&provider.remote_verification==='DEFERRED_CAMPUS_ACCESS_REQUIRED');
 const historical=await(await fetch(base+'/api/v1/experiments/task05/results?limit=100')).json();check('Canonical 200 actual records remain separate',historical.total===200&&historical.items.every(r=>r.synthetic===false));
 check('No browser exceptions or console API errors',result.exceptions.length===0&&result.console_errors.length===0);
 result.status='PASS';
}catch(error){result.status='PARTIAL';result.failure=error.message;try{result.context=await evaluate('document.body.innerText.slice(-1200)')}catch{}}
finally{
 await fs.writeFile(out+'/BROWSER_VERIFICATION.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({status:result.status,checks:result.checks.length,failure:result.failure,context:result.context}));
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()};chrome.kill();
}
if(result.status!=='PASS')process.exitCode=1;
