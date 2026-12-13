/**
 * Authenticated headless render check for the game map.
 *
 * Logs in through the API, injects the JWT into localStorage, opens the
 * dashboard, and reports whether the MapLibre canvas actually painted
 * land — plus a screenshot so the result can be eyeballed.
 *
 * Usage:  node check-map.mjs
 */
import { writeFileSync } from 'node:fs'
import { setTimeout as sleep } from 'node:timers/promises'

const API = 'http://localhost:8000'
const APP = 'http://localhost:5173'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9333
const USER = process.argv[2] || 'aaa'
const PASS = process.argv[3] || 'aaa'

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\mapcheck-prof',
    'about:blank',
], { stdio: 'ignore' })

let msgId = 0
function rpc(ws, method, params = {}) {
    const id = ++msgId
    return new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('timeout ' + method)), 40000)
        const onMsg = (ev) => {
            const d = JSON.parse(ev.data)
            if (d.id === id) {
                clearTimeout(timer)
                ws.removeEventListener('message', onMsg)
                d.error ? reject(new Error(JSON.stringify(d.error))) : resolve(d.result)
            }
        }
        ws.addEventListener('message', onMsg)
        ws.send(JSON.stringify({ id, method, params }))
    })
}

async function evalJs(ws, expression) {
    const r = await rpc(ws, 'Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || 'eval failed')
    return r.result.value
}

try {
    const login = await fetch(`${API}/api/v1/auth/login/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: USER, password: PASS }),
    })
    if (!login.ok) throw new Error(`login failed: ${login.status} ${await login.text()}`)
    const { access, refresh } = await login.json()
    console.log(`logged in as ${USER}`)

    let targets = null
    for (let i = 0; i < 40 && !targets; i++) {
        try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json() } catch {}
        if (!targets?.length) await sleep(250)
    }
    const page = targets.find(t => t.type === 'page') || targets[0]
    const ws = new WebSocket(page.webSocketDebuggerUrl)
    await new Promise(r => ws.addEventListener('open', r, { once: true }))

    const logs = []
    ws.addEventListener('message', (ev) => {
        const d = JSON.parse(ev.data)
        if (d.method === 'Runtime.consoleAPICalled') {
            logs.push(`[${d.params.type}] ` + d.params.args.map(a => a.value ?? a.description ?? '').join(' '))
        }
        if (d.method === 'Runtime.exceptionThrown') {
            const e = d.params.exceptionDetails
            logs.push('[EXCEPTION] ' + String(e.exception?.description || e.text).split('\n').slice(0, 4).join(' | '))
        }
    })

    await rpc(ws, 'Runtime.enable')
    await rpc(ws, 'Page.enable')

    // Seed auth, then land on the real game screen — the country lobby
    // (/dashboard redirects to /hq, which has no map).
    await rpc(ws, 'Page.navigate', { url: APP + '/' })
    await sleep(3000)
    await evalJs(ws, `localStorage.setItem('eon-token', ${JSON.stringify(access)});
                     localStorage.setItem('eon-refresh', ${JSON.stringify(refresh)}); 'ok'`)

    const auth = { Authorization: 'Bearer ' + access }
    const me = await (await fetch(API + '/api/v1/auth/me/', { headers: auth })).json()
    const res = await (await fetch(API + '/api/v1/countries/', { headers: auth })).json()
    const list = Array.isArray(res) ? res : (res.items || [])
    const mine = list.find(c => c.owner_id === me.id) || list[0]
    console.log('lobby country: ' + mine.name)

    await rpc(ws, 'Page.navigate', { url: APP + '/country/' + mine.id })
    await sleep(18000)

    const probe = await evalJs(ws, `(() => {
        const c = document.querySelector('.maplibregl-canvas');
        const out = { canvas: !!c, mapContainers: document.querySelectorAll('.maplibregl-map').length };
        if (c) {
            const r = c.getBoundingClientRect();
            out.canvasSize = { w: Math.round(r.width), h: Math.round(r.height) };
            const gl = c.getContext('webgl2') || c.getContext('webgl');
            if (gl) {
                const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
                const px = new Uint8Array(w * h * 4);
                gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
                const counts = new Map();
                for (let i = 0; i < px.length; i += 4 * 331) {
                    const k = px[i] + ',' + px[i+1] + ',' + px[i+2];
                    counts.set(k, (counts.get(k) || 0) + 1);
                }
                const total = [...counts.values()].reduce((a, b) => a + b, 0);
                out.distinctColors = counts.size;
                out.topColors = [...counts.entries()].sort((a,b)=>b[1]-a[1]).slice(0,6)
                    .map(([k,v]) => ({ rgb: k, pct: +(100*v/total).toFixed(1) }));
            }
        }
        out.text = document.body.innerText.replace(/\\s+/g,' ').slice(0, 160);
        return out;
    })()`)

    console.log('\n=== RENDER PROBE ===')
    console.log(JSON.stringify(probe, null, 2))

    console.log('\n=== CONSOLE (errors/warnings) ===')
    const interesting = logs.filter(l => /error|EXCEPTION|warn|fail|glyph|style/i.test(l))
    console.log(interesting.length ? interesting.slice(0, 15).join('\n') : '(no errors)')

    const shot = await rpc(ws, 'Page.captureScreenshot', { format: 'png' })
    writeFileSync('map-check.png', Buffer.from(shot.data, 'base64'))
    console.log('\nscreenshot -> map-check.png')

    // Second surface: the world map page at /map (FullMap).
    await rpc(ws, 'Page.navigate', { url: APP + '/map' })
    await sleep(15000)
    const probeMap = await evalJs(ws, `(() => {
        const c = document.querySelector('.maplibregl-canvas');
        const out = { canvas: !!c, mapContainers: document.querySelectorAll('.maplibregl-map').length };
        out.stateReady = !!(window.__strategyMapState && window.__strategyMapState.mapData);
        out.provinces = window.__strategyMapState?.mapData?.provinces?.length ?? 0;
        out.text = document.body.innerText.replace(/\\s+/g,' ').slice(0, 120);
        return out;
    })()`)
    console.log('\n=== /map PROBE ===')
    console.log(JSON.stringify(probeMap, null, 2))
    const shot2 = await rpc(ws, 'Page.captureScreenshot', { format: 'png' })
    writeFileSync('map-check-fullmap.png', Buffer.from(shot2.data, 'base64'))
    console.log('screenshot -> map-check-fullmap.png')
} catch (e) {
    console.log('FAILED: ' + e.message)
} finally {
    chrome.kill()
    process.exit(0)
}
