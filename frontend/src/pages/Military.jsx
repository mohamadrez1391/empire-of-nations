import { useState, useEffect, useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

const UNIT_TYPES = [
    { id: 'infantry', icon: '🎖️', name: 'Infantry', nameFa: 'پیاده‌نظام', cat: 'ground' },
    { id: 'armor', icon: '🛡️', name: 'Armor', nameFa: 'زرهی', cat: 'ground' },
    { id: 'artillery', icon: '💣', name: 'Artillery', nameFa: 'توپخانه', cat: 'ground' },
    { id: 'air_force', icon: '✈️', name: 'Air Force', nameFa: 'نیروی هوایی', cat: 'air' },
    { id: 'navy', icon: '⚓', name: 'Navy', nameFa: 'نیروی دریایی', cat: 'naval' },
    { id: 'drones', icon: '🤖', name: 'Drones', nameFa: 'پهپاد', cat: 'air' },
    { id: 'missiles', icon: '🚀', name: 'Missiles', nameFa: 'موشک', cat: 'strategic' },
    { id: 'cyber', icon: '💻', name: 'Cyber', nameFa: 'سایبری', cat: 'strategic' },
]

const EQUIP_CATEGORIES = [
    { id: 'infantry', icon: '🎖️', label: 'Infantry' },
    { id: 'armor', icon: '🛡️', label: 'Armor' },
    { id: 'artillery', icon: '💣', label: 'Artillery' },
    { id: 'air_force', icon: '✈️', label: 'Air' },
    { id: 'navy', icon: '⚓', label: 'Naval' },
    { id: 'drones', icon: '🤖', label: 'Drones' },
    { id: 'missiles', icon: '🚀', label: 'Missiles' },
    { id: 'cyber', icon: '💻', label: 'Cyber' },
    { id: 'special', icon: '⚡', label: 'Special' },
]

export default function Military({ user }) {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()

    const [country, setCountry] = useState(null)
    const [units, setUnits] = useState([])
    const [inventory, setInventory] = useState([])
    const [catalog, setCatalog] = useState([])
    const [forces, setForces] = useState(null)
    const [commanders, setCommanders] = useState([])
    const [loading, setLoading] = useState(true)
    const [activeTab, setActiveTab] = useState('overview')
    const [recruitType, setRecruitType] = useState('infantry')
    const [recruitQty, setRecruitQty] = useState(10)
    const [selectedEquip, setSelectedEquip] = useState(null)
    const [buyQty, setBuyQty] = useState(1)

    useEffect(() => {
        api.getCountries(`owner_id=${user.id}`)
            .then(res => {
                const list = Array.isArray(res) ? res : (res.items || [])
                if (list.length > 0) {
                    const c = list[0]
                    setCountry(c)
                    return Promise.all([
                        api.getCountryUnits(c.id).catch(() => []),
                        api.getCountryInventory(c.id).catch(() => []),
                        api.getEquipmentCatalog().catch(() => []),
                        api.getCountryForces(c.id).catch(() => null),
                        api.getCommanders(c.id).catch(() => []),
                    ]).then(([u, inv, cat, f, cmd]) => {
                        setUnits(Array.isArray(u) ? u : (u.items || []))
                        setInventory(Array.isArray(inv) ? inv : (inv.items || []))
                        setCatalog(Array.isArray(cat) ? cat : (cat.items || []))
                        setForces(f)
                        setCommanders(Array.isArray(cmd) ? cmd : (cmd.items || []))
                    })
                }
            })
            .catch(() => {})
            .finally(() => setLoading(false))
    }, [user.id])

    const handleRecruit = async () => {
        if (!country) return
        try {
            await api.recruit(country.id, recruitType, recruitQty)
            const u = await api.getCountryUnits(country.id)
            setUnits(Array.isArray(u) ? u : (u.items || []))
            const c = await api.getCountry(country.id)
            setCountry(c)
        } catch (e) {
            alert(e.message || 'Recruit failed')
        }
    }

    const handleBuy = async (equip) => {
        if (!country) return
        try {
            await api.buyEquipment(country.id, equip.id)
            const inv = await api.getCountryInventory(country.id)
            setInventory(Array.isArray(inv) ? inv : (inv.items || []))
            const c = await api.getCountry(country.id)
            setCountry(c)
        } catch (e) {
            alert(e.message || 'Purchase failed')
        }
    }

    if (loading) return <div className="nc-shell"><div className="nc-empty"><div className="spinner" /></div></div>
    if (!country) return <div className="nc-shell"><div className="nc-empty"><span className="nc-empty-icon">⚔️</span><span>{isFa ? 'کشوری ندارید' : 'No nation under command'}</span></div></div>

    const totalPower = country.military_power || 0
    const totalUnits = units.reduce((s, u) => s + (u.quantity || 0), 0)
    const unitMap = {}
    units.forEach(u => { unitMap[u.unit_type || u.name] = u.quantity || 0 })

    const groundTotal = (unitMap.infantry || 0) + (unitMap.armor || 0) + (unitMap.artillery || 0)
    const airTotal = (unitMap.air_force || 0) + (unitMap.drones || 0)
    const navalTotal = unitMap.navy || 0
    const strategicTotal = (unitMap.missiles || 0) + (unitMap.cyber || 0)

    return (
        <div className="nc-shell" style={{ display: 'flex', flexDirection: 'column', background: 'radial-gradient(1200px 500px at 50% -8%, rgba(255,83,100,0.08) 0%, transparent 60%), linear-gradient(180deg, #18242e 0%, var(--nc-bg) 34%, #141b21 70%, #161817 100%)' }}>
            {/* ═══ TOP HUD ═══ */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '0.6rem 1.2rem', background: 'var(--nc-glass)', borderBottom: '1px solid var(--nc-border)', flexShrink: 0 }}>
                <button className="nc-btn nc-btn-ghost" onClick={() => navigate('/dashboard')} style={{ fontSize: '1.1rem' }}>←</button>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.4rem' }}>⚔️</span>
                    <span style={{ fontFamily: 'var(--font-game)', fontSize: '1.1rem', fontWeight: 800, color: 'var(--nc-danger)', letterSpacing: '0.06em' }}>
                        {isFa ? 'فرماندهی نظامی' : 'MILITARY COMMAND'}
                    </span>
                </div>
                <div style={{ flex: 1 }} />
                <div style={{ display: 'flex', alignItems: 'center', gap: '1.2rem' }}>
                    <div className="nc-res"><span className="nc-res-icon">⚔️</span><div className="nc-res-data"><span className="nc-res-val">{fmtCompact(totalPower)}</span><span className="nc-res-rate up">POWER</span></div></div>
                    <div className="nc-res"><span className="nc-res-icon">🎖️</span><div className="nc-res-data"><span className="nc-res-val">{fmtCompact(totalUnits)}</span><span className="nc-res-rate up">UNITS</span></div></div>
                    <div className="nc-res"><span className="nc-res-icon">💰</span><div className="nc-res-data"><span className="nc-res-val">{fmtMoney(country.treasury || 0)}</span><span className="nc-res-rate up">TREASURY</span></div></div>
                </div>
                <div className="nc-badge red">{country.name}</div>
            </div>

            {/* ═══ MAIN CONTENT ═══ */}
            <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
                {/* Left Rail */}
                <nav className="nc-rail" style={{ margin: '0.6rem 0 0.6rem 0.6rem', height: 'auto' }}>
                    {[
                        { id: 'overview', icon: '📊', label: isFa ? 'نمای کلی' : 'Overview' },
                        { id: 'forces', icon: '🎖️', label: isFa ? 'نیروها' : 'Forces' },
                        { id: 'recruit', icon: '📢', label: isFa ? '使用' : 'Recruit' },
                        { id: 'equipment', icon: '🔧', label: isFa ? 'تجهیزات' : 'Equipment' },
                        { id: 'commanders', icon: '⭐', label: isFa ? 'فرماندهان' : 'Commanders' },
                        { id: 'shop', icon: '🛒', label: isFa ? 'فروشگاه' : 'Shop' },
                    ].map(item => (
                        <button key={item.id} className={`nc-rail-btn ${activeTab === item.id ? 'active' : ''}`} onClick={() => setActiveTab(item.id)} title={item.label}>
                            <span className="nc-rail-icon">{item.icon}</span>
                            <span className="nc-rail-label">{item.label}</span>
                        </button>
                    ))}
                </nav>

                {/* Center Content */}
                <div style={{ flex: 1, overflow: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }} className="nc-scroll">
                    {/* ═══ OVERVIEW TAB ═══ */}
                    {activeTab === 'overview' && (
                        <>
                            {/* Force Composition */}
                            <div className="nc-panel">
                                <div className="nc-panel-header" style={{ color: 'var(--nc-danger)' }}>
                                    <span>⚔️</span> {isFa ? 'ترکیب نیروها' : 'FORCE COMPOSITION'}
                                </div>
                                <div className="nc-panel-body">
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem' }}>
                                        {[
                                            { label: isFa ? 'زمینی' : 'GROUND', val: groundTotal, total: totalUnits, icon: '🛡️', color: 'var(--nc-gold)' },
                                            { label: isFa ? 'هوایی' : 'AIR', val: airTotal, total: totalUnits, icon: '✈️', color: 'var(--nc-cyan)' },
                                            { label: isFa ? 'دریایی' : 'NAVAL', val: navalTotal, total: totalUnits, icon: '⚓', color: 'var(--nc-blue)' },
                                            { label: isFa ? 'راهبردی' : 'STRATEGIC', val: strategicTotal, total: totalUnits, icon: '🚀', color: 'var(--nc-purple)' },
                                        ].map((f, i) => (
                                            <div key={i} style={{ textAlign: 'center', padding: '1rem', background: 'rgba(255,255,255,0.02)', borderRadius: '10px', border: `1px solid ${f.color}22` }}>
                                                <div style={{ fontSize: '2rem', marginBottom: '0.3rem' }}>{f.icon}</div>
                                                <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.4rem', fontWeight: 700, color: f.color }}>{fmtCompact(f.val)}</div>
                                                <div style={{ fontSize: '0.65rem', color: 'var(--nc-text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>{f.label}</div>
                                                <div className="nc-progress" style={{ marginTop: '0.5rem' }}>
                                                    <div className="nc-progress-fill gold" style={{ width: `${f.total > 0 ? (f.val / f.total * 100) : 0}%` }} />
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            </div>

                            {/* Unit Breakdown */}
                            <div className="nc-panel">
                                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                                    <span>🎖️</span> {isFa ? 'واحدها' : 'UNIT ROSTER'}
                                </div>
                                <div className="nc-panel-body nc-scroll" style={{ maxHeight: '300px' }}>
                                    {UNIT_TYPES.map(ut => {
                                        const count = unitMap[ut.id] || 0
                                        return (
                                            <div key={ut.id} className="nc-row">
                                                <div className="nc-row-icon" style={{ background: 'rgba(244,201,93,0.08)', fontSize: '1.2rem' }}>{ut.icon}</div>
                                                <div className="nc-row-body">
                                                    <div className="nc-row-title">{isFa ? ut.nameFa : ut.name}</div>
                                                    <div className="nc-row-desc">{ut.cat}</div>
                                                </div>
                                                <div className="nc-row-value">{fmtCompact(count)}</div>
                                                <div className="nc-progress" style={{ width: '80px' }}>
                                                    <div className="nc-progress-fill gold" style={{ width: `${totalUnits > 0 ? (count / totalUnits * 100) : 0}%` }} />
                                                </div>
                                            </div>
                                        )
                                    })}
                                </div>
                            </div>
                        </>
                    )}

                    {/* ═══ FORCES TAB ═══ */}
                    {activeTab === 'forces' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                                <span>🛡️</span> {isFa ? 'نیروهای نظامی' : 'ACTIVE FORCES'}
                            </div>
                            <div className="nc-panel-body">
                                {forces && forces.units ? (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '0.8rem' }}>
                                        {Object.entries(forces.units).map(([type, qty]) => (
                                            <div key={type} className="nc-panel" style={{ padding: '1rem', textAlign: 'center' }}>
                                                <div style={{ fontSize: '1.8rem', marginBottom: '0.3rem' }}>{UNIT_TYPES.find(u => u.id === type)?.icon || '⚔️'}</div>
                                                <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.2rem', fontWeight: 700 }}>{fmtCompact(qty)}</div>
                                                <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)', textTransform: 'uppercase' }}>{type}</div>
                                            </div>
                                        ))}
                                    </div>
                                ) : (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">🛡️</span>
                                        <span>{isFa ? 'نیروی فعالی وجود ندارد' : 'No active forces deployed'}</span>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ RECRUIT TAB ═══ */}
                    {activeTab === 'recruit' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-success)' }}>
                                <span>📢</span> {isFa ? 'سربازگیری' : 'RECRUITMENT CENTER'}
                            </div>
                            <div className="nc-panel-body">
                                <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
                                    {UNIT_TYPES.map(ut => (
                                        <button key={ut.id} className={`nc-btn ${recruitType === ut.id ? 'nc-btn-primary' : ''}`} onClick={() => setRecruitType(ut.id)}>
                                            {ut.icon} {isFa ? ut.nameFa : ut.name}
                                        </button>
                                    ))}
                                </div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
                                    <div>
                                        <label style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)', display: 'block', marginBottom: '0.3rem' }}>{isFa ? 'تعداد' : 'Quantity'}</label>
                                        <input type="number" value={recruitQty} onChange={e => setRecruitQty(Math.max(1, parseInt(e.target.value) || 1))} style={{ width: '100px', padding: '0.5rem', background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)', fontSize: '0.9rem' }} />
                                    </div>
                                    <button className="nc-btn nc-btn-primary nc-btn-lg" onClick={handleRecruit}>
                                        📢 {isFa ? 'استخدام' : 'RECRUIT'} {recruitQty}x {UNIT_TYPES.find(u => u.id === recruitType)?.icon}
                                    </button>
                                </div>
                                <div className="nc-divider" />
                                <div style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)' }}>
                                    {isFa ? 'واحدهای فعلی:' : 'Current forces:'} <strong style={{ color: 'var(--nc-text)' }}>{fmtCompact(totalUnits)}</strong> | {isFa ? 'قدرت نظامی:' : 'Military power:'} <strong style={{ color: 'var(--nc-gold)' }}>{fmtCompact(totalPower)}</strong>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* ═══ EQUIPMENT TAB ═══ */}
                    {activeTab === 'equipment' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-warning)' }}>
                                <span>🔧</span> {isFa ? 'تجهیزات نظامی' : 'EQUIPMENT INVENTORY'}
                            </div>
                            <div className="nc-panel-body nc-scroll" style={{ maxHeight: '400px' }}>
                                {inventory.length === 0 ? (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">🔧</span>
                                        <span>{isFa ? 'تجهیزاتی ندارید' : 'No equipment in inventory'}</span>
                                    </div>
                                ) : (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '0.6rem' }}>
                                        {inventory.map((item, i) => (
                                            <div key={i} className="nc-panel" style={{ padding: '0.8rem', textAlign: 'center' }}>
                                                <div style={{ fontSize: '1.5rem', marginBottom: '0.2rem' }}>{EQUIP_CATEGORIES.find(c => c.id === item.category)?.icon || '🔧'}</div>
                                                <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>{item.name || item.equipment_name}</div>
                                                <div style={{ fontFamily: 'var(--font-display)', fontSize: '1rem', color: 'var(--nc-gold)' }}>×{item.quantity || item.count || 1}</div>
                                                <div className="nc-badge gold" style={{ marginTop: '0.3rem' }}>{item.category}</div>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ COMMANDERS TAB ═══ */}
                    {activeTab === 'commanders' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-purple)' }}>
                                <span>⭐</span> {isFa ? 'فرماندهان' : 'COMMANDERS'}
                            </div>
                            <div className="nc-panel-body">
                                {commanders.length === 0 ? (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">⭐</span>
                                        <span>{isFa ? 'فرمانده‌ای ندارید' : 'No commanders assigned'}</span>
                                    </div>
                                ) : (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '0.8rem' }}>
                                        {commanders.map((cmd, i) => (
                                            <div key={i} className="nc-panel" style={{ padding: '1rem', display: 'flex', gap: '0.8rem', alignItems: 'center' }}>
                                                <div className="nc-insignia gold">⭐</div>
                                                <div>
                                                    <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>{cmd.name}</div>
                                                    <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)' }}>{cmd.rank || 'Commander'}</div>
                                                    {cmd.specialty && <div className="nc-badge purple" style={{ marginTop: '0.2rem' }}>{cmd.specialty}</div>}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ SHOP TAB ═══ */}
                    {activeTab === 'shop' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                                <span>🛒</span> {isFa ? 'فروشگاه نظامی' : 'MILITARY PROCUREMENT'}
                            </div>
                            <div className="nc-panel-body nc-scroll" style={{ maxHeight: '400px' }}>
                                {catalog.length === 0 ? (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">🛒</span>
                                        <span>{isFa ? 'کاتالوگ خالی' : 'Equipment catalog is empty'}</span>
                                    </div>
                                ) : (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '0.8rem' }}>
                                        {catalog.map((equip, i) => (
                                            <div key={i} className="nc-panel" style={{ padding: '1rem' }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.6rem' }}>
                                                    <div className="nc-insignia">{EQUIP_CATEGORIES.find(c => c.id === equip.category)?.icon || '🔧'}</div>
                                                    <div>
                                                        <div style={{ fontWeight: 700, fontSize: '0.85rem' }}>{equip.name}</div>
                                                        <div className="nc-badge gold">{equip.category}</div>
                                                    </div>
                                                </div>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--nc-text-muted)', marginBottom: '0.5rem' }}>
                                                    <span>⚔️ {equip.power || 0} PWR</span>
                                                    <span>💰 {fmtMoney(equip.cost || 0)}</span>
                                                </div>
                                                {equip.description && <div style={{ fontSize: '0.68rem', color: 'var(--nc-text-muted)', marginBottom: '0.5rem' }}>{equip.description}</div>}
                                                <button className="nc-btn nc-btn-primary" style={{ width: '100%' }} onClick={() => handleBuy(equip)}>
                                                    🛒 {isFa ? 'خرید' : 'BUY'} — {fmtMoney(equip.cost || 0)}
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </div>

                {/* Right Inspector */}
                <div style={{ width: '260px', flexShrink: 0, padding: '0.6rem 0.6rem 0.6rem 0', overflow: 'auto' }} className="nc-scroll">
                    <div className="nc-panel" style={{ marginBottom: '0.6rem' }}>
                        <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                            <span>🏰</span> {country.name}
                        </div>
                        <div className="nc-panel-body">
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'قدرت' : 'Power'}</span><span className="nc-stat-val" style={{ color: 'var(--nc-danger)' }}>{fmtCompact(totalPower)}</span></div>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'واحدها' : 'Units'}</span><span className="nc-stat-val">{fmtCompact(totalUnits)}</span></div>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'خزانه' : 'Treasury'}</span><span className="nc-stat-val" style={{ color: 'var(--nc-gold)' }}>{fmtMoney(country.treasury || 0)}</span></div>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'نیرو' : 'Manpower'}</span><span className="nc-stat-val">{fmtCompact(country.manpower || 0)}</span></div>
                            </div>
                        </div>
                    </div>

                    <div className="nc-panel">
                        <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)', fontSize: '0.75rem' }}>
                            <span>📋</span> {isFa ? 'دسترسی سریع' : 'QUICK ACTIONS'}
                        </div>
                        <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                            <button className="nc-btn" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => navigate(`/countries/${country.id}`)}>🏰 {isFa ? 'جزئیات کشور' : 'Country Detail'}</button>
                            <button className="nc-btn" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => navigate('/market')}>🛒 {isFa ? 'بازار' : 'Market'}</button>
                            <button className="nc-btn" style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => navigate('/map')}>🗺️ {isFa ? 'نقشه' : 'World Map'}</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
