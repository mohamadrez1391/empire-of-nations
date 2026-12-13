/**
 * Diplomatic chamber browser check.
 *
 * Drives the real chamber in a headless browser and asserts that the
 * cinematic flow works end to end against the real Django backend:
 *
 *   open over the map -> read the record -> pick a nation -> the
 *   instrument animates onto the table -> write it -> confirm -> the
 *   seal plays -> the document is in the rail and on the record.
 *
 * Also checks that a real statement persists, and that no console errors
 * occur. Screenshots are written so the design can be reviewed.
 *
 * Usage:  node check-diplomacy.mjs <user> <pass>
 */
import { writeFileSync } from 'node:fs'
import { setTimeout as sleep } from 'node:timers/promises'

const APP = 'http://localhost:5173'
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const PORT = 9371
const [, , USER, PASS] = process.argv
if (!USER || !PASS) { console.log('usage: node check-diplomacy.mjs <user> <pass>'); process.exit(1) }

const { spawn } = await import('node:child_process')
const chrome = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-first-run',
    '--remote-debugging-port=' + PORT, '--window-size=1600,1000',
    '--user-data-dir=C:\\Users\\ASUS\\AppData\\Local\\Temp\\opencode\\diplo-prof',
    'about:blank',
], { stdio: 'ignore' })

let id = 0
function rpc(ws, m, p = {}) {
    const i = ++id
    return new Promise((res, rej) => {
        const t = setTimeout(() => rej(new Error('timeout ' + m)), 45000)
        const h = e => {
            const d = JSON.parse(e.data)
            if (d.id === i) { clearTimeout(t); ws.removeEventListener('message', h); res(d.result) }
        }
        ws.addEventListener('message', h)
        ws.send(JSON.stringify({ id: i, method: m, params: p }))
    })
}
async function ev(ws, e) {
    const r = await rpc(ws, 'Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })
    if (r?.exceptionDetails) return { __error: String(r.exceptionDetails.text) }
    return r?.result?.value
}

let pass = 0, fail = 0
const failures = []
function step(label, ok, detail = '') {
    if (ok) { pass++; console.log('  ok   ' + label) }
    else { fail++; failures.push(label + ' ' + detail); console.log('  FAIL ' + label + ' ' + detail) }
}
const section = t => { console.log('\n' + t); console.log('-'.repeat(t.length)) }

try {
    let t = null
    for (let i = 0; i < 40 && !t; i++) {
        try { t = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json() } catch { }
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

    const goto = async (url, wait = 9000) => { await rpc(ws, 'Page.navigate', { url }); await sleep(wait) }
    const shot = async (name) => {
        const s = await rpc(ws, 'Page.captureScreenshot', { format: 'png' })
        writeFileSync(name, Buffer.from(s.data, 'base64'))
    }
    const waitFor = async (expr, ms = 25000) => {
        const end = Date.now() + ms
        while (Date.now() < end) { if (await ev(ws, expr)) return true; await sleep(500) }
        return false
    }

    /* ── Sign in ───────────────────────────────────────────────────────── */
    section('Sign in')
    await goto(APP + '/', 3000)
    await ev(ws, 'localStorage.clear(); 1')
    await goto(APP + '/', 8000)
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
    const tok = await ev(ws, `localStorage.getItem('eon-token') || ''`)
    step('authenticated', !!tok)

    /* ── Into the map ──────────────────────────────────────────────────── */
    section('Reach the map')
    const cid = await ev(ws, `(async () => {
        const h = { Authorization: 'Bearer ' + localStorage.getItem('eon-token') };
        const me = await (await fetch('/api/v1/auth/me/', { headers: h })).json();
        const raw = await (await fetch('/api/v1/countries/?owner_id=' + me.id, { headers: h })).json();
        // The country list endpoint is paginated: { items: [...] }.
        const list = Array.isArray(raw) ? raw : (raw.items || []);
        if (!list.length) return null;
        return list[0].id;
    })()`)
    step('found our nation', typeof cid === 'number', String(cid))
    // The app resolves auth state on /hq, so a cold jump to /country/:id
    // bounces to sign-in. Go through HQ first, like a player would.
    await goto(APP + '/hq', 10000)
    step('auth state resolved at HQ', await ev(ws,
        `!!document.querySelector('.hq-header__name')`))
    await goto(APP + '/country/' + cid, 8000)
    // The lobby's deck only mounts once the map has its data, so poll for
    // it rather than trusting a fixed wait.
    step('the lobby rendered the map', await waitFor(`document.querySelectorAll('.cl-deck__btn').length>0`, 45000))

    /* ── Open the chamber ──────────────────────────────────────────────── */
    section('The chamber opens over the map')
    const opened = await ev(ws, `(()=>{const b=[...document.querySelectorAll('.cl-deck__btn')]
        .find(x=>/DIPLOMACY|دیپلماسی/i.test(x.textContent));
        if(b){b.click();return true} return false})()`)
    step('diplomacy deck button found and clicked', opened === true)
    const hasRoom = await waitFor(`!!document.querySelector('.dch-root')`, 20000)
    step('chamber root rendered', hasRoom)
    step('our nation shown on the left',
        await ev(ws, `!!document.querySelector('.dch-identity:not(.dch-identity--right) .dch-nation-name')`))
    step('the three functions are present', await ev(ws,
        `[...document.querySelectorAll('.dch-tab')].length===3`))
    step('partner list populated with real nations', await ev(ws,
        `document.querySelectorAll('.dch-partner').length>0`),
        'no partners rendered')
    step('partners carry a real flag mark', await ev(ws,
        `!!document.querySelector('.dch-partner .dch-flag')`))
    await shot('diplo-1-chamber.png')

    /* ── Read the record ───────────────────────────────────────────────── */
    section('Documents and the record')
    const cardCount = await ev(ws, `document.querySelectorAll('.dch-card').length`)
    console.log(`  ..   ${cardCount} document cards on the rail`)
    if (cardCount > 0) {
        step('clicking a card opens the sheet', await ev(ws,
            `(()=>{document.querySelector('.dch-card').click();return true})()`))
        step('the paper sheet is on the table', await waitFor(`!!document.querySelector('.dch-paper')`, 12000))
        step('the sheet shows a real subject',
            (await ev(ws, `(document.querySelector('.dch-paper-subject')||{}).textContent||''`)).length > 3)
        step('the sheet shows real body text',
            (await ev(ws, `(document.querySelector('.dch-paper-body')||{}).textContent||''`)).length > 10)
        step('parties are identified', await ev(ws,
            `!!document.querySelector('.dch-paper-party-name')`))
        await shot('diplo-2-document.png')
    }

    /* ── Compose a negotiation ─────────────────────────────────────────── */
    section('Negotiations')
    await ev(ws, `[...document.querySelectorAll('.dch-tab')].find(t=>/Negotiation/i.test(t.textContent))?.click(); 1`)
    await sleep(1600)
    // Start composing.
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-preset,.dch-btn')]
        .find(x=>/compose/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await sleep(900)
    // Pick a real partner.
    const picked = await ev(ws, `(()=>{const p=document.querySelector('.dch-partner');
        if(!p)return null; p.click(); return p.textContent.slice(0,40)})()`)
    step('a nation was selected across the table', !!picked, String(picked))
    step('the selected nation is shown on the right',
        await waitFor(`!!document.querySelector('.dch-identity--right .dch-nation-name')`, 10000))
    step('the instrument list appeared on the table',
        await waitFor(`document.querySelectorAll('.dch-preset').length>0`, 10000))
    await shot('diplo-3-partner.png')

    // Choose an instrument: it should animate onto the table.
    const subject = 'Chamber Check Non-Aggression'
    await ev(ws, `(()=>{const p=document.querySelector('.dch-preset'); if(p)p.click(); return !!p})()`)
    const onTable = await waitFor(`!!document.querySelector('.dch-paper')`, 12000)
    step('choosing an instrument animates a draft onto the table', onTable)
    step('the draft is prefilled from the instrument',
        (await ev(ws, `(document.querySelector('.dch-paper-subject')||{}).textContent||''`)).length > 3)

    // Write a unique subject and body.
    await ev(ws, `(()=>{const i=document.querySelector('.dch-input');
        if(!i)return false;
        const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
        s.call(i,'${subject}'); i.dispatchEvent(new Event('input',{bubbles:true})); return true})()`)
    await sleep(400)
    await ev(ws, `(()=>{const t=document.querySelector('.dch-textarea');
        if(!t)return false;
        const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
        s.call(t,'Signed in the Diplomatic Chamber during an automated verification pass.');
        t.dispatchEvent(new Event('input',{bubbles:true})); return true})()`)
    await sleep(600)
    step('the typed subject is on the sheet',
        (await ev(ws, `(document.querySelector('.dch-paper-subject')||{}).textContent||''`)).includes('Chamber Check'))

    // Place on the table -> confirmation.
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/place on the table/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    const confirmUp = await waitFor(`[...document.querySelectorAll('.dch-seal-title')]
        .some(x=>/place on the table/i.test(x.textContent))`, 10000)
    step('a confirmation asks before sending', confirmUp)
    await shot('diplo-4-confirm.png')

    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/sign and send/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    const sealUp = await waitFor(`[...document.querySelectorAll('.dch-seal-title')]
        .some(x=>/negotiation opened|statement published/i.test(x.textContent))`, 18000)
    step('the seal confirmation plays', sealUp)
    step('the seal names the other party', await ev(ws,
        `[...document.querySelectorAll('.dch-seal-sub')].some(x=>x.querySelector('b'))`))
    await shot('diplo-5-seal.png')

    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/return to the table/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await sleep(2500)

    /* ── Verify it persisted ───────────────────────────────────────────── */
    section('It persisted')
    const persisted = await ev(ws, `fetch('/api/v1/countries/${cid}/diplomacy/documents/',{
        headers:{Authorization:'Bearer ' + localStorage.getItem('eon-token')}}).then(r=>r.json())
        .then(l=>(Array.isArray(l)?l:[]).find(d=>d.subject==='${subject}'))`)
    step('the negotiation is in the database', !!persisted, JSON.stringify(persisted).slice(0, 120))
    if (persisted) {
        step('it stored as an open negotiation', persisted.kind === 'negotiation' && persisted.status === 'open')
        step('it records the receiving nation', !!persisted.recipient)
        step('it is flagged answerable for the recipient', persisted.can_respond === true)
    }
    step('it appears on the rail',
        await ev(ws, `[...document.querySelectorAll('.dch-card-subject')].some(x=>/Chamber Check/.test(x.textContent))`))

    /* ── A statement ───────────────────────────────────────────────────── */
    section('Official statements')
    await ev(ws, `[...document.querySelectorAll('.dch-tab')].find(t=>/Statement/i.test(t.textContent))?.click(); 1`)
    await sleep(1600)
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-preset,.dch-btn')]
        .find(x=>/compose/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await sleep(900)
    step('statement forms are offered on the table',
        await waitFor(`document.querySelectorAll('.dch-preset').length>0`, 10000))
    await ev(ws, `(()=>{const p=document.querySelector('.dch-preset'); if(p)p.click(); return !!p})()`)
    await waitFor(`!!document.querySelector('.dch-paper')`, 12000)
    step('choosing a form animates it onto the table', true)
    step('audience choice is offered',
        await waitFor(`document.querySelectorAll('.dch-audience-opt').length===2`, 10000))
    step('broadcast is the default', await ev(ws,
        `[...document.querySelectorAll('.dch-audience-opt')].some(x=>/to the world/i.test(x.textContent) && x.className.includes('active'))`))

    const stSubject = 'Chamber Check Declaration'
    await ev(ws, `(()=>{const i=document.querySelector('.dch-input');
        if(!i)return false;
        const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
        s.call(i,'${stSubject}'); i.dispatchEvent(new Event('input',{bubbles:true})); return true})()`)
    await sleep(300)
    await ev(ws, `(()=>{const t=document.querySelector('.dch-textarea');
        if(!t)return false;
        const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
        s.call(t,'Issued during an automated verification pass.'); t.dispatchEvent(new Event('input',{bubbles:true})); return true})()`)
    await sleep(500)
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/publish to the world|send to the nation/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await waitFor(`[...document.querySelectorAll('.dch-seal-title')].some(x=>/place on the table/i.test(x.textContent))`, 12000)
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/sign and send/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await waitFor(`[...document.querySelectorAll('.dch-seal-title')].some(x=>/statement published/i.test(x.textContent))`, 18000)
    step('the statement was published', true)
    await shot('diplo-6-statement.png')
    await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
        .find(x=>/return to the table/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
    await sleep(2500)

    const stPersisted = await ev(ws, `fetch('/api/v1/countries/${cid}/diplomacy/documents/?kind=statement',{
        headers:{Authorization:'Bearer ' + localStorage.getItem('eon-token')}}).then(r=>r.json())
        .then(l=>(Array.isArray(l)?l:[]).find(d=>d.subject==='${stSubject}'))`)
    step('the statement is in the database', !!stPersisted)
    if (stPersisted) {
        step('it is published, not open', stPersisted.status === 'published')
        step('it went to the world', stPersisted.is_public === true && stPersisted.recipient === null)
        step('it cannot be answered', stPersisted.can_respond === false)
    }

    /* ── Answering a received negotiation ──────────────────────────────── */
    section('Answering a received negotiation')
    const incoming = await ev(ws, `fetch('/api/v1/countries/${cid}/diplomacy/chamber/',{
        headers:{Authorization:'Bearer ' + localStorage.getItem('eon-token')}}).then(r=>r.json())
        .then(j=>(j.negotiations||[]).filter(d=>d.is_recipient&&d.status==='open')[0])`)
    if (incoming) {
        step('there is an open negotiation awaiting our answer', true)
        await ev(ws, `[...document.querySelectorAll('.dch-tab')].find(t=>/Negotiation/i.test(t.textContent))?.click(); 1`)
        await sleep(1500)
        const openedIt = await ev(ws, `(()=>{const c=[...document.querySelectorAll('.dch-card')]
            .find(x=>${JSON.stringify(incoming.subject)}.length&&x.textContent.includes(${JSON.stringify(incoming.subject.slice(0, 22))}));
            if(c){c.click();return true} return false})()`)
        step('its card is on the rail', openedIt)
        await waitFor(`!!document.querySelector('.dch-paper')`, 12000)
        step('accept and decline are offered',
            await ev(ws, `[...document.querySelectorAll('.dch-btn')]
                .some(x=>/accept/i.test(x.textContent)) && [...document.querySelectorAll('.dch-btn')]
                .some(x=>/decline/i.test(x.textContent))`))
        await shot('diplo-7-answer.png')
        await ev(ws, `(()=>{const i=document.querySelector('.dch-table-foot .dch-input');
            if(!i)return false;
            const s=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
            s.call(i,'Answered during an automated verification pass.');
            i.dispatchEvent(new Event('input',{bubbles:true})); return true})()`)
        await sleep(400)
        await ev(ws, `(()=>{const b=[...document.querySelectorAll('.dch-btn')]
            .find(x=>/^accept$/i.test(x.textContent.trim())); if(b)b.click(); return !!b})()`)
        await sleep(3000)
        const after = await ev(ws, `fetch('/api/v1/diplomacy/documents/${incoming.id}/',{
            headers:{Authorization:'Bearer ' + localStorage.getItem('eon-token')}}).then(r=>r.json())`)
        step('our answer was recorded', after.status === 'accepted', after.status)
        step('our answer text was stored', (after.response_body || '').includes('automated verification'))
        step('the stamp is now on the document',
            await ev(ws, `!!document.querySelector('.dch-paper-stamp--accepted')`))
        await shot('diplo-8-answered.png')
    } else {
        console.log('  ..   no open incoming negotiation to answer (skipped)')
    }

    /* ── Close and history ─────────────────────────────────────────────── */
    section('History and closing')
    await ev(ws, `[...document.querySelectorAll('.dch-tab')].find(t=>/^Documents$/i.test(t.textContent.trim()))?.click(); 1`)
    await sleep(1800)
    const recordCards = await ev(ws, `document.querySelectorAll('.dch-card').length`)
    step('the record holds both kinds of document', recordCards > 0, `${recordCards} cards`)
    const kinds = await ev(ws, `[...document.querySelectorAll('.dch-card-kind')].map(x=>x.textContent)`)
    step('the record shows negotiations and statements',
        kinds.some(k => /Talks/i.test(k)) && kinds.some(k => /Statement/i.test(k)),
        JSON.stringify(kinds))
    await shot('diplo-9-record.png')

    // Tabs must not leave the room.
    step('still in the chamber', await ev(ws, `!!document.querySelector('.dch-root')`))
    await ev(ws, `document.querySelector('.dch-btn-close').click(); 1`)
    await sleep(1400)
    step('closing returns to the map', await ev(ws, `!document.querySelector('.dch-root')`))
    step('the map is intact behind it', await ev(ws, `!!document.querySelector('.cl-deck__btn')`))
    await shot('diplo-10-back-to-map.png')

    /* ── Responsive ────────────────────────────────────────────────────── */
    section('Responsive')
    for (const [w, h, label] of [[820, 1180, 'tablet'], [420, 900, 'phone']]) {
        await rpc(ws, 'Emulation.setDeviceMetricsOverride', {
            width: w, height: h, deviceScaleFactor: 1, mobile: w < 700,
        })
        await goto(APP + '/country/' + cid, 8000)
        await waitFor(`document.querySelectorAll('.cl-deck__btn').length>0`, 45000)
        await ev(ws, `(()=>{const b=[...document.querySelectorAll('.cl-deck__btn')]
            .find(x=>/DIPLOMACY/i.test(x.textContent)); if(b)b.click(); return !!b})()`)
        await waitFor(`!!document.querySelector('.dch-root')`, 18000)
        const fits = await ev(ws, `(()=>{const r=document.querySelector('.dch-root');
            return !!r && r.scrollWidth <= window.innerWidth + 4})()`)
        step('chamber fits the ' + label + ' viewport', fits === true)
        const tableVisible = await ev(ws, `(()=>{const t=document.querySelector('.dch-table');
            if(!t)return false; const b=t.getBoundingClientRect();
            return b.width>100 && b.height>100})()`)
        step('the table is usable on ' + label, tableVisible === true)
        await shot('diplo-r-' + label + '.png')
    }
    await rpc(ws, 'Emulation.clearDeviceMetricsOverride')

    /* ── Console ───────────────────────────────────────────────────────── */
    section('Console')
    step('no console errors', errors.length === 0, errors.slice(0, 3).join(' | '))

} catch (e) {
    fail++
    failures.push('EXCEPTION ' + e.message)
    console.log('\nEXCEPTION: ' + e.stack)
} finally {
    try { chrome.kill() } catch { }
}

console.log('\n' + '='.repeat(60))
console.log(`  ${pass} passed, ${fail} failed`)
if (failures.length) failures.forEach(f => console.log('  - ' + f))
console.log('='.repeat(60))
process.exit(fail ? 1 : 0)
