/**
 * FullMap — the world map page, now driven by StrategyMap.
 *
 * Replaces the old Leaflet implementation with the unified MapLibre
 * system: one map engine for both the flat strategy view and the 3D
 * globe. This page keeps its shell chrome — world selector, country
 * sidebar, strategic mode buttons, contextual province/country panels
 * and army movement creation — and delegates all rendering, selection
 * and projection switching to StrategyMap.
 *
 * Every value shown here comes from a real API row: world map payload
 * (ownership, terrain, garrison), strategy payload (armies, movements)
 * and the country list (population, GDP, military). Nothing is invented.
 */
import { useState, useEffect, useMemo, useCallback, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, Link } from 'react-router-dom'
import { api } from '../api/client'
import StrategyMap from '../map/core/StrategyMap'
import { strategicValue, TERRAIN_LABELS } from '../map/layers/gameState'

const COUNTRY_NAMES_FA = {
    'United States': 'آمریکا', 'China': 'چین', 'Russia': 'روسیه', 'United Kingdom': 'بریتانیا',
    'France': 'فرانسه', 'Germany': 'آلمان', 'Japan': 'ژاپن', 'India': 'هند', 'Brazil': 'برزیل',
    'Turkey': 'ترکیه', 'South Korea': 'کره جنوبی', 'North Korea': 'کره شمالی', 'Iran': 'ایران',
    'Saudi Arabia': 'عربستان', 'Egypt': 'مصر', 'Israel': 'اسرائیل', 'Australia': 'استرالیا',
    'Canada': 'کانادا', 'Mexico': 'مکزیک', 'Argentina': 'آرژانتین', 'South Africa': 'آفریقای جنوب',
    'Italy': 'ایتالیا', 'Spain': 'اسپانیا',
}

const TERRAIN_ICON = {
    plains: '🌾', forest: '🌲', hills: '⛰️', mountain: '🏔️', grassland: '🌾',
    desert: '🏜️', urban: '🏙️', coastal: '🌊', island: '🏝️', marsh: '🌿',
    river_valley: '🏞️', tundra: '🧊', jungle: '🌴',
}

const MAP_MODES = [
    { id: 'political', icon: '🏳️', en: 'Political', fa: 'سیاسی' },
    { id: 'terrain', icon: '⛰️', en: 'Terrain', fa: 'زمین' },
    { id: 'military', icon: '⚔️', en: 'Military', fa: 'نظامی' },
    { id: 'economy', icon: '💰', en: 'Economy', fa: 'اقتصاد' },
    { id: 'diplomacy', icon: '🤝', en: 'Diplomacy', fa: 'دیپلماسی' },
    { id: 'intel', icon: '🕵️', en: 'Intel', fa: 'اطلاعات' },
]

// Map this page's mode ids onto StrategyMap's mode vocabulary.
const STRATEGY_MODE = { intel: 'fog' }

export default function FullMap() {
    const { i18n } = useTranslation()
    const navigate = useNavigate()
    const fa = i18n.language === 'fa'

    const [worlds, setWorlds] = useState([])
    const [selectedWorld, setSelectedWorld] = useState(null)
    const [countries, setCountries] = useState([])
    const [selectedCountry, setSelectedCountry] = useState(null)
    const [selectedProvince, setSelectedProvince] = useState(null)
    const [sidebarOpen, setSidebarOpen] = useState(true)
    const [mode, setMode] = useState('political')
    const [relations, setRelations] = useState([])
    const [myCountryId, setMyCountryId] = useState(null)
    const [mapData, setMapData] = useState(null)
    const [strategy, setStrategy] = useState(null)
    const [cmdMsg, setCmdMsg] = useState(null)
    // Movement arming: { fromProvinceId, unitType, available }
    const [moveArm, setMoveArm] = useState(null)
    const [moveQty, setMoveQty] = useState(1)
    const pollRef = useRef(null)

    const loadMapData = useCallback(async (worldId, silent) => {
        try {
            const data = await api.getWorldMap(worldId)
            setMapData(data)
            return data
        } catch {
            if (!silent) setCmdMsg({ type: 'err', text: 'Map data unavailable' })
            return null
        }
    }, [])

    // Worlds list.
    useEffect(() => {
        api.getWorlds().catch(() => ({ items: [] })).then((wRes) => {
            const items = Array.isArray(wRes) ? wRes : (wRes.items || [])
            setWorlds(items)
            if (items.length > 0) setSelectedWorld(items[0])
        })
    }, [])

    // Countries + viewer identity + relations + map data per world.
    useEffect(() => {
        if (!selectedWorld) return
        let cancelled = false
        api.getCountries(`world_id=${selectedWorld.id}`).catch(() => ({ items: [] }))
            .then(res => {
                if (cancelled) return
                const list = Array.isArray(res) ? res : (res.items || [])
                setCountries(list)
                setSelectedCountry(null)
                setSelectedProvince(null)
                setMoveArm(null)
                api.getMe().then((me) => {
                    if (cancelled) return
                    const mine = list.find((c) => c.owner_id === me.id)
                    setMyCountryId(mine ? mine.id : null)
                    if (mine) {
                        api.getDiplomaticRelations(mine.id).catch(() => []).then((r) => {
                            if (!cancelled) setRelations(Array.isArray(r) ? r : [])
                        })
                        api.getStrategy(mine.id).catch(() => null).then((st) => {
                            if (!cancelled) setStrategy(st)
                        })
                    } else {
                        setRelations([])
                        setStrategy(null)
                    }
                }).catch(() => {})
            })
        loadMapData(selectedWorld.id)
        if (pollRef.current) clearInterval(pollRef.current)
        pollRef.current = setInterval(() => {
            if (!document.hidden) loadMapData(selectedWorld.id, true)
        }, 30000)
        return () => { cancelled = true; if (pollRef.current) clearInterval(pollRef.current) }
    }, [selectedWorld, loadMapData])

    // Auto-clear the command message.
    useEffect(() => {
        if (!cmdMsg) return
        const t = setTimeout(() => setCmdMsg(null), 5000)
        return () => clearTimeout(t)
    }, [cmdMsg])

    const provincesById = useMemo(() => {
        const m = new Map()
        ;(mapData?.provinces || []).forEach((p) => m.set(p.id, p))
        return m
    }, [mapData])

    const ownedCount = countries.filter(c => c.owner_id).length
    const warCount = countries.filter(c => c.at_war).length
    const availableCount = countries.filter(c => !c.owner_id).length

    // ── Army movement creation (real API, path + ETA from server) ─────
    const issueMove = useCallback(async (destProvinceId) => {
        if (!moveArm || !myCountryId) return
        setCmdMsg(null)
        const fromProv = provincesById.get(moveArm.fromProvinceId)
        const actorCountryId = fromProv?.owner_id
        if (!actorCountryId) return
        try {
            const res = await api.createMovement(actorCountryId, {
                from_province_id: moveArm.fromProvinceId,
                to_province_id: destProvinceId,
                unit_type: moveArm.unitType,
                quantity: Math.max(1, parseInt(moveQty, 10) || 1),
            })
            setCmdMsg({ type: 'ok', text: fa ? `حرکت آغاز شد (مسیر ${res.path.length} استان، ${res.eta_turn} دور).` : `Marching (${res.path.length} provinces, ETA ${res.eta_turn} turns).` })
            setMoveArm(null)
            // Refresh both operational layers after a real mutation.
            loadMapData(selectedWorld.id, true)
            if (myCountryId) {
                api.getStrategy(myCountryId).catch(() => null).then(setStrategy)
            }
        } catch (e) {
            setCmdMsg({ type: 'err', text: e.message })
        }
    }, [moveArm, moveQty, myCountryId, provincesById, fa, selectedWorld, loadMapData])

    // ── Selection handlers from StrategyMap ────────────────────────────
    const handleSelectProvince = useCallback((p) => {
        if (moveArm) {
            // Destination mode: only own provinces are legal endpoints.
            const prov = provincesById.get(p.id)
            if (!prov || prov.owner_id !== myCountryId) {
                setCmdMsg({ type: 'err', text: fa ? 'مقصد باید از استان‌های خودی باشد.' : 'Destination must be one of your provinces.' })
                return
            }
            issueMove(prov.id)
            return
        }
        setSelectedCountry(null)
        setSelectedProvince(p)
    }, [moveArm, myCountryId, fa, issueMove, provincesById])

    const handleSelectCountry = useCallback((c) => {
        setSelectedProvince(null)
        setMoveArm(null)
        const match = countries.find(x => x.id === c.id) || null
        setSelectedCountry(match || (c.name ? { name: c.name, id: c.id, _geoOnly: true } : null))
    }, [countries])

    const clearSelections = useCallback(() => {
        setSelectedCountry(null)
        setSelectedProvince(null)
        setMoveArm(null)
    }, [])

    const strategyMode = STRATEGY_MODE[mode] || mode
    const selProvRecord = selectedProvince ? provincesById.get(selectedProvince.id) : null
    const selOwner = selProvRecord ? countries.find(c => c.id === selProvRecord.owner_id) : null
    // Own armies stationed at the selected province, from the strategy
    // payload (owner-scoped, real rows).
    const selArmies = useMemo(() => {
        if (!selectedProvince) return []
        return (strategy?.armies || []).filter(a => a.province_id === selectedProvince.id)
    }, [strategy, selectedProvince])

    const focusProvince = useMemo(() => {
        if (!selectedProvince) return null
        const p = provincesById.get(selectedProvince.id)
        return p && Number.isFinite(p.lng) ? { center: [p.lng, p.lat] } : null
    }, [selectedProvince, provincesById])

    return (
        <div className="wmap-root" style={{ display: 'flex', flexDirection: 'row-reverse', height: '100%', minHeight: '480px', background: 'radial-gradient(1200px 500px at 50% -8%, rgba(61,143,197,0.14) 0%, transparent 60%), linear-gradient(180deg, #18242e 0%, var(--nc-bg-0) 34%, #141b21 70%, #161817 100%)', fontFamily: "'Inter',sans-serif", position: 'relative' }}>
            <style>{`
                .nc-info-panel { animation: ncFade .2s ease; }
                @keyframes ncFade { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
                .wmap-mode-btn { cursor: pointer; font-size: 0.95rem; padding: 0.3rem 0.5rem; border-radius: 7px; background: rgba(10,12,22,0.8); border: 1px solid rgba(255,255,255,0.1); }
                .wmap-mode-btn.on { background: rgba(212,168,67,0.18); border-color: rgba(212,168,67,0.55); }
            `}</style>

            {/* ── Sidebar ── */}
            <div style={{
                width: sidebarOpen ? '300px' : '0px', background: 'var(--nc-bg-1)',
                borderLeft: '1px solid rgba(214,172,69,0.22)', overflow: 'hidden',
                transition: 'width 0.3s ease', display: 'flex', flexDirection: 'column', flexShrink: 0,
            }}>
                <div style={{ padding: '1.25rem', borderBottom: '1px solid rgba(212,168,67,0.1)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                        <h2 style={{ fontFamily: "'Orbitron',sans-serif", color: '#d4a843', fontSize: '1rem', margin: 0 }}>
                            🗺️ {fa ? 'نقشه جهان' : 'World Map'}
                        </h2>
                        <Link to="/dashboard" style={{ color: '#7878a0', fontSize: '0.8rem', textDecoration: 'none' }}>
                            {fa ? '← بازگشت' : '← Back'}
                        </Link>
                    </div>
                    <div style={{ marginBottom: '1rem' }}>
                        <select value={selectedWorld?.id || ''} onChange={e => { const w = worlds.find(w => w.id === parseInt(e.target.value)); setSelectedWorld(w) }}
                            style={{ width: '100%', padding: '0.5rem', background: 'var(--nc-bg-3)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: '8px', color: 'var(--text-primary)', fontSize: '0.85rem' }}>
                            {worlds.map(w => <option key={w.id} value={w.id}>{w.name} ({w.start_year || ''}–{w.end_year || '…'})</option>)}
                        </select>
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <div style={{ padding: '0.5rem', background: 'var(--nc-bg-3)', borderRadius: '8px', textAlign: 'center' }}>
                            <div style={{ color: 'var(--nc-green-2)', fontWeight: 700, fontSize: '1.1rem' }}>{ownedCount}</div>
                            <div style={{ color: 'var(--nc-text-tertiary)', fontSize: '0.6rem' }}>{fa ? 'صاحب‌دار' : 'Owned'}</div>
                        </div>
                        <div style={{ padding: '0.5rem', background: 'var(--nc-bg-3)', borderRadius: '8px', textAlign: 'center' }}>
                            <div style={{ color: 'var(--nc-red-2)', fontWeight: 700, fontSize: '1.1rem' }}>{warCount}</div>
                            <div style={{ color: 'var(--nc-text-tertiary)', fontSize: '0.6rem' }}>{fa ? 'در جنگ' : 'At War'}</div>
                        </div>
                        <div style={{ padding: '0.5rem', background: 'var(--nc-bg-3)', borderRadius: '8px', textAlign: 'center' }}>
                            <div style={{ color: 'var(--nc-cyan-2)', fontWeight: 700, fontSize: '1.1rem' }}>{availableCount}</div>
                            <div style={{ color: 'var(--nc-text-tertiary)', fontSize: '0.6rem' }}>{fa ? 'موجود' : 'Available'}</div>
                        </div>
                    </div>
                </div>
                <div style={{ flex: 1, overflowY: 'auto', padding: '1rem' }}>
                    <div style={{ color: '#7878a0', fontSize: '0.75rem', marginBottom: '0.5rem' }}>{fa ? `کشورها (${countries.length})` : `Countries (${countries.length})`}</div>
                    {[...countries].sort((a, b) => (b.military_power || 0) - (a.military_power || 0)).map(c => (
                        <div key={c.id} onClick={() => { setMoveArm(null); setSelectedProvince(null); setSelectedCountry(c) }}
                            style={{ padding: '0.5rem 0.75rem', marginBottom: '0.25rem', background: selectedCountry?.id === c.id ? 'rgba(212,168,67,0.15)' : 'transparent', border: selectedCountry?.id === c.id ? '1px solid rgba(212,168,67,0.4)' : '1px solid transparent', borderRadius: '8px', cursor: 'pointer', transition: 'all 0.15s', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ color: '#e8e8f0', fontSize: '0.85rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                {c.flag ? c.flag + ' ' : ''}{fa ? (COUNTRY_NAMES_FA[c.name] || c.name) : c.name}
                            </span>
                            <span style={{ flexShrink: 0, marginLeft: '0.5rem' }}>
                                {c.at_war && <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#e84057', display: 'inline-block' }} />}
                                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: c.owner_id ? '#34d399' : '#3b82f6', display: 'inline-block', marginLeft: c.at_war ? '4px' : '0' }} />
                            </span>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── Map ── */}
            <div style={{ flex: 1, position: 'relative' }}
                data-zoom="0" data-provinces={(mapData?.provinces || []).length}
                data-selprov={selectedProvince?.id ?? ''}>
                <button onClick={() => setSidebarOpen(!sidebarOpen)}
                    style={{ position: 'absolute', top: '1rem', right: sidebarOpen ? '310px' : '10px', zIndex: 1000, padding: '0.5rem 0.75rem', background: '#0e1019', border: '1px solid rgba(212,168,67,0.3)', borderRadius: '8px', color: '#d4a843', cursor: 'pointer', fontSize: '1.2rem', transition: 'right 0.3s ease', boxShadow: '0 4px 12px rgba(0,0,0,0.5)' }}>
                    {sidebarOpen ? '◀' : '▶'}
                </button>

                <div className="map-world-pill" style={{ position: 'absolute', top: '1rem', right: sidebarOpen ? '360px' : '60px', zIndex: 1000, padding: '0.5rem 1rem', background: 'rgba(10,12,22,0.9)', border: '1px solid rgba(212,168,67,0.3)', borderRadius: '8px', backdropFilter: 'blur(10px)', transition: 'right 0.3s ease' }}>
                    <span style={{ fontFamily: "'Orbitron',sans-serif", color: '#d4a843', fontSize: '0.85rem' }}>
                        🗺️ {selectedWorld?.name || (fa ? 'نقشه جهان' : 'World Map')}
                    </span>
                </div>

                {/* Strategic mode buttons */}
                <div className="map-modes" style={{ position: 'absolute', top: '4rem', right: sidebarOpen ? '360px' : '60px', zIndex: 1000, display: 'flex', gap: '0.3rem', transition: 'right 0.3s ease', flexWrap: 'wrap', justifyContent: 'flex-end', maxWidth: '46vw' }}>
                    {MAP_MODES.map((m) => (
                        <button key={m.id} onClick={() => setMode(m.id)} title={fa ? m.fa : m.en}
                            className={`wmap-mode-btn ${mode === m.id ? 'on' : ''}`}>{m.icon}</button>
                    ))}
                </div>
                <div className="map-mode-label" style={{ position: 'absolute', top: '6.8rem', right: sidebarOpen ? '360px' : '60px', zIndex: 1000, transition: 'right 0.3s ease', fontSize: '0.68rem', color: '#8a8ab0', background: 'rgba(10,12,22,0.7)', padding: '0.2rem 0.6rem', borderRadius: '6px' }}>
                    {fa ? MAP_MODES.find((m) => m.id === mode).fa : MAP_MODES.find((m) => m.id === mode).en}
                    {mode === 'intel' && (fa ? ' — مناطق مه‌آلود جزئیات ندارند' : ' — fogged areas hide details')}
                    {moveArm && (fa ? ' — استان مقصد خودی را بزنید' : ' — click an owned destination province')}
                </div>

                {/* Armed destination bar */}
                {moveArm && (
                    <div style={{ position: 'absolute', top: '1rem', left: '50%', transform: 'translateX(-50%)', zIndex: 1001,
                        display: 'flex', gap: '0.5rem', alignItems: 'center',
                        background: 'rgba(8,12,10,0.94)', border: '1px solid rgba(66,201,176,0.5)', borderRadius: '12px',
                        padding: '0.5rem 0.8rem', fontSize: '0.76rem', color: '#7de8cd',
                        boxShadow: '0 8px 28px rgba(0,0,0,0.6)', maxWidth: '92vw', flexWrap: 'wrap', justifyContent: 'center' }}>
                        <span>🎯 {fa ? `انتقال ${moveArm.unitType}×${moveArm.available} — استان مقصد خودی را بزنید` : `Moving ${moveArm.unitType}×${moveArm.available} — click an owned destination`}</span>
                        <input type="number" min={1} max={moveArm.available} value={moveQty}
                            onChange={(e) => setMoveQty(e.target.value)}
                            style={{ width: '64px', padding: '0.3rem', background: '#0c0e18', border: '1px solid #1a1c2e', borderRadius: '6px', color: '#e8e8f0' }} />
                        <button onClick={() => setMoveArm(null)}
                            style={{ padding: '0.3rem 0.7rem', background: 'transparent', border: '1px solid rgba(255,255,255,0.2)', borderRadius: '6px', color: '#8a8ab0', cursor: 'pointer', fontSize: '0.72rem' }}>
                            {fa ? 'لغو' : 'Cancel'}
                        </button>
                    </div>
                )}

                {/* Contextual panel: province > country */}
                {!moveArm && (selProvRecord || selectedCountry) && (
                    <div className="nc-info-panel" style={{
                        position: 'absolute', bottom: '1.5rem', left: '1.5rem', zIndex: 1000, width: '330px',
                        background: 'rgba(10,12,22,0.95)', border: '1px solid rgba(212,168,67,0.35)', borderRadius: '12px',
                        padding: '1.1rem', backdropFilter: 'blur(12px)', boxShadow: '0 8px 32px rgba(0,0,0,0.6)',
                    }}>
                        <button onClick={clearSelections}
                            style={{ position: 'absolute', top: '0.5rem', right: '0.7rem', background: 'transparent', border: 'none', color: '#7878a0', cursor: 'pointer', fontSize: '1rem' }}>×</button>
                        {selProvRecord ? (
                            <ProvincePanel prov={selProvRecord} owner={selOwner} armies={selArmies}
                                myCountryId={myCountryId} fa={fa} navigate={navigate}
                                moveArm={moveArm} moveQty={moveQty} setMoveQty={setMoveQty} setMoveArm={setMoveArm}
                                focus={focusProvince} />
                        ) : selectedCountry && (
                            <CountryPanel country={selectedCountry} fa={fa} navigate={navigate} />
                        )}
                    </div>
                )}

                {cmdMsg && (
                    <div style={{ position: 'absolute', bottom: '4.6rem', left: '50%', transform: 'translateX(-50%)', zIndex: 1001,
                        padding: '0.55rem 1rem', borderRadius: '10px', fontSize: '0.78rem',
                        background: cmdMsg.type === 'ok' ? 'rgba(52,211,153,0.12)' : 'rgba(232,64,87,0.12)',
                        border: cmdMsg.type === 'ok' ? '1px solid rgba(52,211,153,0.4)' : '1px solid rgba(232,64,87,0.4)',
                        color: cmdMsg.type === 'ok' ? '#7de8cd' : '#ff9a7c' }}>
                        {cmdMsg.text}
                    </div>
                )}

                {/* Bottom command bar */}
                <div className="map-cmdbar" style={{ position: 'absolute', bottom: '4.4rem', left: '50%', transform: 'translateX(-50%)', zIndex: 999, display: 'flex', gap: '0.4rem', background: 'rgba(8,10,17,0.9)', border: '1px solid rgba(201,168,76,0.25)', borderRadius: '12px', padding: '0.4rem 0.5rem', backdropFilter: 'blur(10px)' }}>
                    <button onClick={() => { const mine = countries.find((c) => c.id === myCountryId); if (mine) navigate(`/countries/${mine.id}`); else navigate('/countries') }}
                        style={{ padding: '0.45rem 0.9rem', borderRadius: '8px', border: '1px solid rgba(201,168,76,0.4)', background: 'rgba(201,168,76,0.12)', color: '#f0d060', cursor: 'pointer', fontSize: '0.75rem', fontWeight: 700 }}>
                        👑 {fa ? 'کشور من' : 'My Nation'}
                    </button>
                    {selectedCountry && !selectedCountry._geoOnly && (
                        <button onClick={() => navigate(`/countries/${selectedCountry.id}`)}
                            style={{ padding: '0.45rem 0.9rem', borderRadius: '8px', border: '1px solid rgba(86,182,240,0.4)', background: 'rgba(86,182,240,0.1)', color: '#9adcff', cursor: 'pointer', fontSize: '0.75rem', fontWeight: 700 }}>
                            {fa ? 'گشودن کشور' : 'Open Nation'}
                        </button>
                    )}
                </div>

                {/* Edge vignette: sits above the map canvas but below the
                    shell chrome and StrategyMap's own controls (z 80–100),
                    so it darkens the terrain without dimming the buttons. */}
                <div style={{ position: 'absolute', inset: 0, zIndex: 45, pointerEvents: 'none',
                    background: 'radial-gradient(ellipse at center, transparent 52%, rgba(2,3,6,0.42) 100%)' }} />

                {/* The unified map engine */}
                <StrategyMap
                    worldId={selectedWorld?.id}
                    mapData={mapData}
                    strategy={strategy}
                    diplomacyRelations={relations}
                    mapMode={strategyMode}
                    onModeChange={(m) => {
                        // Ignore programmatic echoes; the shell owns the buttons.
                        if (m !== strategyMode) setMode(m)
                    }}
                    hideModeBar
                    onSelectProvince={handleSelectProvince}
                    onSelectCountry={handleSelectCountry}
                    selectedCountry={selectedCountry?.name || null}
                />
            </div>
        </div>
    )
}

/* ─── Contextual panels ─── */
function ProvincePanel({ prov, owner, armies, myCountryId, fa, navigate, moveArm, moveQty, setMoveQty, setMoveArm }) {
    const own = myCountryId && prov.owner_id === myCountryId
    const garrison = prov.garrison
    const terrainLabel = TERRAIN_LABELS[prov.terrain] || prov.terrain || 'plains'
    return (
        <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.6rem' }}>
                <span style={{ fontSize: '1.6rem' }}>{TERRAIN_ICON[(prov.terrain || 'plains').toLowerCase()] || '🗺️'}</span>
                <div>
                    <div style={{ color: '#e8e8f0', fontWeight: 700 }}>{prov.name}</div>
                    <div style={{ color: '#7878a0', fontSize: '0.72rem' }}>
                        {owner ? (<>{owner.flag || ''} {owner.name}</>) : (fa ? 'بی‌صاحب' : 'Unclaimed')}
                    </div>
                </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem', fontSize: '0.75rem', marginBottom: '0.7rem' }}>
                {[
                    [fa ? 'زمین' : 'Terrain', terrainLabel],
                    [fa ? 'دفاع' : 'Defense', prov.defense_level != null ? `🛡${prov.defense_level}` : (fa ? 'نامشخص' : 'Unknown')],
                    [fa ? 'منابع' : 'Resources', `+${prov.resource_bonus || 0}`],
                    [fa ? 'ارزش' : 'Value', strategicValue(prov)],
                    [fa ? 'پادگان' : 'Garrison',
                        garrison == null ? (fa ? 'نامشخص' : 'Unknown')
                        : garrison > 0 ? `⚔ ${garrison}`
                        : '—'],
                ].map(([k, v]) => (
                    <div key={k} style={{ background: '#0c0e18', borderRadius: '8px', padding: '0.4rem 0.55rem' }}>
                        <div style={{ color: '#4a4a6a', fontSize: '0.6rem', textTransform: 'uppercase' }}>{k}</div>
                        <div style={{ color: '#e8e8f0', fontWeight: 600 }}>{v}</div>
                    </div>
                ))}
            </div>
            {own && armies.length > 0 && (
                <div style={{ fontSize: '0.75rem', marginBottom: '0.7rem' }}>
                    <div style={{ color: '#4a4a6a', fontSize: '0.62rem', textTransform: 'uppercase', marginBottom: '0.3rem' }}>{fa ? 'نیروها' : 'Forces'}</div>
                    {armies.map((a, i) => (
                        <ArmyRow key={i} provinceId={prov.id} army={a} fa={fa} moveArm={moveArm} setMoveArm={setMoveArm} setMoveQty={setMoveQty} />
                    ))}
                </div>
            )}
            {moveArm && moveArm.fromProvinceId === prov.id && (
                <div style={{ fontSize: '0.75rem', background: 'rgba(66,201,176,0.08)', border: '1px solid rgba(66,201,176,0.35)', borderRadius: '8px', padding: '0.55rem 0.65rem', marginBottom: '0.5rem' }}>
                    <div style={{ color: '#7de8cd', marginBottom: '0.4rem' }}>
                        {fa ? `انتقال ${moveArm.unitType}×${moveArm.available} — استان مقصد خودی را بزنید` : `Moving ${moveArm.unitType}×${moveArm.available} — click an owned destination`}
                    </div>
                    <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                        <input type="number" min={1} max={moveArm.available} value={moveQty}
                            onChange={(e) => setMoveQty(e.target.value)}
                            style={{ width: '70px', padding: '0.35rem', background: '#0c0e18', border: '1px solid #1a1c2e', borderRadius: '6px', color: '#e8e8f0' }} />
                        <button onClick={() => setMoveArm(null)} style={{ padding: '0.35rem 0.7rem', background: 'transparent', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '6px', color: '#8a8ab0', cursor: 'pointer', fontSize: '0.72rem' }}>
                            {fa ? 'لغو' : 'Cancel'}
                        </button>
                    </div>
                </div>
            )}
            {owner && (
                <button onClick={() => navigate(`/countries/${owner.id}`)}
                    style={{ width: '100%', padding: '0.6rem', background: 'transparent', border: '1px solid rgba(201,168,76,0.4)', color: '#f0d060', borderRadius: '8px', fontWeight: 700, cursor: 'pointer', fontSize: '0.8rem' }}>
                    {fa ? 'گشودن کشور' : 'Open Nation'}
                </button>
            )}
        </div>
    )
}

function ArmyRow({ provinceId, army, fa, moveArm, setMoveArm, setMoveQty }) {
    const armed = moveArm && moveArm.fromProvinceId === provinceId && moveArm.unitType === (army.top_unit || 'infantry')
    return (
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.35rem 0.5rem', background: armed ? 'rgba(66,201,176,0.1)' : 'rgba(255,255,255,0.02)', border: armed ? '1px solid rgba(66,201,176,0.4)' : '1px solid transparent', borderRadius: '7px', marginBottom: '0.25rem' }}>
            <span style={{ flex: 1 }}>⚔ {army.province_name ? '' : ''}{fa ? 'کل نیرو' : 'All units'} <b style={{ color: '#7de8cd' }}>×{army.total}</b></span>
            <button onClick={() => {
                if (armed) { setMoveArm(null); return }
                // Move the largest unit type by default; the quantity input
                // lets the player dial it down to what they actually want.
                const top = Object.entries(army.units || {}).sort((x, y) => y[1] - x[1])[0]
                const unitType = top ? top[0] : 'infantry'
                const available = top ? top[1] : army.total
                setMoveQty(available)
                setMoveArm({ fromProvinceId: provinceId, unitType, available })
            }} style={{ padding: '0.25rem 0.7rem', borderRadius: '6px', cursor: 'pointer', fontSize: '0.72rem', fontWeight: 700,
                background: armed ? 'rgba(66,201,176,0.2)' : 'transparent',
                border: '1px solid rgba(66,201,176,0.45)', color: '#7de8cd' }}>
                {armed ? (fa ? '✓ آماده' : '✓ Ready') : (fa ? 'حرکت' : 'Move')}
            </button>
        </div>
    )
}

function CountryPanel({ country, fa, navigate }) {
    return (
        <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.75rem' }}>
                <span style={{ fontSize: '2rem' }}>{country.flag || '🏳️'}</span>
                <div>
                    <div style={{ color: '#e8e8f0', fontWeight: 700, fontSize: '1.05rem' }}>
                        {fa ? (COUNTRY_NAMES_FA[country.name] || country.name) : country.name}
                    </div>
                    {country.capital && <div style={{ color: '#7878a0', fontSize: '0.75rem' }}>{fa ? 'پایتخت: ' : 'Capital: '}{country.capital}</div>}
                </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem', fontSize: '0.78rem', marginBottom: '0.75rem' }}>
                {[
                    ['Population', country.population ? country.population.toLocaleString() : '—'],
                    ['GDP', country.gdp ? '$' + country.gdp.toLocaleString() : '—'],
                    ['Treasury', country.treasury ? '$' + Math.round(country.treasury).toLocaleString() : '—'],
                    ['Military', country.military_power ? country.military_power.toLocaleString() : '—'],
                    ['Technology', country.technology_level ?? '—'],
                    ['Provinces', country.province_count ?? '—'],
                ].map(([k, v]) => (
                    <div key={k} style={{ background: '#0c0e18', borderRadius: '8px', padding: '0.45rem 0.6rem' }}>
                        <div style={{ color: '#4a4a6a', fontSize: '0.62rem', textTransform: 'uppercase' }}>{k}</div>
                        <div style={{ color: '#e8e8f0', fontWeight: 600 }}>{v}</div>
                    </div>
                ))}
            </div>
            {country.government_type && (
                <div style={{ color: '#9aa0c0', fontSize: '0.75rem', marginBottom: '0.75rem' }}>
                    {fa ? 'حکومت: ' : 'Government: '}{country.government_type}
                </div>
            )}
            {country._geoOnly ? (
                <div style={{ color: '#7878a0', fontSize: '0.75rem', textAlign: 'center' }}>{fa ? 'این کشور در این دنیا موجود نیست.' : 'Not present in this world.'}</div>
            ) : (
                <button onClick={() => navigate(`/countries/${country.id}`)}
                    style={{ width: '100%', padding: '0.7rem', background: 'linear-gradient(135deg,#d4a843,#b8862f)', color: '#0a0c16', border: 'none', borderRadius: '8px', fontWeight: 700, cursor: 'pointer', fontSize: '0.85rem' }}>
                    {fa ? 'بازی با این کشور ▶' : 'PLAY AS THIS COUNTRY ▶'}
                </button>
            )}
        </div>
    )
}
