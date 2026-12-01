// Bounded local-only provider registration journey using TASK09's CDP pattern.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),out=root+'/docs/task13',base='http://127.0.0.1:8015';
const id='task13';
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-address=127.0.0.1','--remote-debugging-port=9235','--user-data-dir='+root+'/.local-tmp/task13/headless','about:blank'],{windowsHide:true,stdio:'ignore'});
const result={status:'RUNNING',synthetic:false,actual_institution_calls:0,hosted_completions:0,checks:[],console_errors:[],exceptions:[]};let ws,serial=0;const pending=new Map();
const pause=n=>new Promise(r=>setTimeout(r,n));
function send(method,params={}){const n=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('CDP timeout '+method)),15000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expression,label){for(let i=0;i<120;i++){if(await evaluate(expression))return;await pause(100)}throw Error('Timeout '+label)}
function check(name,value){result.checks.push({name,passed:!!value});assert.ok(value,name)}
try{
 let targets;for(let i=0;i<40;i++){try{targets=await(await fetch('http://127.0.0.1:9235/json/list')).json();break}catch{await pause(100)}}
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 ws.addEventListener('message',e=>{const m=JSON.parse(String(e.data));if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}
 if(m.method==='Runtime.exceptionThrown')result.exceptions.push(m.params.exceptionDetails.text);
 if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')result.console_errors.push(m.params.args.map(a=>a.value??a.description).join(' '));});
 await send('Runtime.enable');await send('Page.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:base+'/#overview'});
 await wait(`document.querySelector('[aria-label="Research snapshot"] option[value="task13"]')!==null`,'recovery snapshot option');
 check('Recovery snapshot is selectable as controlled answers',await evaluate(`document.querySelector('option[value="task13"]').textContent.includes('CONTROLLED ANSWERS')`));
 await evaluate(`(()=>{const el=document.querySelector('[aria-label="Research snapshot"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'task13');el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
 await wait(`document.querySelector('.section-label')?.innerText.includes('217')`,'217 controlled evaluations');
 check('Actual recovery charts render',await evaluate(`document.querySelectorAll('.recharts-surface').length>0`));
 check('Controlled unreviewed provenance is visible',await evaluate(`document.querySelector('.provenance').innerText.includes('CONTROLLED ANSWERS')&&document.querySelector('.provenance').innerText.includes('No human correctness labels')`));
 const screenshot=async name=>{const image=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(out+'/'+name,Buffer.from(image.data,'base64'))};
 await screenshot('DASHBOARD_OVERVIEW.png');
 await evaluate(`location.hash='reliability'`);await wait(`document.body.innerText.includes('Scientific status')`,'scientific status panel');
 check('Unavailable human error and breakpoint remain explicit',await evaluate(`document.body.innerText.includes('Validated judge error E')&&document.body.innerText.includes('Unavailable')&&document.body.innerText.includes('NOT_ESTABLISHED')`));
 await screenshot('DASHBOARD_SCIENTIFIC_STATUS.png');
 await evaluate(`location.hash='responses'`);await wait(`document.querySelector('button[aria-label^="Compare responses"]')!==null`,'responses');
 check('Controlled categories are visible',await evaluate(`document.querySelector('tbody')?.innerText.includes('Draft:')`));
 await evaluate(`document.querySelector('button[aria-label^="Compare responses"]').click()`);await wait(`document.querySelector('[role="dialog"]')?.innerText.includes('Draft:')`,'draft detail');
 check('Draft answer detail and judge rubric are accessible',await evaluate(`document.querySelector('[role="dialog"]').innerText.includes('grounding')&&document.querySelector('[role="dialog"]').innerText.includes('DRAFT_UNVERIFIED')`));
 await screenshot('DASHBOARD_RESPONSE_DETAIL.png');
 const call=async path=>{const response=await fetch(base+'/api/v1'+path);check('HTTP '+path,response.status===200);return response.json()};
 const [original,prior,recovery]=await Promise.all(['/experiments/task05/results?limit=1','/experiments/task12/results?limit=1','/experiments/task13/results?limit=100'].map(call));
 check('Original, TASK12 and recovery counts remain separate',original.total===200&&prior.total===205&&recovery.total===217);
 check('Actual category/score provenance is retained',recovery.items.every(r=>!r.synthetic&&!r.labels_validated&&r.controlled_category&&r.judge_request_fingerprint));
 const metrics=await call('/experiments/task13/metrics');check('Scientific eligibility retrieved from saved metrics',metrics.metrics.scientific_status.breakpoint==='NOT_ESTABLISHED'&&metrics.metrics.scientific_status.independently_validated_judge_error===null);
 const artifacts=await call('/experiments/task13/artifacts?limit=100');check('Research figures are exposed',artifacts.items.some(a=>a.filename.endsWith('.png')));
 const figure=artifacts.items.find(a=>a.filename.endsWith('.png'));const bytes=await fetch(base+figure.url);check('Actual figure download succeeds',bytes.status===200&&(await bytes.arrayBuffer()).byteLength>1000);
 const health=await call('/health');check('Web execution stays LIVE disabled',!health.live_execution_enabled);
 check('No browser exceptions or console errors',result.exceptions.length===0&&result.console_errors.length===0);
 result.status='PASS';result.screenshots=3;result.recovery_records=217;result.prior_snapshot_records=205;result.canonical_records=200;
}catch(error){result.status='PARTIAL';result.failure=error.message;try{result.context=await evaluate('document.body.innerText.slice(-1200)')}catch{}}
finally{
 await fs.writeFile(out+'/BROWSER_VERIFICATION.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({status:result.status,checks:result.checks.length,failure:result.failure,context:result.context}));
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()};chrome.kill();
}
if(result.status!=='PASS')process.exitCode=1;
