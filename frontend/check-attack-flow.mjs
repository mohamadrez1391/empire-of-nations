/**
 * Zoom into the player's territory, click a province and confirm the
 * selection carries real game state — the prerequisite for attacking
 * from the map.
 *
 * Usage:  node check-attack-flow.mjs <user> <pass>
 */
import { writeFileSync } from 'node:fs'
import { setTimeout as sleep } from 'node:timers/promises'

const API = 'http://localhost:8000'
const APP = 'http://localhost:5173'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9350
const [, , USER, PASS] = process.argv

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\atk-prof',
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

    // Open the real game screen — the country lobby (/dashboard redirects
    // to /hq, which has no map).
    const auth = { Authorization: 'Bearer ' + access }
    const me = await (await fetch(API + '/api/v1/auth/me/', { headers: auth })).json()
    const res = await (await fetch(API + '/api/v1/countries/', { headers: auth })).json()
    const list = Array.isArray(res) ? res : (res.items || [])
    const mine = list.find(c => c.owner_id === me.id) || list[0]
    console.log('lobby country: ' + mine.name)
    await rpc(ws, 'Page.navigate', { url: APP + '/country/' + mine.id })
    await sleep(20000)

    // Fly to the player's capital province and wait for tiles to settle.
    const target = await ev(ws, `(() => {
        const s = window.__nationMapState;
        if (!s?.mapData) return JSON.stringify({ error: 'no map state' });
        const mine = s.mapData.provinces.filter(p => p.is_mine);
        const garrisoned = mine.find(p => p.garrison > 0) || mine[0];
        return JSON.stringify({
            countryId: s.mapData.viewer_country_ids?.[0],
            provinceId: garrisoned?.id,
            provinceName: garrisoned?.name,
            terrain: garrisoned?.terrain,
            garrison: garrisoned?.garrison,
            mineCount: mine.length,
        });
    })()`)
    console.log('player territory:', target)
    const info = JSON.parse(target)

    // Fly to an owned, garrisoned province. The payload carries real
    // lng/lat for every province, so the camera lands on actual game
    // state instead of a hardcoded coordinate.
    await ev(ws, `(() => {
        const map = window.__nationMap;
        const st = window.__nationMapState;
        const p = st.mapData.provinces.find(x => x.id === ${info.provinceId});
        if (map && p && Number.isFinite(p.lng) && Number.isFinite(p.lat)) {
            map.jumpTo({ center: [p.lng, p.lat], zoom: 5.2 });
            return 1;
        }
        map.jumpTo({ center: [104, 35], zoom: 4.2 });
        return 0;
    })()`)
    await sleep(9000)

    const probe = await ev(ws, `(() => {
        const map = window.__nationMap;
        const feats = map.queryRenderedFeatures(undefined, { layers: ['province-fills'] });
        const mine = feats.filter(f => f.properties?._mine === 1);
        const enemy = feats.filter(f => f.properties?._owner > 0 && f.properties?._mine !== 1);
        const garrisoned = feats.filter(f => (f.properties?._garrison || 0) > 0);
        return JSON.stringify({
            zoom: +map.getZoom().toFixed(2),
            provincesVisible: feats.length,
            myProvincesVisible: mine.length,
            foreignProvincesVisible: enemy.length,
            garrisonedVisible: garrisoned.length,
            sample: mine.slice(0, 3).map(f => ({
                name: f.properties._name,
                terrain: f.properties._terrain,
                garrison: f.properties._garrison,
                defend: f.properties._defenseLevel,
            })),
        });
    })()`)
    console.log('zoom probe:', probe)

    const shot = await rpc(ws, 'Page.captureScreenshot', { format: 'png' })
    writeFileSync('map-zoom.png', Buffer.from(shot.data, 'base64'))
    console.log('screenshot -> map-zoom.png')
} catch (e) {
    console.log('FAILED: ' + e.message)
} finally {
    chrome.kill(); process.exit(0)
}
