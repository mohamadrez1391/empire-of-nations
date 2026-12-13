/**
 * Inspect the live MapLibre style: which layers exist, what paint they
 * actually got, and what the province source resolved to.
 *
 * Screenshots alone cannot tell whether a layer is missing, mis-painted
 * or simply hidden, so this reads the map's own state.
 *
 * Usage:  node inspect-map-layers.mjs <user> <pass>
 */
import { setTimeout as sleep } from 'node:timers/promises'

const API = 'http://localhost:8000'
const APP = 'http://localhost:5173'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9340
const [, , USER, PASS] = process.argv

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\inspect-prof',
    'about:blank',
], { stdio: 'ignore' })

let id = 0
function rpc(ws, m, p = {}) {
    const i = ++id
    return new Promise((res, rej) => {
        const t = setTimeout(() => rej(new Error('timeout ' + m)), 40000)
        const h = e => {
            const d = JSON.parse(e.data)
            if (d.id === i) {
                clearTimeout(t); ws.removeEventListener('message', h)
                d.error ? rej(new Error(JSON.stringify(d.error))) : res(d.result)
            }
        }
        ws.addEventListener('message', h)
        ws.send(JSON.stringify({ id: i, method: m, params: p }))
    })
}
async function ev(ws, e) {
    const r = await rpc(ws, 'Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || 'eval failed')
    return r.result.value
}

try {
    const login = await fetch(`${API}/api/v1/auth/login/`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: USER, password: PASS }),
    })
    const { access, refresh } = await login.json()

    let t = null
    for (let i = 0; i < 40 && !t; i++) {
        try { t = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json() } catch {}
        if (!t?.length) await sleep(250)
    }
    const ws = new WebSocket((t.find(x => x.type === 'page') || t[0]).webSocketDebuggerUrl)
    await new Promise(r => ws.addEventListener('open', r, { once: true }))
    await rpc(ws, 'Runtime.enable'); await rpc(ws, 'Page.enable')
    await rpc(ws, 'Page.navigate', { url: APP + '/' }); await sleep(3000)
    await ev(ws, `localStorage.setItem('eon-token',${JSON.stringify(access)});
                 localStorage.setItem('eon-refresh',${JSON.stringify(refresh)});1`)
    // The world map page (/map) mounts the same StrategyMap style as the
    // lobby — /dashboard redirects to /hq, which has no map at all.
    await rpc(ws, 'Page.navigate', { url: APP + '/map' })
    await sleep(20000)

    const out = await ev(ws, `(() => {
        const map = window.__nationMap;
        if (!map) return JSON.stringify({ error: 'map handle missing' });
        const style = map.getStyle();
        const layers = style.layers.map(l => ({
            id: l.id, type: l.type, source: l.source,
            filter: l.filter ? JSON.stringify(l.filter).slice(0, 70) : null,
            fillColor: l.paint?.['fill-color'] ? JSON.stringify(l.paint['fill-color']).slice(0, 110) : null,
            textOpacity: l.paint?.['text-opacity'] ? JSON.stringify(l.paint['text-opacity']).slice(0, 130) : null,
        }));
        const provSrc = map.getSource('provinces');
        // maplibre 5.x no longer exposes the raw object on `_data`; prefer
        // querySourceFeatures (works for in-memory GeoJSON) with the
        // serialized source as a fallback.
        let fs = map.querySourceFeatures ? map.querySourceFeatures('provinces') : [];
        if (!fs.length) {
            const d = provSrc?._data || provSrc?.serialize?.()?.data;
            if (d?.features) fs = d.features;
        }
        let sample = null, mineCount = 0, garrisoned = 0;
        for (const f of fs) {
            if (f.properties?._mine === 1) mineCount++;
            if ((f.properties?._garrison || 0) > 0) garrisoned++;
        }
        const m = fs.find(f => f.properties?._mine === 1) || fs[0];
        if (m) {
            sample = { name: m.properties?._name, _mine: m.properties?._mine,
                       _color: m.properties?._color, _terrain: m.properties?._terrain,
                       _garrison: m.properties?._garrison };
        }
        return JSON.stringify({
            zoom: +map.getZoom().toFixed(2),
            layers,
            provinceFeatures: fs.length || null,
            mineCount, garrisoned, sample,
        }, null, 1);
    })()`)

    console.log(out)
} catch (e) {
    console.log('FAILED: ' + e.message)
} finally {
    chrome.kill(); process.exit(0)
}
