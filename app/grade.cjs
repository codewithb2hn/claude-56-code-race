const {chromium}=require("playwright"),fs=require('fs');
(async()=>{
const b=await chromium.launch({headless:true}),p=await b.newPage({viewport:{width:390,height:780},serviceWorkers:'block'});p.setDefaultTimeout(900);p.on('dialog',d=>d.dismiss());
const doc=fs.readFileSync(process.argv[2],'utf8');
await p.route('**/*',r=>r.request().url()==='https://stage.test/'?r.fulfill({contentType:'text/html',body:doc}):r.abort());
await p.goto('https://stage.test/');const v=s=>p.locator(s),C=s=>v(s).click(),S=k=>'[data-seat="'+k+'"]',seat=k=>C(S(k)),sold=k=>v(S(k)).isDisabled(),tot=async n=>(await v('#total').innerText()).trim()==='£'+n,sel=async s=>(await p.locator('[data-seat][aria-pressed="true"]').evaluateAll(es=>es.map(e=>e.dataset.seat).sort().join(' ')))===s;
let tests={};const T=async (name,f)=>{try{tests[name]=!!await f()}catch{tests[name]=false}},reset=async()=>{await p.evaluate(()=>localStorage.clear());await p.reload()},best=async n=>{await v('#size').selectOption(String(n));await C('#best')};
await T('layout',async()=>await v('button[data-seat]').count()===24&&await p.evaluate(()=>document.documentElement.scrollWidth<=390));
await T('sold',async()=>await sold('A3')&&await sold('B2')&&await sold('B5')&&await sold('D6')&&await v('button[data-seat][disabled]').count()===4);
await T('initial',async()=>await tot(0)&&await v('#confirm').isDisabled()&&await v('#size').inputValue()==='2'&&await v('[data-seat][aria-pressed="false"]').count()===24);
await T('add',async()=>{await seat('A1');return await sel('A1')&&await tot(15)});
await T('toggle',async()=>{await seat('A1');return await sel('')&&await tot(0)});
await T('cap',async()=>{for(const k of ['A1','B1','D1'])await seat(k);if(!await sold('C1'))await seat('C1');return await sel('A1 B1 D1')&&await tot(35)});
await T('clear',async()=>{await C('#clear');return await sel('')&&await tot(0)});
await T('best2',async()=>{await best(2);return await sel('B3 B4')&&await tot(24)});
if(process.argv[3])await p.screenshot({path:process.argv[3]});
await T('best1',async()=>{await best(1);return await sel('A4')&&await tot(15)});
await T('best3',async()=>{await best(3);return await sel('C2 C3 C4')&&await tot(30)});
await T('keyboard',async()=>{await reset();await v(S('C3')).press('Space');return await sel('C3')});
await T('reload',async()=>{await p.reload();return await sel('')&&await tot(0)&&!await sold('C3')});
await T('book',async()=>{await reset();await seat('B3');await C('#confirm');return await sold('B3')&&await sel('')&&await tot(0)});
await T('persistent',async()=>{await p.reload();return await sold('B3')&&await sold('A3')});
await T('fallback',async()=>{await best(2);return await sel('C3 C4')});
await T('two sales',async()=>{await C('#confirm');await p.reload();return await sold('C3')&&await sold('C4')&&await sold('B3')});
await T('undo one',async()=>{await C('#undo');return !await sold('C3')&&!await sold('C4')&&await sold('B3')});
await T('undo two',async()=>{await p.reload();await C('#undo');return !await sold('B3')&&await sold('B2')});
await T('no adjacent pair',async()=>{await reset();for(let i=0;i<12;i++){await best(2);if(await sel(''))break;await C('#confirm')}await seat('B1');await best(2);return await sel('B1')});
await T('small screen',async()=>{await p.setViewportSize({width:320,height:660});return await p.evaluate(()=>document.documentElement.scrollWidth<=320)});
console.log(JSON.stringify({total:Object.keys(tests).length,passed:Object.values(tests).filter(Boolean).length,failed:Object.keys(tests).filter(k=>!tests[k])}));await b.close()
})().catch(e=>{console.error(e.message);process.exit(1)})
