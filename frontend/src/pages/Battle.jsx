import { useState, useEffect, useMemo, useCallback } from 'react'
import { useParams, useSearchParams, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import { useMyCountry } from '../hooks/useMyCountry'

const DOMAINS = ['ground', 'air', 'naval']
const DOMAIN_META = {
    ground: { en: 'Ground', fa: 'زمینی', icon: '🪖', color: '#FF5364' },
    air: { en: 'Air', fa: 'هوایی', icon: '✈️', color: '#22D3EE' },
    naval: { en: 'Naval', fa: 'دریایی', icon: '⚓', color: '#3B82F6' },
}
const ORDERS = ['attack', 'defend', 'hold', 'advance', 'retreat', 'blitz', 'raid', 'ambush']
const ORDER_META = {
    attack: { en: 'Attack', fa: 'حمله', icon: '⚔️', color: '#FF5364' },
    defend: { en: 'Defend', fa: 'دفاع', icon: '🛡️', color: '#3B82F6' },
    hold: { en: 'Hold', fa: 'تحکیم', icon: '⛔', color: '#FFB547' },
    advance: { en: 'Advance', fa: 'پیشروی', icon: '➡️', color: '#35D07F' },
    retreat: { en: 'Retreat', fa: 'عقب‌نشینی', icon: '↩️', color: '#AFC4D0' },
    blitz: { en: 'Blitz', fa: 'بلیتس', icon: '⚡', color: '#F4C95D' },
    raid: { en: 'Raid', fa: 'شبیخون', icon: '🗡️', color: '#FF5364' },
    ambush: { en: 'Ambush', fa: 'کمین', icon: '👁️', color: '#A78BFA' },
}
const TERRAIN_META = {
    plains: { en: 'Plains', fa: 'دشت', icon: '🌾', color: '#35D07F' },
    mountain: { en: 'Mountain', fa: 'کوهستان', icon: '⛰️', color: '#718A99' },
    desert: { en: 'Desert', fa: 'بیابان', icon: '🏜️', color: '#FFB547' },
    forest: { en: 'Forest', fa: 'جنگل', icon: '🌲', color: '#35D07F' },
    urban: { en: 'Urban', fa: 'شهری', icon: '🏙️', color: '#3B82F6' },
    hills: { en: 'Hills', fa: 'تپه', icon: '⛰️', color: '#718A99' },
    coastal: { en: 'Coastal', fa: 'ساحلی', icon: '🌊', color: '#22D3EE' },
    island: { en: 'Island', fa: 'جزیره', icon: '🏝️', color: '#3B82F6' },
}
const PHASE_META = {
    deployment: { en: 'Deployment', fa: 'استقرار', color: '#F4C95D' },
    opening: { en: 'Opening Moves', fa: 'گشایش', color: '#22D3EE' },
    main: { en: 'Main Assault', fa: 'حمله اصلی', color: '#FF5364' },
    breakthrough: { en: 'Breakthrough', fa: 'رخنه', color: '#FFB547' },
    resolution: { en: 'Resolution', fa: 'تسویه', color: '#35D07F' },
    cancelled: { en: 'Cancelled', fa: 'لغو شده', color: '#718A99' },
}
const STATUS_META = {
    stable: { en: 'Stable', fa: 'پایدار', color: '#718A99' },
    contested: { en: 'Contested', fa: 'مناقشه', color: '#F4C95D' },
    advancing: { en: 'Advancing', fa: 'پیشروی', color: '#35D07F' },
    retreating: { en: 'Retreating', fa: 'عقب‌نشینی', color: '#FFB547' },
    breakthrough: { en: 'Breakthrough', fa: 'رخنه', color: '#FF5364' },
    encircled: { en: 'Encircled', fa: 'محاصره', color: '#A78BFA' },
    routed: { en: 'Routed', fa: 'شکست', color: '#FF5364' },
    destroyed: { en: 'Destroyed', fa: 'نابود', color: '#FF5364' },
    idle: { en: 'Idle', fa: 'آماده', color: '#35D07F' },
    moving: { en: 'Moving', fa: 'در حال حرکت', color: '#22D3EE' },
    fighting: { en: 'Fighting', fa: 'درگیری', color: '#FF5364' },
}

const FLAG_MAP = {
    'Ottoman Empire': '🏰', 'British Empire': '🇬🇧', 'France': '🇫🇷', 'Germany': '🇩🇪',
    'Russia': '🇷🇺', 'USSR': '☭', 'Italy': '🇮🇹', 'USA': '🇺🇸', 'Japan': '🇯🇵',
    'United Kingdom': '🇬🇧', 'China': '🇨🇳', 'Poland': '🇵🇱', 'Turkey': '🇹🇷',
    'UK': '🇬🇧', 'Iran': '🇮🇷', 'Iraq': '🇮🇶', 'Egypt': '🇪🇬', 'Israel': '🇮🇱',
    'South Korea': '🇰🇷', 'North Korea': '🇰🇵', 'India': '🇮🇳', 'Brazil': '🇧🇷',
}

function Flag({ name, size = 32 }) {
    const emoji = FLAG_MAP[name]
    const code = name?.substring(0, 2)?.toUpperCase() || '??'
    if (emoji) return <div style={{ width: size, height: size, borderRadius: size * 0.22, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: size * 0.55, background: 'rgba(244,201,93,0.06)', border: '1px solid rgba(244,201,93,0.15)' }}>{emoji}</div>
    return <div style={{ width: size, height: size, borderRadius: size * 0.22, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: size * 0.35, fontFamily: "'Cinzel',serif", fontWeight: 900, color: '#F4C95D', background: 'rgba(244,201,93,0.06)', border: '1px solid rgba(244,201,93,0.15)' }}>{code}</div>
}

export default function Battle({ user }) {
    const { id } = useParams()
    const [searchParams] = useSearchParams()
    const navigate = useNavigate()
    const { backTo } = useMyCountry()
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const t = (en, fa) => isFa ? (fa || en) : en

    const [battle, setBattle] = useState(null)
    const [loading, setLoading] = useState(true)
    const [domain, setDomain] = useState('ground')
    const [selectedFront, setSelectedFront] = useState(null)
    const [selectedUnit, setSelectedUnit] = useState(null)
    const [orderMode, setOrderMode] = useState(null)

    const refresh = useCallback(async () => {
        if (!id) return
        try {
            setLoading(true)
            const data = await api.getBattle(id)
            setBattle(data)
            if (data?.fronts?.length && !selectedFront) setSelectedFront(data.fronts[0].id)
        } catch (e) { console.error(e) }
        finally { setLoading(false) }
    }, [id])

    useEffect(() => { refresh() }, [refresh])

    const handleOrder = async (unitId, order) => {
        try { await api.battleSetOrder(id, unitId, order); refresh() } catch (e) { alert(e.message) }
    }
    const handleDeploy = async (unitId, frontId) => {
        try { await api.battleDeploy(id, unitId, frontId); refresh() } catch (e) { alert(e.message) }
    }
    const handleAdvance = async (frontId) => {
        try { await api.battleAdvance(id, frontId); refresh() } catch (e) { alert(e.message) }
    }
    const handleRetreat = async (frontId) => {
        try { await api.battleRetreat(id, frontId); refresh() } catch (e) { alert(e.message) }
    }

    const fronts = useMemo(() => (battle?.fronts || []).filter(f => f.domain === domain), [battle, domain])
    const units = useMemo(() => {
        const all = battle?.units || []
        const deployedFronts = new Set((battle?.fronts || []).map(f => f.id))
        return all.filter(u => u.domain === domain)
    }, [battle, domain])
    const deployedUnits = units.filter(u => u.front_id)
    const reserves = units.filter(u => !u.front_id)
    const currentFront = fronts.find(f => f.id === selectedFront)
    const frontUnits = deployedUnits.filter(u => u.front_id === selectedFront)

    if (loading) return (
        <div className="nc-shell" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 48, marginBottom: 12, animation: 'ncPulse 2s infinite' }}>⚔️</div>
                <div style={{ color: '#AFC4D0', fontFamily: "'Cinzel',serif" }}>{t('Loading Battle...', 'در حال بارگذاری نبرد...')}</div>
            </div>
        </div>
    )
    if (!battle) return (
        <div className="nc-shell" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div className="nc-empty"><div className="nc-empty-icon">⚔️</div>{t('Battle not found', 'نبرد یافت نشد')}</div>
        </div>
    )

    const phase = PHASE_META[battle.phase] || PHASE_META.deployment
    const attackerName = battle.attacker_name || battle.attacker?.name || t('Attacker', 'مهاجم')
    const defenderName = battle.defender_name || battle.defender?.name || t('Defender', 'مدافع')

    return (
        <div className="nc-shell">
            <style>{`
                .bt-top{display:flex;align-items:center;gap:12px;padding:10px 20px;background:rgba(5,10,18,0.9);backdrop-filter:blur(20px);border-bottom:1px solid rgba(255,83,100,0.15);flex-shrink:0}
                .bt-top .bt-back{background:none;border:none;color:#F4C95D;font-size:20px;cursor:pointer;padding:4px 8px;border-radius:6px}
                .bt-top .bt-back:hover{background:rgba(244,201,93,0.1)}
                .bt-top .bt-title{font-family:'Cinzel',serif;font-size:1.15rem;font-weight:700;color:#FF5364;letter-spacing:0.05em}
                .bt-top .bt-phase{margin-left:8px;padding:4px 12px;border-radius:6px;font-size:0.7rem;font-weight:700;background:${phase.color}18;color:${phase.color};border:1px solid ${phase.color}35}
                .bt-top .bt-vs{margin-left:auto;display:flex;align-items:center;gap:10px;font-family:'Cinzel',serif}
                .bt-top .bt-vs .bt-nation{display:flex;align-items:center;gap:6px;font-size:0.85rem;color:#F4F8FB}
                .bt-top .bt-vs .bt-vs-label{font-size:0.75rem;color:#FF5364;font-weight:700}
                .bt-body{display:flex;flex:1;min-height:0}
                .bt-rail{width:60px;background:rgba(5,10,18,0.92);border-right:1px solid rgba(255,83,100,0.08);display:flex;flex-direction:column;align-items:center;padding:8px 0;gap:4px;overflow-y:auto;flex-shrink:0}
                .bt-rail-btn{width:48px;height:48px;background:none;border:none;border-radius:10px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;cursor:pointer;transition:all 0.2s;color:#718A99;font-size:10px}
                .bt-rail-btn:hover{background:rgba(255,83,100,0.08);color:#AFC4D0}
                .bt-rail-btn.active{background:rgba(255,83,100,0.15);color:#FF5364;box-shadow:inset 0 0 0 1px rgba(255,83,100,0.25)}
                .bt-rail-btn span:first-child{font-size:18px}
                .bt-content{flex:1;min-width:0;overflow-y:auto;padding:16px 20px}
                .bt-side{width:260px;background:rgba(5,10,18,0.7);border-left:1px solid rgba(255,83,100,0.08);padding:14px;overflow-y:auto;flex-shrink:0}
                .bt-section{margin-bottom:18px}
                .bt-section-title{font-family:'Cinzel',serif;font-size:0.8rem;color:#FF5364;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:8px;padding-bottom:5px;border-bottom:1px solid rgba(255,83,100,0.12)}
                .bt-card{background:rgba(15,25,35,0.6);border:1px solid rgba(255,83,100,0.1);border-radius:10px;padding:12px;margin-bottom:8px}
                .bt-row{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;background:rgba(15,25,35,0.4);border:1px solid rgba(255,83,100,0.06);margin-bottom:5px;transition:all 0.2s}
                .bt-row:hover{border-color:rgba(255,83,100,0.15);background:rgba(15,25,35,0.6)}
                .bt-row.selected{border-color:rgba(255,83,100,0.35);background:rgba(255,83,100,0.08)}
                .bt-row-icon{font-size:20px;width:32px;text-align:center;flex-shrink:0}
                .bt-row-body{flex:1;min-width:0}
                .bt-row-title{font-size:0.78rem;color:#F4F8FB;font-weight:500}
                .bt-row-desc{font-size:0.65rem;color:#718A99;margin-top:1px}
                .bt-row-value{font-family:'Orbitron',monospace;font-size:0.75rem;text-align:right;flex-shrink:0}
                .bt-row-actions{display:flex;gap:4px;flex-shrink:0}
                .bt-btn{padding:5px 12px;border-radius:7px;font-size:0.7rem;font-weight:600;cursor:pointer;border:1px solid rgba(255,83,100,0.2);background:rgba(255,83,100,0.06);color:#FF5364;transition:all 0.2s}
                .bt-btn:hover{background:rgba(255,83,100,0.15);border-color:rgba(255,83,100,0.35)}
                .bt-btn-primary{background:rgba(53,208,127,0.12);border-color:rgba(53,208,127,0.25);color:#35D07F}
                .bt-btn-primary:hover{background:rgba(53,208,127,0.22)}
                .bt-btn-danger{background:rgba(255,83,100,0.12);border-color:rgba(255,83,100,0.25);color:#FF5364}
                .bt-btn-danger:hover{background:rgba(255,83,100,0.22)}
                .bt-btn-blue{background:rgba(59,130,246,0.12);border-color:rgba(59,130,246,0.25);color:#3B82F6}
                .bt-btn-blue:hover{background:rgba(59,130,246,0.22)}
                .bt-badge{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:5px;font-size:0.62rem;font-weight:600}
                .bt-progress{height:6px;background:rgba(255,255,255,0.06);border-radius:3px;overflow:hidden;margin-top:4px}
                .bt-progress-fill{height:100%;border-radius:3px;transition:width 0.6s}
                .bt-empty{text-align:center;padding:30px 16px;color:#5A7080}
                .bt-empty-icon{font-size:28px;margin-bottom:6px;opacity:0.5}
                .bt-front-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px}
                .bt-front-card{background:rgba(15,25,35,0.6);border:1px solid rgba(255,83,100,0.1);border-radius:10px;padding:12px;cursor:pointer;transition:all 0.2s}
                .bt-front-card:hover{border-color:rgba(255,83,100,0.25)}
                .bt-front-card.selected{border-color:rgba(255,83,100,0.4);background:rgba(255,83,100,0.06)}
                .bt-front-card .bt-front-name{font-size:0.8rem;color:#F4F8FB;font-weight:600}
                .bt-front-card .bt-front-terrain{font-size:0.65rem;color:#718A99;margin-top:2px}
                .bt-front-card .bt-front-status{font-size:0.65rem;font-weight:600;margin-top:4px}
                @media(max-width:900px){.bt-side{display:none}}
                @media(max-width:700px){.bt-rail{flex-direction:row;width:100%;overflow-x:auto;justify-content:center;padding:4px 8px;gap:2px}.bt-rail-btn{width:40px;height:40px;font-size:8px}.bt-rail-btn span:first-child{font-size:16px}.bt-content{padding:10px}.bt-front-grid{grid-template-columns:1fr}}
            `}</style>
            {/* Top HUD */}
            <div className="bt-top">
                <button className="bt-back" onClick={() => navigate(-1)}>←</button>
                <span className="bt-title">⚔ BATTLE COMMAND</span>
                <span className="bt-phase">{phase.icon} {phase.en}</span>
                <div className="bt-vs">
                    <div className="bt-nation"><Flag name={attackerName} size={24} />{attackerName}</div>
                    <div className="bt-vs-label">⚔ VS</div>
                    <div className="bt-nation"><Flag name={defenderName} size={24} />{defenderName}</div>
                </div>
            </div>
            {/* Body */}
            <div className="bt-body">
                {/* Domain Rail */}
                <div className="bt-rail">
                    {DOMAINS.map(d => {
                        const m = DOMAIN_META[d]
                        return (
                            <button key={d} className={`bt-rail-btn${domain === d ? ' active' : ''}`} onClick={() => { setDomain(d); setSelectedFront(null) }} title={m[isFa ? 'fa' : 'en']}>
                                <span>{m.icon}</span><span>{m[isFa ? 'fa' : 'en']}</span>
                            </button>
                        )
                    })}
                </div>
                {/* Content */}
                <div className="bt-content">
                    {/* Fronts Grid */}
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Fronts', 'جبهه‌ها')}</div>
                        {fronts.length === 0 ? (
                            <div className="bt-empty"><div className="bt-empty-icon">🗺️</div>{t('No fronts in this domain', 'جبهه‌ای در این حوزه نیست')}</div>
                        ) : (
                            <div className="bt-front-grid">
                                {fronts.map(f => {
                                    const terrain = TERRAIN_META[f.terrain] || TERRAIN_META.plains
                                    const st = STATUS_META[f.status] || STATUS_META.stable
                                    return (
                                        <div key={f.id} className={`bt-front-card${selectedFront === f.id ? ' selected' : ''}`} onClick={() => setSelectedFront(f.id)}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                                                <span style={{ fontSize: 18 }}>{terrain.icon}</span>
                                                <div className="bt-front-name">{f.name || terrain[isFa ? 'fa' : 'en']}</div>
                                            </div>
                                            <div className="bt-front-terrain">{terrain[isFa ? 'fa' : 'en']} · {t('Units', 'واحدها')}: {(battle?.fronts?.find(ff => ff.id === f.id)?.units?.length) || 0}</div>
                                            <div className="bt-front-status" style={{ color: st.color }}>{st[isFa ? 'fa' : 'en']}</div>
                                        </div>
                                    )
                                })}
                            </div>
                        )}
                    </div>

                    {/* Selected Front Detail */}
                    {currentFront && (
                        <div className="bt-section">
                            <div className="bt-section-title">{t('Front Detail', 'جزئیات جبهه')}</div>
                            <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                                <button className="bt-btn bt-btn-primary" onClick={() => handleAdvance(currentFront.id)}>{t('Advance', 'پیشروی')}</button>
                                <button className="bt-btn bt-btn-danger" onClick={() => handleRetreat(currentFront.id)}>{t('Retreat', 'عقب‌نشینی')}</button>
                            </div>
                            <div className="bt-section-title" style={{ marginTop: 12 }}>{t('Deployed Units', 'واحدهای مستقر')}</div>
                            {frontUnits.length === 0 ? (
                                <div className="bt-empty"><div className="bt-empty-icon">🎖️</div>{t('No units deployed', 'واحدی مستقر نشده')}</div>
                            ) : frontUnits.map(u => {
                                const st = STATUS_META[u.status] || STATUS_META.idle
                                return (
                                    <div key={u.id} className="bt-row">
                                        <div className="bt-row-icon">{u.icon || '🎖️'}</div>
                                        <div className="bt-row-body">
                                            <div className="bt-row-title">{u.name || u.unit_type}</div>
                                            <div className="bt-row-desc">{t('Strength', 'قدرت')}: {u.strength || u.quantity || 0} · {u.current_order || 'idle'}</div>
                                        </div>
                                        <div className="bt-badge" style={{ background: `${st.color}18`, color: st.color, border: `1px solid ${st.color}35` }}>{st[isFa ? 'fa' : 'en']}</div>
                                    </div>
                                )
                            })}
                        </div>
                    )}

                    {/* Reserves */}
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Reserves', 'نیروهای ذخیره')}</div>
                        {reserves.length === 0 ? (
                            <div className="bt-empty"><div className="bt-empty-icon">🎖️</div>{t('All units deployed', 'همه واحدها مستقر شده‌اند')}</div>
                        ) : reserves.map(u => (
                            <div key={u.id} className="bt-row">
                                <div className="bt-row-icon">{u.icon || '🎖️'}</div>
                                <div className="bt-row-body">
                                    <div className="bt-row-title">{u.name || u.unit_type}</div>
                                    <div className="bt-row-desc">{t('Strength', 'قدرت')}: {u.strength || u.quantity || 0}</div>
                                </div>
                                <div className="bt-row-actions">
                                    {fronts.map(f => (
                                        <button key={f.id} className="bt-btn bt-btn-primary" onClick={() => handleDeploy(u.id, f.id)} title={t('Deploy to', 'استقرار در') + ' ' + (f.name || f.terrain)}>
                                            →{f.name || f.terrain}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Orders */}
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Orders', 'دستورات')}</div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                            {ORDERS.map(o => {
                                const m = ORDER_META[o]
                                return (
                                    <button key={o} className="bt-btn" style={{ borderColor: `${m.color}35`, color: m.color, background: `${m.color}0A` }} onClick={() => {
                                        if (selectedUnit) handleOrder(selectedUnit, o)
                                    }} title={m[isFa ? 'fa' : 'en']}>
                                        {m.icon} {m[isFa ? 'fa' : 'en']}
                                    </button>
                                )
                            })}
                        </div>
                        {!selectedUnit && (
                            <div style={{ marginTop: 6, fontSize: '0.65rem', color: '#5A7080' }}>{t('Select a unit to assign orders', 'واحدی را انتخاب کنید تا دستور دهید')}</div>
                        )}
                    </div>
                </div>
                {/* Right Side Panel */}
                <div className="bt-side">
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Battle Info', 'اطلاعات نبرد')}</div>
                        {[
                            { label: t('Phase', 'فاز'), val: phase[isFa ? 'fa' : 'en'], color: phase.color },
                            { label: t('Domain', 'حوزه'), val: DOMAIN_META[domain][isFa ? 'fa' : 'en'], color: DOMAIN_META[domain].color },
                            { label: t('Turn', 'نوبت'), val: battle.current_turn || 0, color: '#F4C95D' },
                            { label: t('Total Units', 'کل واحدها'), val: (battle?.units || []).length, color: '#22D3EE' },
                        ].map((s, i) => (
                            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '5px 0', borderBottom: '1px solid rgba(255,83,100,0.06)' }}>
                                <span style={{ fontSize: '0.68rem', color: '#718A99' }}>{s.label}</span>
                                <span style={{ fontFamily: "'Orbitron',monospace", fontSize: '0.7rem', color: s.color, fontWeight: 600 }}>{s.val}</span>
                            </div>
                        ))}
                    </div>
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Nations', 'ملت‌ها')}</div>
                        {[
                            { name: attackerName, role: t('Attacker', 'مهاجم'), color: '#FF5364' },
                            { name: defenderName, role: t('Defender', 'مدافع'), color: '#3B82F6' },
                        ].map((n, i) => (
                            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0', borderBottom: '1px solid rgba(255,83,100,0.06)', cursor: 'pointer' }} onClick={() => navigate(`/countries/${battle[`attacker${i === 0 ? '' : '_id'}`] || battle[`defender${i === 0 ? '' : '_id'}`]}`)}>
                                <Flag name={n.name} size={28} />
                                <div>
                                    <div style={{ fontSize: '0.75rem', color: '#F4F8FB', fontWeight: 500 }}>{n.name}</div>
                                    <div style={{ fontSize: '0.6rem', color: n.color }}>{n.role}</div>
                                </div>
                            </div>
                        ))}
                    </div>
                    {battle.terrain && (
                        <div className="bt-section">
                            <div className="bt-section-title">{t('Terrain', 'زمین')}</div>
                            <div style={{ textAlign: 'center', padding: 12 }}>
                                <div style={{ fontSize: 32 }}>{(TERRAIN_META[battle.terrain] || TERRAIN_META.plains).icon}</div>
                                <div style={{ fontSize: '0.8rem', color: '#F4F8FB', marginTop: 6 }}>{(TERRAIN_META[battle.terrain] || TERRAIN_META.plains)[isFa ? 'fa' : 'en']}</div>
                            </div>
                        </div>
                    )}
                    <div className="bt-section">
                        <div className="bt-section-title">{t('Actions', 'عملیات')}</div>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                            <button className="bt-btn bt-btn-primary" onClick={refresh}>{t('Refresh', 'بروزرسانی')}</button>
                            <button className="bt-btn" onClick={() => navigate(backTo)}>{t('Military Command', 'فرماندهی نظامی')}</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
