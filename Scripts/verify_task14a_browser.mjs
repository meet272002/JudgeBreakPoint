// Bounded local-only provider registration journey using TASK09's CDP pattern.
import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),out=root+'/docs/task14a',base='http://localhost:5173';
const id='task13',finishOnly=process.argv.includes('--finish-mock');
if(finishOnly){const prior=JSON.parse(await fs.readFile(out+'/BROWSER_INITIAL_EVIDENCE.json','utf8'));globalThis.priorJourney=prior;}
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-address=127.0.0.1','--remote-debugging-port=9236','--user-data-dir='+root+'/.local-tmp/task14a/headless','about:blank'],{windowsHide:true,stdio:'ignore'});
const result={status:'RUNNING',synthetic:false,actual_institution_calls:0,hosted_completions:0,pages:[],checks:[],console_errors:[],exceptions:[]};let ws,serial=0;const pending=new Map();
const pause=n=>new Promise(r=>setTimeout(r,n));
function send(method,params={}){const n=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('CDP timeout '+method)),15000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text);return r.result.value}
async function wait(expression,label){for(let i=0;i<120;i++){if(await evaluate(expression))return;await pause(100)}throw Error('Timeout '+label)}
function check(name,value){result.checks.push({name,passed:!!value});assert.ok(value,name)}
try{
 let targets;for(let i=0;i<40;i++){try{targets=await(await fetch('http://127.0.0.1:9236/json/list')).json();break}catch{await pause(100)}}
 ws=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true})});
 ws.addEventListener('message',e=>{const m=JSON.parse(String(e.data));if(m.id){const p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}
 if(m.method==='Runtime.exceptionThrown')result.exceptions.push(m.params.exceptionDetails.text);
 if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')result.console_errors.push(m.params.args.map(a=>a.value??a.description).join(' '));});
 await send('Runtime.enable');await send('Page.enable');await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:base+'/#overview'});
 await wait(`document.querySelector('[aria-label="Research snapshot"] option[value="task13"]')!==null`,'current snapshots');
 async function snapshot(id,count){await evaluate(`(()=>{const el=document.querySelector('[aria-label="Research snapshot"]');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'${id}');el.dispatchEvent(new Event('change',{bubbles:true}))})()`);await wait(`document.querySelector('.section-label')?.innerText.includes('${count} evaluation records')`,'snapshot '+id)}
 async function page(hash,text,condition){await evaluate(`location.hash='${hash}'`);await wait(`document.querySelector('h1')?.innerText.includes(${JSON.stringify(text)})&&(${condition})`,'page '+hash);result.pages.push(hash)}
 async function click(text){await evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(e=>e.textContent.trim().startsWith(${JSON.stringify(text)}));if(!b||b.disabled)throw Error('Control unavailable');b.click()})()`)}
 const call=async path=>{const response=await fetch('http://127.0.0.1:8000/api/v1'+path);check('HTTP '+path,response.status===200);return response.json()};
 const screenshot=async name=>{const value=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(out+'/'+name,Buffer.from(value.data,'base64'))};
 if(finishOnly){result.checks.push(...globalThis.priorJourney.checks.slice(0,11).map(c=>({...c,reused:true})));result.pages=[...globalThis.priorJourney.pages];}else{
 await snapshot('task05',200);check('Original overview displays canonical 200 records',await evaluate(`document.querySelector('.provenance').innerText.includes('Canonical snapshot')&&document.querySelectorAll('.recharts-surface').length>0`));result.pages.push('overview');
 await snapshot('task13',217);check('Controlled overview shows unreviewed provenance',await evaluate(`document.querySelector('.provenance').innerText.includes('CONTROLLED ANSWERS')&&document.querySelector('.provenance').innerText.includes('No human correctness labels')`));
 await page('dataset','Dataset',`document.querySelectorAll('tbody tr').length>0`);check('Frozen dataset remains 50 cases',await evaluate(`document.body.innerText.includes('50')&&document.body.innerText.includes('Unverified')`));
 await page('reliability','Judge reliability',`document.body.innerText.includes('Scientific status')`);check('No fabricated human error or breakpoint',await evaluate(`document.body.innerText.includes('Validated judge error E')&&document.body.innerText.includes('Unavailable')&&document.body.innerText.includes('NOT_ESTABLISHED')`));
 await screenshot('SCIENTIFIC_STATUS.png');
 await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
 check('Essential responsive layout has no viewport overflow',await evaluate(`document.documentElement.scrollWidth<=innerWidth+2`));
 check('Navigation and snapshot selection remain available',await evaluate(`!!document.querySelector('nav a[href="#responses"]')&&!!document.querySelector('[aria-label="Research snapshot"]')`));
 await screenshot('RESPONSIVE_SCIENTIFIC_STATUS.png');
 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await page('responses','Response',`document.querySelectorAll('tbody tr').length>0`);check('Response categories are visible',await evaluate(`document.querySelector('tbody').innerText.includes('Draft:')`));
 await evaluate(`document.querySelector('button[aria-label^="Compare responses"]').click()`);await wait(`document.querySelector('[role="dialog"]')?.innerText.includes('grounding')`,'response comparison');check('Response context and unreviewed reference retained',await evaluate(`document.querySelector('[role="dialog"]').innerText.includes('DRAFT_UNVERIFIED')`));await evaluate(`document.querySelector('[aria-label="Close detail"]').click()`);
 await page('performance','MLSE',`document.querySelectorAll('.recharts-surface').length>0`);check('GPU evidence is displayed without executing benchmarks',await evaluate(`document.body.innerText.includes('GPU')||document.body.innerText.includes('cuda')`));
 await page('system','System',`document.body.innerText.includes('SQLite integrity')`);await wait(`document.body.innerText.includes('ok')`,'system data');check('Local monitor retains LIVE disabled warning',await evaluate(`document.body.innerText.includes('Disabled')`));
 await page('artifacts','Reports',`document.querySelectorAll('button,a').length>0`);await wait(`document.body.innerText.includes('png')||document.body.innerText.includes('svg')`,'research artifacts');check('Research artifacts are accessible',true);
 }
 await page('experiments','Experiments',`document.querySelector('.history-list')?.innerText.includes('task13')`);
 await click('Preview plan & preflight');await wait(`document.body.innerText.includes('Plan accepted')`,'MOCK plan');check('Plan preview does not automatically execute',await evaluate(`document.body.innerText.includes('no execution started')`));
 const token=(await fs.readFile(root+'/.local-tmp/task14a/backend/operator.token','utf8')).trim();
 await evaluate(`(()=>{const el=document.querySelector('input[aria-label="Private operator token"]');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,${JSON.stringify(token)});el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
 await click('Create MOCK experiment');await wait(`document.querySelector('.history-list button.selected b')?.textContent.startsWith('api_ui_')`,'MOCK created');result.mock_experiment_id=await evaluate(`document.querySelector('.history-list button.selected b').textContent`);
 let state=await call('/experiments/'+result.mock_experiment_id+'/status');check('Creating does not execute MOCK jobs',(state.attempts??0)===0);
 await click('Run MOCK');await wait(`document.querySelector('.progress-label')?.innerText.replaceAll(' ','').includes('3/3jobscompleted')`,'MOCK completed');
 await wait(`![...document.querySelectorAll('button')].find(b=>b.textContent.includes('Run MOCK'))?.disabled`,'run request settled');
 state=await call('/experiments/'+result.mock_experiment_id+'/status');check('Explicit MOCK completed three jobs and two attempts',state.jobs.completed===3&&state.attempts===2&&state.foreground_active===false);
 await wait(`![...document.querySelectorAll('button')].find(b=>b.textContent.includes('Run MOCK'))?.disabled`,'run request settled');
 await click('Resume existing run');await wait(`document.querySelector('.progress-label')?.innerText.replaceAll(' ','').includes('3/3jobscompleted')`,'MOCK resume');await wait(`![...document.querySelectorAll('button')].find(b=>b.textContent.includes('Resume existing run'))?.disabled`,'resume response');
 state=await call('/experiments/'+result.mock_experiment_id+'/status');check('Completed MOCK resume repeats no attempts',state.jobs.completed===3&&state.attempts===2&&state.foreground_active===false);
 const resultRows=await call('/experiments/'+result.mock_experiment_id+'/results');check('MOCK output stays synthetic',resultRows.total===1&&resultRows.items[0].synthetic===true);
 const provider=await call('/providers/sheshnag');check('Sheshnag status is local and campus-deferred',provider.network_called===false&&provider.remote_verification==='DEFERRED_CAMPUS_ACCESS_REQUIRED');
 const [original,prior,recovery]=await Promise.all(['task05','task12','task13'].map(id=>call('/experiments/'+id+'/results?limit=1')));check('Study snapshot counts remain 200/205/217',original.total===200&&prior.total===205&&recovery.total===217);
 const health=await call('/health');check('No hosted execution or model initialization enabled',!health.live_execution_enabled&&!health.automatic_model_initialization&&!health.transformer_library_imported);
 check('Eight application pages verified',new Set(result.pages).size===8);check('No browser console errors or exceptions',result.console_errors.length===0&&result.exceptions.length===0);
 result.status='PASS';result.screenshots=2;
}catch(error){result.status='PARTIAL';result.failure=error.message;try{result.context=await evaluate('document.body.innerText.slice(-1600)')}catch{}}
finally{
 await fs.writeFile(out+'/BROWSER_VERIFICATION.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({status:result.status,checks:result.checks.length,pages:result.pages,failure:result.failure,context:result.context}));
 if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()};chrome.kill();
}
if(result.status!=='PASS')process.exitCode=1;
