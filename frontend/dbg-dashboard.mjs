/** Quick probe: what is on /dashboard, is StrategyMap mounting? */
import { setTimeout as sleep } from 'node:timers/promises'
const APP = 'http://localhost:5173'
const API = 'http://localhost:8000'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9371

const r = await (await fetch(API + '/api/v1/auth/login/', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ username: 'aaa', password: 'aaa' }),
})).json()

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\dbg-prof', 'about:blank'],
    { stdio: 'ignore' })

let id = 0
function rpc(ws, m, p = {}) {
    const i = ++id
    return new Promise((res, rej) => {
        const t = setTimeout(() => rej(new Error('timeout ' + m)), 30000)
        const h = e => {
            const d = JSON.parse(e.data)
            if (d.id === i) { clearTimeout(t); ws.removeEventListener('message', h); d.error ? rej(new Error(JSON.stringify(d.error))) : res(d.result) }
        }
        ws.addEventListener('message', h)
        ws.send(JSON.stringify({ id: i, method: m, params: p }))
    })
}
const evalJs = async (ws, expr) => {
    const r = await rpc(ws, 'Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text)
    return r.result.value
}

try {
    let targets = null
    for (let i = 0; i < 40 && !targets; i++) {
        try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json() } catch {}
        if (!targets?.length) await sleep(250)
    }
    const page = targets.find(t => t.type === 'page') || targets[0]
    const ws = new WebSocket(page.webSocketDebuggerUrl)
    await new Promise(r => ws.addEventListener('open', r, { once: true }))

    const logs = []
    const failed = []
    ws.addEventListener('message', (ev) => {
        const d = JSON.parse(ev.data)
        if (d.method === 'Runtime.consoleAPICalled')
            logs.push(`[${d.params.type}] ` + d.params.args.map(a => a.value ?? a.description ?? '').join(' '))
        if (d.method === 'Runtime.exceptionThrown') {
            const e = d.params.exceptionDetails
            logs.push('[EXCEPTION] ' + String(e.exception?.description || e.text).split('\n').slice(0, 6).join(' | '))
        }
        if (d.method === 'Network.responseReceived' && d.params.response.status >= 400)
            failed.push(d.params.response.status + ' ' + d.params.response.url)
        if (d.method === 'Network.loadingFailed')
            failed.push('LOADFAIL ' + (d.params.errorText || '') + ' ' + (d.params.type || ''))
    })
    await rpc(ws, 'Runtime.enable')
    await rpc(ws, 'Page.enable')
    await rpc(ws, 'Network.enable')

    await rpc(ws, 'Page.navigate', { url: APP + '/' })
    await sleep(2500)
    await evalJs(ws, `localStorage.setItem('eon-token', ${JSON.stringify(r.access)});
                     localStorage.setItem('eon-refresh', ${JSON.stringify(r.refresh)}); 'ok'`)
    await rpc(ws, 'Page.navigate', { url: APP + '/dashboard' })
    await sleep(9000)

    const probe = await evalJs(ws, `(() => ({
        url: location.href,
        hasMapBg: !!document.querySelector('.cc-map-bg'),
        empty: document.querySelector('.cc-map-empty')?.innerText || null,
        mapContainers: document.querySelectorAll('.maplibregl-map').length,
        canvases: document.querySelectorAll('canvas').length,
        stateKeys: window.__strategyMapState ? Object.keys(window.__strategyMapState) : null,
        stateNull: window.__strategyMapState ? JSON.stringify({
            hasMapData: !!window.__strategyMapState.mapData,
            provinces: window.__strategyMapState.mapData?.provinces?.length ?? null,
            tier: window.__strategyMapState.tier, proj: window.__strategyMapState.projection,
            provGeo: window.__strategyMapState.provinceGeo?.features?.length ?? null,
        }) : 'NO STATE',
    }))()`)

    console.log('=== PROBE ===')
    console.log(JSON.stringify(probe, null, 2))
    console.log('=== FAILED NET ===')
    console.log(failed.length ? [...new Set(failed)].slice(0, 15).join('\n') : '(none)')
    console.log('=== CONSOLE ===')
    console.log(logs.length ? logs.slice(0, 30).join('\n') : '(empty)')
} catch (e) {
    console.log('FAILED: ' + e.message)
} finally {
    chrome.kill()
    process.exit(0)
}
