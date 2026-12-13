import { setTimeout as sleep } from 'node:timers/promises'
const APP='http://localhost:5173', CHROME='C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', PORT=9373
const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME,['--headless=new','--disable-gpu','--no-first-run','--remote-debugging-port='+PORT,'--window-size=1600,1000','--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\dbg-prof','about:blank'],{stdio:'ignore'})
let id=0
function rpc(ws,m,p={}){const i=++id;return new Promise((res,rej)=>{const t=setTimeout(()=>rej(new Error('to '+m)),40000);const h=e=>{const d=JSON.parse(e.data);if(d.id===i){clearTimeout(t);ws.removeEventListener('message',h);res(d.result)}};ws.addEventListener('message',h);ws.send(JSON.stringify({id:i,method:m,params:p}))})}
async function ev(ws,e){const r=await rpc(ws,'Runtime.evaluate',{expression:e,returnByValue:true,awaitPromise:true});if(r?.exceptionDetails)return 'EXC: '+r.exceptionDetails.text;return r?.result?.value}
let t=null
for(let i=0;i<40&&!t;i++){try{t=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()}catch{};if(!t?.length)await sleep(250)}
const ws=new WebSocket((t.find(x=>x.type==='page')||t[0]).webSocketDebuggerUrl)
await new Promise(r=>ws.addEventListener('open',r,{once:true}))
await rpc(ws,'Runtime.enable'); await rpc(ws,'Page.enable')
const goto=async(u,w=9000)=>{await rpc(ws,'Page.navigate',{url:u});await sleep(w)}
await goto(APP+'/',3000); await ev(ws,'localStorage.clear();1'); await goto(APP+'/',7000)
await ev(ws,`(async()=>{const r=await fetch('/api/v1/auth/login/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:'aaa',password:'aaa'})});const d=await r.json();localStorage.setItem('eon-token',d.access);localStorage.setItem('eon-refresh',d.refresh);return 1})()`)
await goto(APP+'/hq',10000)
console.log('me:', await ev(ws,`(async()=>{const h={Authorization:'Bearer '+localStorage.getItem('eon-token')};return JSON.stringify(await (await fetch('/api/v1/me/',{headers:h})).json()).slice(0,200)})()`))
console.log('owned:', await ev(ws,`(async()=>{const h={Authorization:'Bearer '+localStorage.getItem('eon-token')};const me=await (await fetch('/api/v1/me/',{headers:h})).json();const l=await (await fetch('/api/v1/countries/?owner_id='+me.id,{headers:h})).json();return JSON.stringify(l).slice(0,600)})()`))
await goto(APP+'/country/149',12000)
console.log('path:', await ev(ws,'location.pathname'))
console.log('body:', await ev(ws,'document.body.innerText.slice(0,500).replace(/\\s+/g," ")'))
console.log('cl-deck:', await ev(ws,'document.querySelectorAll(".cl-deck__btn").length'))
chrome.kill()
