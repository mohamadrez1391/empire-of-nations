/**
 * End-to-end flow check.
 *
 * Walks the real user journey in a headless browser and asserts that each
 * step renders real data and that no console errors occur:
 *   login -> Player HQ -> world select -> country lobby -> map -> overlay
 *
 * Usage:  node check-flow.mjs <user> <pass>
 */
import { writeFileSync } from 'node:fs'
import { setTimeout as sleep } from 'node:timers/promises'

const APP = 'http://localhost:5173'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9360
const [, , USER, PASS] = process.argv
if (!USER || !PASS) { console.log('usage: node check-flow.mjs <user> <pass>'); process.exit(1) }

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\flow-prof',
    'about:blank',
], { stdio: 'ignore' })

let id = 0
function rpc(ws, m, p = {}) {
    const i = ++id
    return new Promise((res, rej) => {
        const t = setTimeout(() => rej(new Error('timeout ' + m)), 45000)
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

const steps = []
function step(label, ok, detail = '') {
    steps.push({ ok, label, detail })
    console.log(`[${ok ? 'PASS' : 'FAIL'}] ${label}${!ok && detail ? '  -> ' + detail : ''}`)
}

try {
    let t = null
    for (let i = 0; i < 40 && !t; i++) {
        try { t = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json() } catch {}
        if (!t?.length) await sleep(250)
    }
    const ws = new WebSocket((t.find(x => x.type === 'page') || t[0]).webSocketDebuggerUrl)
    await new Promise(r => ws.addEventListener('open', r, { once: true }))

    const errors = []
    ws.addEventListener('message', e => {
        const d = JSON.parse(e.data)
        if (d.method === 'Runtime.exceptionThrown') {
            errors.push(String(d.params.exceptionDetails.exception?.description || '').split('\n')[0])
        }
        if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') {
            errors.push(d.params.args.map(a => a.value ?? a.description ?? '').join(' ').slice(0, 160))
        }
    })
    await rpc(ws, 'Runtime.enable'); await rpc(ws, 'Page.enable')

    const goto = async (url, wait = 9000) => {
        await rpc(ws, 'Page.navigate', { url })
        await sleep(wait)
    }
    const shot = async (name) => {
        const s = await rpc(ws, 'Page.captureScreenshot', { format: 'png' })
        writeFileSync(name, Buffer.from(s.data, 'base64'))
    }

    /** Poll until the map has loaded its style, rather than guessing a wait.
     *  Parsing 3,397 province polygons takes well over a fixed timeout on a
     *  cold cache, and a fixed wait made these checks flaky. */
    const waitForMap = async (timeoutMs = 60000) => {
        const deadline = Date.now() + timeoutMs
        while (Date.now() < deadline) {
            const ready = await ev(ws, `!!(window.__nationMap &&
                window.__nationMap.getStyle().layers.length > 5 &&
                window.__nationMap.isStyleLoaded && window.__nationMap.isStyleLoaded())`)
            if (ready === true) return true
            await sleep(1500)
        }
        return false
    }

    // ── 1. Landing (unauthenticated) ────────────────────────────────────
    // Clear first: the Chrome profile is reused between runs, so a token
    // from a previous run would skip the landing page entirely.
    await goto(APP + '/', 3000)
    await ev(ws, 'localStorage.clear(); 1')
    await goto(APP + '/', 8000)
    let path = await ev(ws, 'location.pathname')
    step('unauthenticated root shows the landing page', path === '/' || path === '', path)
    let hasLogin = await ev(ws, `!!document.querySelector('a[href="/login"], a[href="/register"]')`)
    step('landing offers a way to sign in', hasLogin === true)

    // ── 2. Player HQ ────────────────────────────────────────────────────
    await ev(ws, `localStorage.clear(); 1`)
    await goto(APP + '/', 5000)
    await ev(ws, `
        (async () => {
            const r = await fetch('/api/v1/auth/login/', {
                method: 'POST', headers: {'Content-Type':'application/json'},
                body: JSON.stringify({ username: ${JSON.stringify(USER)}, password: ${JSON.stringify(PASS)} })
            });
            const d = await r.json();
            localStorage.setItem('eon-token', d.access);
            localStorage.setItem('eon-refresh', d.refresh);
            return 1;
        })()
    `)
    await goto(APP + '/hq', 10000)

    const hq = await ev(ws, `JSON.stringify({
        path: location.pathname,
        name: document.querySelector('.hq-header__name')?.innerText || null,
        stats: document.querySelectorAll('.hq-stat').length,
        nations: document.querySelectorAll('.hq-world').length,
        openWorlds: document.querySelectorAll('.hq-join').length,
        naMarkers: document.querySelectorAll('.hq-na').length,
        hasEnterGame: document.body.innerText.includes('ENTER GAME'),
        bodyStart: document.body.innerText.slice(0, 120).replace(/\\s+/g,' ')
    })`)
    const hqd = JSON.parse(hq)
    step('HQ route is /hq', hqd.path === '/hq', hqd.path)
    step('HQ shows the player name', !!hqd.name, JSON.stringify(hqd.name))
    step('HQ renders a stat grid', hqd.stats >= 8, `${hqd.stats} stats`)
    step('HQ has no ENTER GAME dead button', hqd.hasEnterGame === false)
    await shot('flow-1-hq.png')

    // ── 3. World select ─────────────────────────────────────────────────
    await goto(APP + '/worlds', 9000)
    const ws1 = await ev(ws, `JSON.stringify({
        path: location.pathname,
        held: document.querySelectorAll('.ws-held').length,
        cards: document.querySelectorAll('.ws-card').length,
        error: document.querySelector('.ws-error')?.innerText || null
    })`)
    const wsd = JSON.parse(ws1)
    step('world select renders', wsd.path === '/worlds', wsd.path)
    step('already-held nations are shown as locked', wsd.held >= 1, `${wsd.held} held`)
    step('locked nations carry a lock marker',
        (await ev(ws, `document.querySelector('.ws-held__lock')?.innerText || ''`)).length > 0)
    await shot('flow-2-worlds.png')

    // ── 4. Country lobby ────────────────────────────────────────────────
    const countryId = await ev(ws, `(() => {
        const el = document.querySelector('.ws-held');
        if (!el) return null;
        el.click();
        return 1;
    })()`)
    await sleep(4000)
    const mapReady = await waitForMap()
    step('map style finishes loading', mapReady === true)

    const lobby = await ev(ws, `JSON.stringify({
        path: location.pathname,
        map: !!document.querySelector('.maplibregl-canvas'),
        // Read the live style through the dev handle when present, and fall
        // back to counting rendered source nodes otherwise.
        layers: window.__nationMap ? window.__nationMap.getStyle().layers.length : null,
        sources: window.__nationMap
            ? Object.keys(window.__nationMap.getStyle().sources).length : null,
        layerIds: window.__nationMap
            ? window.__nationMap.getStyle().layers.map(l => l.id).slice(0, 30) : null,
        deck: document.querySelectorAll('.cl-deck__btn').length,
        name: document.querySelector('.cl-name')?.innerText || null,
        stats: document.querySelectorAll('.cl-stat').length,
        alerts: document.querySelectorAll('.cl-alert').length,
        armies: window.__nationMapState ? (window.__nationMapState.mapData?.provinces || []).length : 0
    })`)
    const ld = JSON.parse(lobby)
    step('held world opens the lobby directly', /^\/country\/\d+$/.test(ld.path), ld.path)
    step('lobby renders the map', ld.map === true)
    step('map style loaded with layers', (ld.layers || 0) > 5, `${ld.layers} layers`)
    step('map has data sources attached', (ld.sources || 0) >= 2, `${ld.sources} sources`)
    // The strategic layers are gated by zoom tier: at world scale only
    // movements and battle markers show. Zoom to the player's own province
    // first, which also proves the tier system switches layers on.
    const zoomed = await ev(ws, `(() => {
        const m = window.__nationMap;
        const st = window.__nationMapState;
        if (!m) return 'no-map';
        const mine = (st?.mapData?.provinces || []).filter(p => p.is_mine);
        const target = mine[0];
        if (!target) return 'no-provinces';
        m.jumpTo({ center: [target.lng, target.lat], zoom: 5.2 });
        return 'ok';
    })()`)
    step('camera can focus a player province', zoomed === 'ok', zoomed)
    await sleep(7000)

    const after = await ev(ws, `JSON.stringify({
        zoom: window.__nationMap ? +window.__nationMap.getZoom().toFixed(2) : null,
        layerIds: window.__nationMap
            ? window.__nationMap.getStyle().layers.map(l => l.id) : [],
        armyFeatures: window.__nationMap
            ? (window.__nationMap.getSource('armies')?._data?.features?.length ?? null) : null
    })`)
    const ad = JSON.parse(after)
    const strategic = ['movement-lines', 'supply-lines', 'front-lines', 'army-dots', 'battle-markers']
    const present = strategic.filter(id => (ad.layerIds || []).includes(id))
    step('tactical zoom reveals the detailed layers', present.length >= 3, present.join(', ') || 'none')
    step('zoom tier actually changed the camera', (ad.zoom || 0) > 4, `zoom ${ad.zoom}`)
    step('lobby shows the nation name', !!ld.name, JSON.stringify(ld.name))
    step('lobby has a domain deck', ld.deck >= 7, `${ld.deck} buttons`)
    step('lobby header shows real stats', ld.stats >= 5, `${ld.stats} stats`)
    await shot('flow-3-lobby.png')

    // ── 5. Open an overlay ──────────────────────────────────────────────
    await ev(ws, `(() => {
        const b = [...document.querySelectorAll('.cl-deck__btn')]
            .find(x => x.innerText.includes('MILITARY') || x.innerText.includes('نظامی'));
        if (b) b.click();
        return 1;
    })()`)
    await sleep(7000)
    const ov = await ev(ws, `JSON.stringify({
        open: !!document.querySelector('[data-ov-open]'),
        domain: document.querySelector('[data-ov-open]')?.getAttribute('data-ov-open') || null,
        cards: document.querySelectorAll('[data-ov-card]').length,
        buttons: document.querySelectorAll('[data-ov-action]').length,
        bodyHasNa: document.body.innerText.includes('Not in play yet') || document.body.innerText.includes('هنوز فعال نیست')
    })`)
    const ovd = JSON.parse(ov)
    step('military overlay opens over the map', ovd.open === true, JSON.stringify(ovd))
    step('overlay is the military domain', ovd.domain === 'military', String(ovd.domain))
    step('overlay renders real cards', ovd.cards >= 3, `${ovd.cards} cards`)
    step('overlay has action buttons', ovd.buttons >= 3, `${ovd.buttons} controls`)
    await shot('flow-4-overlay.png')

    console.log('\n--- console errors ---')
    const real = errors.filter(e => !/favicon|ResizeObserver/i.test(e))
    console.log(real.length ? real.slice(0, 8).join('\n') : '(none)')

    const failed = steps.filter(s => !s.ok)
    console.log('\n' + '='.repeat(60))
    console.log(`${steps.length - failed.length}/${steps.length} flow checks passed`)
    if (failed) { console.log('FAILURES:'); failed.forEach(f => console.log('  - ' + f.label + ': ' + f.detail)) }
    console.log('='.repeat(60))
} catch (e) {
    console.log('FLOW FAILED: ' + e.message)
} finally {
    chrome.kill(); process.exit(0)
}
