import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const root=process.cwd().replaceAll('\\','/'),out=root+'/docs/task09',base='http://localhost:5173',statesOnly=process.argv.includes('--states-only');
const report={method:'Installed Chrome headless, isolated private profile, native CDP; no desktop keyboard',status:'RUNNING',checks:[],screenshots:[],console_errors:[],console_warnings:[],page_exceptions:[],LLM_calls:0};
let previous={};try{previous=JSON.parse(await fs.readFile(out+'/BROWSER_FINAL_VERIFICATION.json','utf8'))}catch{}
let ws,serial=0;const pending=new Map(),urls=[],pausedRequests=[];
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function check(name,condition){report.checks.push({name,passed:!!condition});assert.ok(condition,name)}
async function send(method,params={}){const id=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP timeout: '+method))},15000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}))})}
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw new Error('Browser evaluation failed');return r.result.value}
async function wait(expression,name){for(let i=0;i<100;i++){if(await evaluate(expression))return;await pause(100)}throw new Error('Timed out: '+name)}
const selector=s=>JSON.stringify(s);
async function click(text){await evaluate(`(()=>{const el=[...document.querySelectorAll('button')].find(e=>e.textContent.trim().startsWith(${selector(text)}));if(!el||el.disabled)throw Error('Missing control');el.focus();el.click()})()`)}
async function fill(css,value){await evaluate(`(()=>{const el=document.querySelector(${selector(css)});Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,${JSON.stringify(value)});el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}))})()`)}
async function screenshot(name){const r=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false,fromSurface:true});await fs.writeFile(out+'/screenshots/'+name,Buffer.from(r.data,'base64'));report.screenshots.push(name)}
async function navigate(hash){await send('Page.navigate',{url:base+'/#'+hash});await wait(`document.querySelector('h1')?.textContent===${JSON.stringify({experiments:'Experiments',responses:'Response explorer'}[hash])} && document.querySelector('.history-list,.table-wrap')!==null`,'page '+hash)}
try{
 let targets;for(let i=0;i<20;i++){try{targets=await(await fetch('http://127.0.0.1:9229/json/list')).json();break}catch{await pause(250)}}
 const target=targets?.find(t=>t.type==='page');assert.ok(target,'isolated Chrome page available');
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.addEventListener('open',r,{once:true});ws.addEventListener('error',j,{once:true})});
 ws.addEventListener('message',event=>{const m=JSON.parse(String(event.data));if(m.id){const item=pending.get(m.id);if(item){clearTimeout(item.timer);pending.delete(m.id);m.error?item.reject(new Error(m.error.message)):item.resolve(m.result)}}
  if(m.method==='Runtime.exceptionThrown')report.page_exceptions.push(m.params.exceptionDetails.text);
  if(m.method==='Runtime.consoleAPICalled'&&['error','warning'].includes(m.params.type)){const texts=m.params.args.map(a=>a.value??a.description??'').join(' ').slice(0,400);report[m.params.type==='error'?'console_errors':'console_warnings'].push(texts)}
  if(m.method==='Network.requestWillBeSent'&&m.params.request.url.startsWith(base+'/api/'))urls.push(new URL(m.params.request.url).pathname+new URL(m.params.request.url).search);
  if(m.method==='Fetch.requestPaused')pausedRequests.push(m.params.requestId);
 });
 await send('Runtime.enable');await send('Page.enable');await send('Network.enable');
 await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 if(statesOnly){
 await send('Fetch.enable',{patterns:[{urlPattern:base+'/api/*',requestStage:'Request'}]});
 await send('Page.navigate',{url:base+'/#experiments'});
 await wait(`document.querySelector('[role="status"]')?.innerText.includes('Loading research data')`,'loading state');
 await check('Actual loading state shown while API is pending',true);
 for(let i=0;i<30&&pausedRequests.length<6;i++)await pause(100);
 report.expected_network_failures=pausedRequests.length;
 for(const requestId of pausedRequests)await send('Fetch.failRequest',{requestId,errorReason:'ConnectionRefused'});
 await wait(`document.querySelector('[role="alert"]')?.innerText.includes('Unable to load this view')`,'backend unavailable state');
 await check('Backend-unavailable state is visible and recoverable',true);
 await screenshot('12_backend_unavailable.png');
 await send('Fetch.disable');await evaluate(`document.querySelector('button[aria-label="Refresh workspace"]').click()`);
 await wait(`document.querySelector('.history-list')?.innerText.includes('task05')`,'recovery');
 await check('Refresh recovers after API connectivity returns',true);
 }else{
 await navigate('experiments');await wait(`document.querySelector('.history-list')?.textContent.includes('task05')`,'history loaded');
 await check('LIVE is disabled in real backend',(await(await fetch(base+'/api/v1/health')).json()).live_execution_enabled===false);
 if(!previous.mock_experiment_id){
 await click('task04b');await wait(`document.querySelector('.experiment-grid>.panel:nth-child(2) h2')?.textContent==='task04b'&&document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('PARTIAL')`,'historical details');
 await check('Historical partial snapshot remains read-only',await evaluate(`document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('PARTIAL')&&!document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('Run MOCK')`));
 await click('Preview plan & preflight');await wait(`document.body.innerText.includes('Plan accepted')`,'plan');
 await check('Plan preview does not auto-execute',await evaluate(`document.body.innerText.includes('no execution started')`));
 await click('Create MOCK experiment');await wait(`document.querySelector('[role="alert"]')?.textContent.includes('authentication')`,'unauthorized result');
 await check('Unauthenticated creation is rejected',true);
 const token=(await fs.readFile(root+'/.local-tmp/backend/operator.token','utf8')).trim();
 await fill('input[aria-label="Private operator token"]',token);await click('Create MOCK experiment');
 await wait(`document.querySelector('.history-list button.selected b')?.textContent.startsWith('api_ui_')`,'created mock');
 report.mock_experiment_id=await evaluate(`document.querySelector('.history-list button.selected b').textContent`);
 await click('Run MOCK');
 }else{
 report.mock_experiment_id=previous.mock_experiment_id;
 report.checks.push(...previous.checks.filter(c=>c.passed&&c.name!=='LIVE is disabled in real backend').map(c=>({...c,reused:true})));
 await click(previous.mock_experiment_id);
 const token=(await fs.readFile(root+'/.local-tmp/backend/operator.token','utf8')).trim();await fill('input[aria-label="Private operator token"]',token);
 }
 const id=report.mock_experiment_id;
 await wait(`document.querySelector('.progress-label')?.innerText.split(' ').join('').includes('3/3jobscompleted')&&document.querySelector('.experiment-grid>.panel:nth-child(2)').innerText.includes('COMPLETED')`,'mock completed');
 let status=await(await fetch(base+'/api/v1/experiments/'+id+'/status')).json();
 await check('MOCK completed with three jobs and two attempts',status.lifecycle==='COMPLETED'&&status.attempts===2&&status.jobs.completed===3);
 await click('Resume existing run');await wait(`!document.body.innerText.includes('Processing resume')`,'resume');status=await(await fetch(base+'/api/v1/experiments/'+id+'/status')).json();
 await check('Completed resume preserves successful attempts',status.attempts===2&&status.jobs.completed===3);
 await click('Clear token');await check('Runtime token cleared from input',await evaluate(`document.querySelector('input[aria-label="Private operator token"]').value===''`));
 await check('Token absent from browser persistent storage',await evaluate(`localStorage.length===0&&sessionStorage.length===0`));
 await wait(`document.querySelector('.log-list')?.innerText.includes('EXECUTION_FINISHED')`,'sanitized logs');
 await check('Sanitized job logs visible',true);
 await evaluate('window.scrollTo(0,0)');await screenshot('02_experiments.png');
 report.mock_final_status=status;
 report.responsive=[];
 for(const width of [390,768,1440]){await send('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile:false});await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');const size=await evaluate('({viewport:innerWidth,document:document.documentElement.scrollWidth})');await check(`Experiment layout has no page overflow at ${width}px`,size.document<=size.viewport+1);report.responsive.push(size);if(width===390)await screenshot('11_responsive_experiments.png')}
 await navigate('responses');await wait(`document.querySelector('button[aria-label^="Compare responses"]')!==null`,'response records');
 await evaluate(`(()=>{const b=document.querySelector('button[aria-label^="Compare responses"]');b.focus();b.click()})()`);await wait(`document.querySelector('[role="dialog"]')!==null`,'modal open');
 await check('Modal receives focus and locks background scroll',await evaluate(`document.activeElement===document.querySelector('[role="dialog"]')&&document.body.style.overflow==='hidden'`));
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
 await check('Tab enters modal close control',await evaluate(`document.activeElement?.getAttribute('aria-label')==='Close detail'`));
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,modifiers:8});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,modifiers:8});
 await check('Shift-Tab wraps to focusable disclosure',await evaluate(`document.querySelector('[role="dialog"]').contains(document.activeElement)&&document.activeElement.tagName==='SUMMARY'`));
 await check('Long modal scrolls independently',await evaluate(`(()=>{const b=document.querySelector('.modal-backdrop');b.scrollTop=250;return b.scrollTop>0})()`));
 await evaluate(`document.querySelector('button[aria-label="Close detail"]').click()`);
 await check('Closing modal restores trigger focus',await evaluate(`document.activeElement?.getAttribute('aria-label')?.startsWith('Compare responses')&&document.body.style.overflow!=='hidden'`));
 await click('Inspect high gaps');await wait(`document.querySelector('.pagination')?.textContent.includes('89')`,'strict filter');
 const strictURL=urls.filter(u=>u.includes('/results?')).at(-1);await check('Strict shortcut uses next representable inclusive bound',Number(new URL(strictURL,base).searchParams.get('disagreement_min'))>.2);
 }
 await check('No uncaught browser exceptions',report.page_exceptions.length===0);await check('No browser console errors',report.console_errors.length===0);
 report.status='PASS';
}catch(error){report.status='PARTIAL';report.failure=error.message;try{report.failure_context=await evaluate('document.body?.innerText.slice(0,1800)');await screenshot('headless_diagnostic.png')}catch{}console.error('Headless check stopped: '+error.message)}
finally{await fs.writeFile(out+(statesOnly?'/BROWSER_STATE_VERIFICATION.json':'/BROWSER_FINAL_VERIFICATION.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,checks:report.checks.length,passed:report.checks.filter(c=>c.passed).length,screenshots:report.screenshots,failure:report.failure}));if(ws?.readyState===1){try{await send('Browser.close')}catch{}ws.close()}}
if(report.status!=='PASS')process.exitCode=1;
