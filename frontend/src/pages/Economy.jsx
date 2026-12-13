import { useState, useEffect, useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

const BUILDING_KINDS = [
    { kind: 'factory', icon: '🏭', label: 'Factory', desc: 'Produces goods and boosts income', cost: 5000 },
    { kind: 'power_plant', icon: '⚡', label: 'Power Plant', desc: 'Powers infrastructure, increases capacity', cost: 8000 },
    { kind: 'refinery', icon: '🛢️', label: 'Refinery', desc: 'Processes oil for fuel and revenue', cost: 12000 },
    { kind: 'military_base', icon: '🏰', label: 'Military Base', desc: 'Enables advanced troop recruitment', cost: 15000 },
]

const RAIL_TABS = [
    { id: 'overview', icon: '📊', label: 'Overview' },
    { id: 'buildings', icon: '🏛️', label: 'Buildings' },
    { id: 'infrastructure', icon: '🔧', label: 'Infra' },
    { id: 'tax', icon: '💰', label: 'Tax' },
    { id: 'production', icon: '⚙️', label: 'Production' },
]

export default function Economy({ user }) {
    const { t, i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()

    const [loading, setLoading] = useState(true)
    const [countries, setCountries] = useState([])
    const [selectedCountry, setSelectedCountry] = useState(null)
    const [countryData, setCountryData] = useState(null)
    const [buildings, setBuildings] = useState([])
    const [infraCatalog, setInfraCatalog] = useState([])
    const [countryInfra, setCountryInfra] = useState([])
    const [activeTab, setActiveTab] = useState('overview')
    const [building, setBuilding] = useState(false)
    const [buildingInfra, setBuildingInfra] = useState(null)
    const [upgradingInfra, setUpgradingInfra] = useState(null)
    const [taxRate, setTaxRate] = useState('')
    const [settingTax, setSettingTax] = useState(false)
    const [toast, setToast] = useState(null)

    const showToast = useCallback((msg, type = 'success') => {
        setToast({ msg, type })
        setTimeout(() => setToast(null), 3000)
    }, [])

    useEffect(() => {
        api.getCountries(`owner_id=${user.id}`)
            .then(res => {
                const list = Array.isArray(res) ? res : (res.items || [])
                setCountries(list)
                if (list.length > 0) setSelectedCountry(list[0])
            })
            .catch(() => {})
            .finally(() => setLoading(false))
    }, [user.id])

    useEffect(() => {
        if (!selectedCountry) return
        const id = selectedCountry.id
        Promise.all([
            api.getCountry(id),
            api.getCountryBuildings(id),
            api.getInfraCatalog(),
            api.getCountryInfra(id),
        ]).then(([c, b, catalog, infra]) => {
            setCountryData(c)
            setBuildings(Array.isArray(b) ? b : (b.items || []))
            setInfraCatalog(Array.isArray(catalog) ? catalog : (catalog.items || []))
            setCountryInfra(Array.isArray(infra) ? infra : (infra.items || []))
            if (c && c.tax_rate !== undefined) setTaxRate(String(c.tax_rate))
        }).catch(() => {})
    }, [selectedCountry])

    const handleBuild = async (kind) => {
        if (!selectedCountry || building) return
        setBuilding(true)
        try {
            await api.build(selectedCountry.id, kind)
            const [c, b] = await Promise.all([
                api.getCountry(selectedCountry.id),
                api.getCountryBuildings(selectedCountry.id),
            ])
            setCountryData(c)
            setBuildings(Array.isArray(b) ? b : (b.items || []))
            showToast(`🏗️ ${kind.replace('_', ' ')} constructed!`)
        } catch (err) {
            showToast(err.message || 'Construction failed', 'error')
        } finally {
            setBuilding(false)
        }
    }

    const handleBuildInfra = async (kind) => {
        if (!selectedCountry || buildingInfra) return
        setBuildingInfra(kind)
        try {
            await api.buildInfra(selectedCountry.id, kind)
            const [c, infra] = await Promise.all([
                api.getCountry(selectedCountry.id),
                api.getCountryInfra(selectedCountry.id),
            ])
            setCountryData(c)
            setCountryInfra(Array.isArray(infra) ? infra : (infra.items || []))
            showToast(`🔧 ${kind} infrastructure built!`)
        } catch (err) {
            showToast(err.message || 'Build failed', 'error')
        } finally {
            setBuildingInfra(null)
        }
    }

    const handleUpgradeInfra = async (infraId) => {
        if (!selectedCountry || upgradingInfra) return
        setUpgradingInfra(infraId)
        try {
            await api.upgradeInfra(selectedCountry.id, infraId)
            const [c, infra] = await Promise.all([
                api.getCountry(selectedCountry.id),
                api.getCountryInfra(selectedCountry.id),
            ])
            setCountryData(c)
            setCountryInfra(Array.isArray(infra) ? infra : (infra.items || []))
            showToast('⬆️ Infrastructure upgraded!')
        } catch (err) {
            showToast(err.message || 'Upgrade failed', 'error')
        } finally {
            setUpgradingInfra(null)
        }
    }

    const handleSetTax = async () => {
        if (!selectedCountry || settingTax) return
        const rate = parseFloat(taxRate)
        if (isNaN(rate) || rate < 0 || rate > 100) {
            showToast('Tax rate must be 0-100', 'error')
            return
        }
        setSettingTax(true)
        try {
            const res = await api.setTax(selectedCountry.id, rate)
            const c = await api.getCountry(selectedCountry.id)
            setCountryData(c)
            showToast(`💰 Tax set to ${rate}%`)
        } catch (err) {
            showToast(err.message || 'Tax update failed', 'error')
        } finally {
            setSettingTax(false)
        }
    }

    if (loading) return <div className="loading-screen"><div className="spinner" /></div>

    const c = countryData || {}
    const treasury = c.treasury || 0
    const income = c.income || 0
    const population = c.population || 0
    const approval = c.approval || 78
    const militaryPower = c.military_power || 0
    const currentTaxRate = c.tax_rate ?? 10

    const buildingCounts = {}
    buildings.forEach(b => {
        const k = b.kind || b.type || 'unknown'
        buildingCounts[k] = (buildingCounts[k] || 0) + 1
    })

    const infraByKind = {}
    countryInfra.forEach(i => {
        const k = i.kind || i.type || 'unknown'
        if (!infraByKind[k]) infraByKind[k] = []
        infraByKind[k].push(i)
    })

    const canAfford = (cost) => treasury >= cost

    return (
        <div className="nc-shell" style={{ display: 'flex', flexDirection: 'column' }}>
            {toast && (
                <div className="nc-toast" style={{ borderColor: toast.type === 'error' ? 'rgba(255,83,100,0.5)' : undefined, color: toast.type === 'error' ? 'var(--nc-danger)' : undefined }}>
                    {toast.msg}
                </div>
            )}

            {/* ═══ TOP HUD BAR ═══ */}
            <div style={{
                display: 'flex', alignItems: 'center', gap: '1rem',
                padding: '0.5rem 1rem',
                background: 'linear-gradient(180deg, #0e1219 0%, #0a0d14 100%)',
                borderBottom: '1px solid rgba(244,201,93,0.15)',
                flexShrink: 0, zIndex: 100,
                boxShadow: '0 2px 16px rgba(0,0,0,0.5)',
            }}>
                <button
                    className="nc-btn nc-btn-ghost"
                    onClick={() => navigate(-1)}
                    style={{ minWidth: 'auto', padding: '0.3rem 0.6rem', fontSize: '0.8rem' }}
                >
                    ← {isFa ? 'بازگشت' : 'BACK'}
                </button>

                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.3rem' }}>📊</span>
                    <span style={{
                        fontFamily: 'var(--font-game)', fontWeight: 800, fontSize: '0.9rem',
                        color: 'var(--nc-gold)', letterSpacing: '0.1em',
                    }}>
                        {isFa ? 'مرکز فرمان اقتصادی' : 'ECONOMIC COMMAND'}
                    </span>
                </div>

                <div style={{ marginLeft: 'auto', display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
                    <div className="nc-res">
                        <span className="nc-res-icon">💰</span>
                        <div className="nc-res-data">
                            <span className="nc-res-val">{fmtMoney(treasury)}</span>
                            <span className="nc-res-rate up">+{fmtMoney(income)}/t</span>
                        </div>
                    </div>
                    <div className="nc-res">
                        <span className="nc-res-icon">🌾</span>
                        <div className="nc-res-data">
                            <span className="nc-res-val">{fmtCompact(population)}</span>
                            <span className="nc-res-rate up">+{fmtCompact(Math.floor(population * 0.002))}/t</span>
                        </div>
                    </div>
                    <div className="nc-res">
                        <span className="nc-res-icon">⚔️</span>
                        <div className="nc-res-data">
                            <span className="nc-res-val">{fmtCompact(militaryPower)}</span>
                        </div>
                    </div>
                </div>

                {selectedCountry && (
                    <div style={{
                        display: 'flex', alignItems: 'center', gap: '0.4rem',
                        padding: '0.25rem 0.6rem', borderRadius: '8px',
                        background: 'rgba(244,201,93,0.08)', border: '1px solid rgba(244,201,93,0.2)',
                    }}>
                        <span style={{ fontSize: '0.9rem' }}>🏴</span>
                        <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--nc-gold)' }}>
                            {selectedCountry.name}
                        </span>
                    </div>
                )}
            </div>

            {/* ═══ MAIN LAYOUT ═══ */}
            <div style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
                {/* ── LEFT RAIL ── */}
                <nav className="nc-rail" style={{ margin: '0.5rem 0 0.5rem 0.5rem' }}>
                    {RAIL_TABS.map(tab => (
                        <button
                            key={tab.id}
                            className={`nc-rail-btn ${activeTab === tab.id ? 'active' : ''}`}
                            onClick={() => setActiveTab(tab.id)}
                            title={tab.label}
                        >
                            <span className="nc-rail-icon">{tab.icon}</span>
                            <span className="nc-rail-label">{tab.label}</span>
                        </button>
                    ))}
                </nav>

                {/* ── CENTER CONTENT ── */}
                <div className="nc-scroll" style={{ flex: 1, padding: '0.8rem', overflowY: 'auto' }}>
                    {activeTab === 'overview' && (
                        <OverviewTab
                            country={c}
                            buildings={buildings}
                            buildingCounts={buildingCounts}
                            countryInfra={countryInfra}
                            isFa={isFa}
                        />
                    )}
                    {activeTab === 'buildings' && (
                        <BuildingsTab
                            buildings={buildings}
                            buildingCounts={buildingCounts}
                            treasury={treasury}
                            onBuild={handleBuild}
                            building={building}
                            canAfford={canAfford}
                            isFa={isFa}
                        />
                    )}
                    {activeTab === 'infrastructure' && (
                        <InfrastructureTab
                            infraCatalog={infraCatalog}
                            countryInfra={countryInfra}
                            infraByKind={infraByKind}
                            treasury={treasury}
                            onBuildInfra={handleBuildInfra}
                            onUpgradeInfra={handleUpgradeInfra}
                            buildingInfra={buildingInfra}
                            upgradingInfra={upgradingInfra}
                            canAfford={canAfford}
                            isFa={isFa}
                        />
                    )}
                    {activeTab === 'tax' && (
                        <TaxTab
                            taxRate={taxRate}
                            setTaxRate={setTaxRate}
                            currentTaxRate={currentTaxRate}
                            onSetTax={handleSetTax}
                            settingTax={settingTax}
                            approval={approval}
                            isFa={isFa}
                        />
                    )}
                    {activeTab === 'production' && (
                        <ProductionTab
                            country={c}
                            buildings={buildings}
                            buildingCounts={buildingCounts}
                            countryInfra={countryInfra}
                            isFa={isFa}
                        />
                    )}
                </div>

                {/* ── RIGHT SIDE PANEL ── */}
                <div style={{
                    width: '260px', flexShrink: 0,
                    background: 'linear-gradient(180deg, #0c0e16 0%, #090b12 100%)',
                    borderLeft: '1px solid rgba(244,201,93,0.1)',
                    padding: '0.6rem', display: 'flex', flexDirection: 'column', gap: '0.5rem',
                    overflowY: 'auto',
                }}>
                    <SidePanel country={c} buildings={buildings} countryInfra={countryInfra} isFa={isFa} />
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   OVERVIEW TAB
   ═══════════════════════════════════════════════════ */
function OverviewTab({ country, buildings, buildingCounts, countryInfra, isFa }) {
    const c = country || {}
    const stats = [
        { icon: '💰', label: isFa ? 'خزانه' : 'Treasury', value: fmtMoney(c.treasury || 0), color: 'var(--nc-gold)' },
        { icon: '📈', label: isFa ? 'درآمد' : 'Income', value: `+${fmtMoney(c.income || 0)}/t`, color: 'var(--nc-success)' },
        { icon: '👥', label: isFa ? 'جمعیت' : 'Population', value: fmtCompact(c.population || 0), color: 'var(--nc-cyan)' },
        { icon: '🏛️', label: isFa ? 'ساختمان‌ها' : 'Buildings', value: buildings.length, color: 'var(--nc-blue)' },
        { icon: '🔧', label: isFa ? 'زیرساخت' : 'Infra', value: countryInfra.length, color: 'var(--nc-purple)' },
        { icon: '🛡️', label: isFa ? 'وفاداری' : 'Loyalty', value: `${c.approval || 78}%`, color: 'var(--nc-warning)' },
    ]

    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>📊</span> {isFa ? 'نمای کلی اقتصاد' : 'ECONOMIC OVERVIEW'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.8rem' }}>
                        {stats.map((s, i) => (
                            <div key={i} className="nc-stat" style={{
                                padding: '0.8rem', borderRadius: '10px',
                                background: 'rgba(255,255,255,0.025)', border: '1px solid rgba(255,255,255,0.04)',
                            }}>
                                <span style={{ fontSize: '1.5rem', marginBottom: '0.3rem' }}>{s.icon}</span>
                                <span className="nc-stat-val" style={{ color: s.color }}>{s.value}</span>
                                <span className="nc-stat-label">{s.label}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.8rem' }}>
                <div className="nc-panel">
                    <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                        <span>🏛️</span> {isFa ? 'ساختمان‌ها' : 'BUILDINGS'}
                    </div>
                    <div className="nc-panel-body">
                        {buildings.length === 0 ? (
                            <div className="nc-empty">
                                <span className="nc-empty-icon">🏛️</span>
                                <span>{isFa ? 'هنوز ساختمانی ساخته نشده' : 'No buildings constructed yet'}</span>
                            </div>
                        ) : (
                            Object.entries(buildingCounts).map(([kind, count]) => {
                                const info = BUILDING_KINDS.find(b => b.kind === kind)
                                return (
                                    <div key={kind} className="nc-row">
                                        <div className="nc-row-icon" style={{ background: 'rgba(244,201,93,0.1)' }}>
                                            {info?.icon || '🏗️'}
                                        </div>
                                        <div className="nc-row-body">
                                            <div className="nc-row-title">{info?.label || kind}</div>
                                        </div>
                                        <div className="nc-row-value">×{count}</div>
                                    </div>
                                )
                            })
                        )}
                    </div>
                </div>

                <div className="nc-panel">
                    <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                        <span>🔧</span> {isFa ? 'زیرساخت' : 'INFRASTRUCTURE'}
                    </div>
                    <div className="nc-panel-body">
                        {countryInfra.length === 0 ? (
                            <div className="nc-empty">
                                <span className="nc-empty-icon">🔧</span>
                                <span>{isFa ? 'زیرساختی وجود ندارد' : 'No infrastructure built yet'}</span>
                            </div>
                        ) : (
                            countryInfra.slice(0, 6).map((inf, i) => (
                                <div key={inf.id || i} className="nc-row">
                                    <div className="nc-row-icon" style={{ background: 'rgba(34,211,238,0.1)' }}>
                                        🔧
                                    </div>
                                    <div className="nc-row-body">
                                        <div className="nc-row-title">{inf.kind || inf.type || 'Infrastructure'}</div>
                                        <div className="nc-row-desc">Lv.{inf.level || 1}</div>
                                    </div>
                                    <div className="nc-badge cyan">Lv.{inf.level || 1}</div>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   BUILDINGS TAB
   ═══════════════════════════════════════════════════ */
function BuildingsTab({ buildings, buildingCounts, treasury, onBuild, building, canAfford, isFa }) {
    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>🏛️</span> {isFa ? 'ساختمان‌ها' : 'BUILDINGS'}
                    <span className="nc-badge gold" style={{ marginLeft: 'auto' }}>{buildings.length} {isFa ? 'فعال' : 'active'}</span>
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.8rem' }}>
                        {BUILDING_KINDS.map(bk => {
                            const count = buildingCounts[bk.kind] || 0
                            const affordable = canAfford(bk.cost)
                            return (
                                <div key={bk.kind} className="nc-panel" style={{
                                    borderColor: count > 0 ? 'rgba(244,201,93,0.25)' : undefined,
                                }}>
                                    <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                                            <span style={{ fontSize: '2rem' }}>{bk.icon}</span>
                                            <div>
                                                <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--nc-text)' }}>{bk.label}</div>
                                                <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)' }}>{bk.desc}</div>
                                            </div>
                                        </div>
                                        <div className="nc-divider" />
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                            <div>
                                                <span className="nc-badge gold">×{count}</span>
                                                <span style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)', marginLeft: '0.4rem' }}>
                                                    {isFa ? 'هزینه:' : 'Cost:'} {fmtMoney(bk.cost)}
                                                </span>
                                            </div>
                                            <button
                                                className={`nc-btn ${affordable ? 'nc-btn-primary' : 'nc-btn-ghost'}`}
                                                onClick={() => onBuild(bk.kind)}
                                                disabled={building || !affordable}
                                                style={{ fontSize: '0.72rem' }}
                                            >
                                                {building ? '⏳' : affordable ? (isFa ? 'ساخت' : 'BUILD') : (isFa ? 'کمبود' : 'NEED $')}
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   INFRASTRUCTURE TAB
   ═══════════════════════════════════════════════════ */
function InfrastructureTab({ infraCatalog, countryInfra, infraByKind, treasury, onBuildInfra, onUpgradeInfra, buildingInfra, upgradingInfra, canAfford, isFa }) {
    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            {/* Current Infrastructure */}
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                    <span>🔧</span> {isFa ? 'زیرساخت فعلی' : 'CURRENT INFRASTRUCTURE'}
                    <span className="nc-badge cyan" style={{ marginLeft: 'auto' }}>{countryInfra.length}</span>
                </div>
                <div className="nc-panel-body">
                    {countryInfra.length === 0 ? (
                        <div className="nc-empty">
                            <span className="nc-empty-icon">🔧</span>
                            <span>{isFa ? 'زیرساختی ساخته نشده — از کاتالوگ بسازید' : 'No infrastructure — build from catalog below'}</span>
                        </div>
                    ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                            {countryInfra.map((inf, i) => (
                                <div key={inf.id || i} className="nc-row" style={{
                                    background: 'rgba(255,255,255,0.02)',
                                    borderRadius: '8px',
                                }}>
                                    <div className="nc-row-icon" style={{ background: 'rgba(34,211,238,0.1)' }}>
                                        🔧
                                    </div>
                                    <div className="nc-row-body">
                                        <div className="nc-row-title">{inf.kind || inf.type || 'Infrastructure'}</div>
                                        <div className="nc-row-desc">
                                            {isFa ? 'سطح' : 'Level'} {inf.level || 1}
                                        </div>
                                    </div>
                                    <button
                                        className="nc-btn nc-btn-sm"
                                        onClick={() => onUpgradeInfra(inf.id)}
                                        disabled={upgradingInfra === inf.id}
                                        style={{ fontSize: '0.68rem' }}
                                    >
                                        {upgradingInfra === inf.id ? '⏳' : `⬆️ ${isFa ? 'ارتقاء' : 'UPGRADE'}`}
                                    </button>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </div>

            {/* Infrastructure Catalog */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>📋</span> {isFa ? 'کاتالوگ زیرساخت' : 'INFRASTRUCTURE CATALOG'}
                </div>
                <div className="nc-panel-body">
                    {infraCatalog.length === 0 ? (
                        <div className="nc-empty">
                            <span className="nc-empty-icon">📋</span>
                            <span>{isFa ? 'کاتالوگ در دسترس نیست' : 'Catalog unavailable'}</span>
                        </div>
                    ) : (
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.8rem' }}>
                            {infraCatalog.map((item, i) => {
                                const cost = item.cost || 0
                                const affordable = canAfford(cost)
                                const owned = infraByKind[item.kind || item.type] || []
                                return (
                                    <div key={item.id || i} className="nc-panel" style={{
                                        borderColor: owned.length > 0 ? 'rgba(34,211,238,0.25)' : undefined,
                                    }}>
                                        <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                                                <span style={{ fontSize: '1.5rem' }}>🔧</span>
                                                <div>
                                                    <div style={{ fontWeight: 700, fontSize: '0.85rem', color: 'var(--nc-text)' }}>
                                                        {item.name || item.kind || item.type || 'Infrastructure'}
                                                    </div>
                                                    <div style={{ fontSize: '0.68rem', color: 'var(--nc-text-muted)' }}>
                                                        {item.description || ''}
                                                    </div>
                                                </div>
                                            </div>
                                            <div className="nc-divider" />
                                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                                                    <span className="nc-badge cyan">{owned.length} owned</span>
                                                    <span style={{ fontSize: '0.68rem', color: 'var(--nc-text-muted)' }}>
                                                        {fmtMoney(cost)}
                                                    </span>
                                                </div>
                                                <button
                                                    className={`nc-btn nc-btn-sm ${affordable ? 'nc-btn-primary' : 'nc-btn-ghost'}`}
                                                    onClick={() => onBuildInfra(item.kind || item.type)}
                                                    disabled={buildingInfra === (item.kind || item.type) || !affordable}
                                                    style={{ fontSize: '0.68rem' }}
                                                >
                                                    {buildingInfra === (item.kind || item.type) ? '⏳' : affordable ? (isFa ? 'ساخت' : 'BUILD') : (isFa ? 'کمبود' : 'NEED $')}
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                )
                            })}
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   TAX TAB
   ═══════════════════════════════════════════════════ */
function TaxTab({ taxRate, setTaxRate, currentTaxRate, onSetTax, settingTax, approval, isFa }) {
    const rate = parseFloat(taxRate) || 0
    const effectiveIncome = Math.max(0, Math.floor(10000 * (rate / 100)))
    const loyaltyImpact = rate > 30 ? '⚠️ High tax reduces loyalty' : rate > 15 ? 'Moderate' : '👍 Low tax keeps people happy'

    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>💰</span> {isFa ? 'نرخ مالیات' : 'TAX RATE CONTROL'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', marginBottom: '1rem' }}>
                        <div className="nc-stat">
                            <span className="nc-stat-val" style={{ color: 'var(--nc-gold)', fontSize: '2rem' }}>
                                {currentTaxRate}%
                            </span>
                            <span className="nc-stat-label">{isFa ? 'نرخ فعلی' : 'Current Rate'}</span>
                        </div>
                        <div style={{ flex: 1 }}>
                            <div className="nc-progress" style={{ height: '12px' }}>
                                <div
                                    className="nc-progress-fill gold"
                                    style={{ width: `${Math.min(100, currentTaxRate)}%` }}
                                />
                            </div>
                        </div>
                        <div className="nc-stat">
                            <span className="nc-stat-val" style={{ color: 'var(--nc-success)' }}>
                                {approval}%
                            </span>
                            <span className="nc-stat-label">{isFa ? 'وفاداری' : 'Loyalty'}</span>
                        </div>
                    </div>

                    <div className="nc-divider" />

                    <div style={{ marginTop: '1rem' }}>
                        <label style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--nc-text-secondary)', marginBottom: '0.4rem', display: 'block' }}>
                            {isFa ? 'نرخ مالیات جدید' : 'Set New Tax Rate'}
                        </label>
                        <div style={{ display: 'flex', gap: '0.8rem', alignItems: 'center' }}>
                            <input
                                type="range"
                                min="0"
                                max="50"
                                step="1"
                                value={taxRate}
                                onChange={e => setTaxRate(e.target.value)}
                                style={{
                                    flex: 1, height: '6px',
                                    accentColor: 'var(--nc-gold)',
                                    background: 'rgba(255,255,255,0.1)',
                                }}
                            />
                            <div style={{
                                minWidth: '60px', textAlign: 'center',
                                padding: '0.4rem 0.8rem', borderRadius: '8px',
                                background: 'rgba(244,201,93,0.1)', border: '1px solid rgba(244,201,93,0.3)',
                                fontFamily: 'var(--font-display)', fontWeight: 800, fontSize: '1.1rem',
                                color: 'var(--nc-gold)',
                            }}>
                                {rate}%
                            </div>
                            <button
                                className="nc-btn nc-btn-primary"
                                onClick={onSetTax}
                                disabled={settingTax || rate === currentTaxRate}
                                style={{ minWidth: '100px' }}
                            >
                                {settingTax ? '⏳' : isFa ? 'اعمال' : 'APPLY'}
                            </button>
                        </div>
                    </div>

                    <div style={{
                        marginTop: '1rem', padding: '0.8rem', borderRadius: '10px',
                        background: 'rgba(255,255,255,0.025)', border: '1px solid rgba(255,255,255,0.04)',
                    }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                            <span style={{ fontSize: '0.78rem', color: 'var(--nc-text-secondary)' }}>
                                {isFa ? 'درآمد تقریبی:' : 'Est. Income:'}
                            </span>
                            <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, color: 'var(--nc-success)' }}>
                                +{fmtMoney(effectiveIncome)}/t
                            </span>
                        </div>
                        <div style={{ fontSize: '0.72rem', color: rate > 30 ? 'var(--nc-danger)' : 'var(--nc-text-muted)' }}>
                            {loyaltyImpact}
                        </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '0.4rem', marginTop: '1rem' }}>
                        {[5, 10, 15, 20, 30].map(r => (
                            <button
                                key={r}
                                className={`nc-btn nc-btn-sm ${rate === r ? 'nc-btn-primary' : 'nc-btn-ghost'}`}
                                onClick={() => setTaxRate(String(r))}
                                style={{ fontSize: '0.72rem', justifyContent: 'center' }}
                            >
                                {r}%
                            </button>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   PRODUCTION TAB
   ═══════════════════════════════════════════════════ */
function ProductionTab({ country, buildings, buildingCounts, countryInfra, isFa }) {
    const c = country || {}
    const factoryCount = buildingCounts.factory || 0
    const powerCount = buildingCounts.power_plant || 0
    const refineryCount = buildingCounts.refinery || 0
    const baseCount = buildingCounts.military_base || 0

    const productionItems = [
        { icon: '🏭', name: isFa ? 'تولید کالا' : 'Goods Output', rate: factoryCount * 500, max: factoryCount * 1000, color: 'gold' },
        { icon: '⚡', name: isFa ? 'ظرفیت انرژی' : 'Energy Capacity', rate: powerCount * 300, max: powerCount * 800, color: 'cyan' },
        { icon: '🛢️', name: isFa ? 'پالایش نفت' : 'Oil Processing', rate: refineryCount * 400, max: refineryCount * 900, color: 'orange' },
        { icon: '🏰', name: isFa ? 'ظرفیت نظامی' : 'Military Capacity', rate: baseCount * 200, max: baseCount * 600, color: 'red' },
    ]

    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>⚙️</span> {isFa ? 'تولید ملی' : 'NATIONAL PRODUCTION'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                        {productionItems.map((item, i) => {
                            const pct = item.max > 0 ? Math.min(100, (item.rate / item.max) * 100) : 0
                            return (
                                <div key={i} style={{
                                    padding: '0.7rem', borderRadius: '10px',
                                    background: 'rgba(255,255,255,0.025)', border: '1px solid rgba(255,255,255,0.04)',
                                }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                            <span style={{ fontSize: '1.2rem' }}>{item.icon}</span>
                                            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--nc-text)' }}>{item.name}</span>
                                        </div>
                                        <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '0.85rem', color: 'var(--nc-text)' }}>
                                            {fmtCompact(item.rate)}/t
                                        </span>
                                    </div>
                                    <div className="nc-progress">
                                        <div className={`nc-progress-fill ${item.color}`} style={{ width: `${pct}%` }} />
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '0.3rem' }}>
                                        <span style={{ fontSize: '0.62rem', color: 'var(--nc-text-muted)' }}>
                                            {isFa ? 'فعال' : 'Active'}: {item.rate > 0 ? '✅' : '—'}
                                        </span>
                                        <span style={{ fontSize: '0.62rem', color: 'var(--nc-text-muted)' }}>
                                            {isFa ? 'حداکثر' : 'Max'}: {fmtCompact(item.max)}
                                        </span>
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            </div>

            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                    <span>📈</span> {isFa ? 'خلاصه تولید' : 'PRODUCTION SUMMARY'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.6rem' }}>
                        <div className="nc-stat" style={{ padding: '0.6rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-gold)' }}>{fmtMoney(c.income || 0)}</span>
                            <span className="nc-stat-label">{isFa ? 'درآمد هر نوبت' : 'Income/Turn'}</span>
                        </div>
                        <div className="nc-stat" style={{ padding: '0.6rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-success)' }}>{fmtCompact((factoryCount + powerCount + refineryCount + baseCount) * 150)}</span>
                            <span className="nc-stat-label">{isFa ? 'Output کل' : 'Total Output'}</span>
                        </div>
                        <div className="nc-stat" style={{ padding: '0.6rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-cyan)' }}>{countryInfra.length}</span>
                            <span className="nc-stat-label">{isFa ? 'زیرساخت فعال' : 'Active Infra'}</span>
                        </div>
                        <div className="nc-stat" style={{ padding: '0.6rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-purple)' }}>{buildings.length}</span>
                            <span className="nc-stat-label">{isFa ? 'ساختمان کل' : 'Total Buildings'}</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   SIDE PANEL (RIGHT)
   ═══════════════════════════════════════════════════ */
function SidePanel({ country, buildings, countryInfra, isFa }) {
    const c = country || {}

    return (
        <>
            {/* Country Info */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)', fontSize: '0.75rem' }}>
                    <span>🏴</span> {c.name || (isFa ? 'کشور' : 'NATION')}
                </div>
                <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>💰</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'خزانه' : 'Treasury'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: 'var(--nc-gold)' }}>{fmtMoney(c.treasury || 0)}</span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>📈</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'درآمد' : 'Income'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: 'var(--nc-success)' }}>+{fmtMoney(c.income || 0)}/t</span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>👥</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'جمعیت' : 'Population'}</div>
                        </div>
                        <span className="nc-row-value">{fmtCompact(c.population || 0)}</span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>🛡️</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'وفاداری' : 'Loyalty'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: (c.approval || 78) > 50 ? 'var(--nc-success)' : 'var(--nc-danger)' }}>
                            {c.approval || 78}%
                        </span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>⚔️</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'نیروی نظامی' : 'Military'}</div>
                        </div>
                        <span className="nc-row-value">{fmtCompact(c.military_power || 0)}</span>
                    </div>
                </div>
            </div>

            {/* Quick Stats */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)', fontSize: '0.75rem' }}>
                    <span>📊</span> {isFa ? 'آمار سریع' : 'QUICK STATS'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                        <div className="nc-stat" style={{ padding: '0.5rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-gold)', fontSize: '0.85rem' }}>{buildings.length}</span>
                            <span className="nc-stat-label">{isFa ? 'ساختمان' : 'Buildings'}</span>
                        </div>
                        <div className="nc-stat" style={{ padding: '0.5rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-cyan)', fontSize: '0.85rem' }}>{countryInfra.length}</span>
                            <span className="nc-stat-label">{isFa ? 'زیرساخت' : 'Infra'}</span>
                        </div>
                    </div>
                </div>
            </div>

            {/* Economic Health */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-success)', fontSize: '0.75rem' }}>
                    <span>💚</span> {isFa ? 'سلامت اقتصادی' : 'ECONOMIC HEALTH'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                        <div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', marginBottom: '0.2rem' }}>
                                <span style={{ color: 'var(--nc-text-muted)' }}>{isFa ? 'ثبات مالی' : 'Financial Stability'}</span>
                                <span style={{ color: 'var(--nc-success)' }}>{Math.min(100, Math.floor((c.treasury || 0) / 1000))}%</span>
                            </div>
                            <div className="nc-progress" style={{ height: '4px' }}>
                                <div className="nc-progress-fill green" style={{ width: `${Math.min(100, (c.treasury || 0) / 1000)}%` }} />
                            </div>
                        </div>
                        <div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', marginBottom: '0.2rem' }}>
                                <span style={{ color: 'var(--nc-text-muted)' }}>{isFa ? 'رشد جمعیت' : 'Population Growth'}</span>
                                <span style={{ color: 'var(--nc-cyan)' }}>+2%/t</span>
                            </div>
                            <div className="nc-progress" style={{ height: '4px' }}>
                                <div className="nc-progress-fill cyan" style={{ width: '40%' }} />
                            </div>
                        </div>
                        <div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', marginBottom: '0.2rem' }}>
                                <span style={{ color: 'var(--nc-text-muted)' }}>{isFa ? 'توان تولید' : 'Production Power'}</span>
                                <span style={{ color: 'var(--nc-gold)' }}>{buildings.length * 20}%</span>
                            </div>
                            <div className="nc-progress" style={{ height: '4px' }}>
                                <div className="nc-progress-fill gold" style={{ width: `${Math.min(100, buildings.length * 20)}%` }} />
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
