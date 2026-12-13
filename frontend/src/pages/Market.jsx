import { useState, useEffect, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { useMyCountry } from '../hooks/useMyCountry'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

const RESOURCE_ICONS = { energy: '⚡', oil: '🛢️', steel: '🔩', food: '🌾', gold: '💰' }
const RESOURCE_COLORS = { energy: '#FFB547', oil: '#6B8599', steel: '#AFC4D0', food: '#35D07F', gold: '#F4C95D' }

export default function Market({ user }) {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()
    const { backTo } = useMyCountry()

    const [offers, setOffers] = useState([])
    const [worlds, setWorlds] = useState([])
    const [selectedWorld, setSelectedWorld] = useState('')
    const [loading, setLoading] = useState(true)
    const [showCreate, setShowCreate] = useState(false)
    const [myCountries, setMyCountries] = useState([])
    const [selectedCountry, setSelectedCountry] = useState(null)
    const [form, setForm] = useState({ resource_type: 'energy', quantity: 10, price_per_unit: 5.0 })
    const [buyQty, setBuyQty] = useState({})
    const [activeTab, setActiveTab] = useState('market')

    useEffect(() => {
        Promise.all([api.getOffers(), api.getWorlds(), api.getCountries(`owner_id=${user.id}`)])
            .then(([o, w, c]) => {
                setOffers(Array.isArray(o) ? o : (o.items || []))
                setWorlds(Array.isArray(w) ? w : (w.items || []))
                const mine = Array.isArray(c) ? c : (c.items || [])
                setMyCountries(mine)
                if (mine.length > 0) setSelectedCountry(mine[0])
            })
            .finally(() => setLoading(false))
    }, [user.id])

    const filteredOffers = useMemo(() => {
        let base = offers.filter(o => o.seller_id !== user.id)
        if (selectedWorld) {
            base = base.filter(o => {
                const seller = myCountries.find(c => c.id === o.seller_id)
                return seller && seller.world_id === parseInt(selectedWorld)
            })
        }
        return base
    }, [offers, selectedWorld, myCountries, user.id])

    const myOffers = useMemo(() => offers.filter(o => o.seller_id === user.id), [offers, user.id])

    const handleCreate = async (e) => {
        e.preventDefault()
        if (!selectedCountry) return
        try {
            await api.createOffer(selectedCountry.id, form)
            const o = await api.getOffers()
            setOffers(Array.isArray(o) ? o : (o.items || []))
            setShowCreate(false)
        } catch (err) { alert(err.message) }
    }

    const handleBuy = async (offerId) => {
        if (!selectedCountry) return
        const qty = buyQty[offerId] || 1
        try {
            await api.buyOffer(selectedCountry.id, offerId, qty)
            const o = await api.getOffers()
            setOffers(Array.isArray(o) ? o : (o.items || []))
        } catch (err) { alert(err.message) }
    }

    const handleCancel = async (offerId) => {
        if (!selectedCountry) return
        try {
            await api.cancelOffer(selectedCountry.id, offerId)
            const o = await api.getOffers()
            setOffers(Array.isArray(o) ? o : (o.items || []))
        } catch (err) { alert(err.message) }
    }

    if (loading) return <div className="nc-shell"><div className="nc-empty"><div className="spinner" /></div></div>

    return (
        <div className="nc-shell" style={{ display: 'flex', flexDirection: 'column', background: 'radial-gradient(1200px 500px at 50% -8%, rgba(244,201,93,0.08) 0%, transparent 60%), linear-gradient(180deg, #18242e 0%, var(--nc-bg) 34%, #141b21 70%, #161817 100%)' }}>
            {/* ═══ TOP HUD ═══ */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '0.6rem 1.2rem', background: 'var(--nc-glass)', borderBottom: '1px solid var(--nc-border)', flexShrink: 0 }}>
                <button className="nc-btn nc-btn-ghost" onClick={() => navigate(backTo)} style={{ fontSize: '1.1rem' }}>←</button>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.4rem' }}>🛒</span>
                    <span style={{ fontFamily: 'var(--font-game)', fontSize: '1.1rem', fontWeight: 800, color: 'var(--nc-gold)', letterSpacing: '0.06em' }}>
                        {isFa ? 'بازار جهانی' : 'GLOBAL MARKET'}
                    </span>
                </div>
                <div style={{ flex: 1 }} />
                {selectedCountry && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1.2rem' }}>
                        <div className="nc-res"><span className="nc-res-icon">💰</span><div className="nc-res-data"><span className="nc-res-val">{fmtMoney(selectedCountry.treasury || 0)}</span><span className="nc-res-rate up">TREASURY</span></div></div>
                        <div className="nc-res"><span className="nc-res-icon">⚡</span><div className="nc-res-data"><span className="nc-res-val">{fmtCompact(selectedCountry.energy || 0)}</span><span className="nc-res-rate up">ENERGY</span></div></div>
                    </div>
                )}
                <div className="nc-badge gold">{filteredOffers.length} OFFERS</div>
            </div>

            {/* ═══ MAIN CONTENT ═══ */}
            <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
                {/* Left Rail */}
                <nav className="nc-rail" style={{ margin: '0.6rem 0 0.6rem 0.6rem', height: 'auto' }}>
                    {[
                        { id: 'market', icon: '🏪', label: isFa ? 'بازار' : 'Market' },
                        { id: 'my', icon: '📦', label: isFa ? 'فروش من' : 'My Sales' },
                        { id: 'create', icon: '➕', label: isFa ? 'فروش' : 'Sell' },
                    ].map(item => (
                        <button key={item.id} className={`nc-rail-btn ${activeTab === item.id ? 'active' : ''}`} onClick={() => { setActiveTab(item.id); if (item.id === 'create') setShowCreate(true); else setShowCreate(false); }} title={item.label}>
                            <span className="nc-rail-icon">{item.icon}</span>
                            <span className="nc-rail-label">{item.label}</span>
                        </button>
                    ))}
                </nav>

                {/* Center */}
                <div style={{ flex: 1, overflow: 'auto', padding: '1rem' }} className="nc-scroll">
                    {/* World Filter */}
                    <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
                        <button className={`nc-btn ${!selectedWorld ? 'nc-btn-primary' : ''}`} onClick={() => setSelectedWorld('')}>
                            🌍 {isFa ? 'همه' : 'All Worlds'}
                        </button>
                        {worlds.map(w => (
                            <button key={w.id} className={`nc-btn ${selectedWorld === String(w.id) ? 'nc-btn-primary' : ''}`} onClick={() => setSelectedWorld(String(w.id))}>
                                {w.name || w.era}
                            </button>
                        ))}
                    </div>

                    {/* ═══ MARKET TAB ═══ */}
                    {activeTab === 'market' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                                <span>🏪</span> {isFa ? 'پیشنهادات فروش' : 'SELL OFFERS'}
                            </div>
                            <div className="nc-panel-body">
                                {filteredOffers.length === 0 ? (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">🏪</span>
                                        <span>{isFa ? 'پیشنهادی نیست' : 'No offers available'}</span>
                                    </div>
                                ) : (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '0.8rem' }}>
                                        {filteredOffers.map((offer, i) => (
                                            <div key={offer.id} className="nc-panel" style={{ padding: '1rem' }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.6rem' }}>
                                                    <span style={{ fontSize: '1.5rem' }}>{RESOURCE_ICONS[offer.resource_type] || '📦'}</span>
                                                    <div>
                                                        <div style={{ fontWeight: 700, textTransform: 'capitalize' }}>{offer.resource_type}</div>
                                                        <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)' }}>by {offer.seller_name || 'Unknown'}</div>
                                                    </div>
                                                </div>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.78rem' }}>
                                                    <span style={{ color: 'var(--nc-text-muted)' }}>{isFa ? 'موجودی:' : 'Qty:'} <strong style={{ color: 'var(--nc-text)' }}>{offer.quantity}</strong></span>
                                                    <span style={{ color: 'var(--nc-gold)' }}>{fmtMoney(offer.price_per_unit)}/ea</span>
                                                </div>
                                                <div style={{ display: 'flex', gap: '0.4rem' }}>
                                                    <input type="number" value={buyQty[offer.id] || 1} onChange={e => setBuyQty({ ...buyQty, [offer.id]: Math.max(1, parseInt(e.target.value) || 1) })} style={{ flex: 1, padding: '0.4rem', background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', borderRadius: '6px', color: 'var(--nc-text)', fontSize: '0.8rem' }} />
                                                    <button className="nc-btn nc-btn-primary nc-btn-sm" onClick={() => handleBuy(offer.id)}>
                                                        🛒 {isFa ? 'خرید' : 'BUY'}
                                                    </button>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ MY SALES TAB ═══ */}
                    {activeTab === 'my' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                                <span>📦</span> {isFa ? 'فروش‌های من' : 'MY LISTINGS'}
                            </div>
                            <div className="nc-panel-body">
                                {myOffers.length === 0 ? (
                                    <div className="nc-empty">
                                        <span className="nc-empty-icon">📦</span>
                                        <span>{isFa ? 'فروشی ندارید' : 'No active listings'}</span>
                                    </div>
                                ) : (
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: '0.8rem' }}>
                                        {myOffers.map(offer => (
                                            <div key={offer.id} className="nc-panel" style={{ padding: '1rem', borderLeft: '3px solid var(--nc-cyan)' }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                                                    <span style={{ fontSize: '1.3rem' }}>{RESOURCE_ICONS[offer.resource_type] || '📦'}</span>
                                                    <div style={{ fontWeight: 700, textTransform: 'capitalize' }}>{offer.resource_type}</div>
                                                </div>
                                                <div style={{ fontSize: '0.78rem', marginBottom: '0.5rem' }}>
                                                    <span style={{ color: 'var(--nc-text-muted)' }}>{offer.quantity} × {fmtMoney(offer.price_per_unit)}</span>
                                                    <span style={{ color: 'var(--nc-gold)', marginLeft: '0.5rem' }}>= {fmtMoney(offer.quantity * offer.price_per_unit)}</span>
                                                </div>
                                                <button className="nc-btn nc-btn-danger nc-btn-sm" style={{ width: '100%' }} onClick={() => handleCancel(offer.id)}>
                                                    ✕ {isFa ? 'لغو' : 'CANCEL'}
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* ═══ CREATE OFFER ═══ */}
                    {activeTab === 'create' && (
                        <div className="nc-panel">
                            <div className="nc-panel-header" style={{ color: 'var(--nc-success)' }}>
                                <span>➕</span> {isFa ? 'ایجاد آگهی فروش' : 'CREATE SELL OFFER'}
                            </div>
                            <div className="nc-panel-body">
                                <form onSubmit={handleCreate} style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxWidth: '400px' }}>
                                    <div>
                                        <label style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)', display: 'block', marginBottom: '0.3rem' }}>{isFa ? 'منبع' : 'Resource'}</label>
                                        <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                                            {Object.entries(RESOURCE_ICONS).map(([key, icon]) => (
                                                <button key={key} type="button" className={`nc-btn ${form.resource_type === key ? 'nc-btn-primary' : ''}`} onClick={() => setForm({ ...form, resource_type: key })}>
                                                    {icon} {key}
                                                </button>
                                            ))}
                                        </div>
                                    </div>
                                    <div>
                                        <label style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)', display: 'block', marginBottom: '0.3rem' }}>{isFa ? 'تعداد' : 'Quantity'}</label>
                                        <input type="number" value={form.quantity} onChange={e => setForm({ ...form, quantity: Math.max(1, parseInt(e.target.value) || 1) })} style={{ width: '100%', padding: '0.6rem', background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)', fontSize: '0.9rem' }} />
                                    </div>
                                    <div>
                                        <label style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)', display: 'block', marginBottom: '0.3rem' }}>{isFa ? 'قیمت هر واحد' : 'Price per unit'}</label>
                                        <input type="number" step="0.1" value={form.price_per_unit} onChange={e => setForm({ ...form, price_per_unit: Math.max(0.1, parseFloat(e.target.value) || 0.1) })} style={{ width: '100%', padding: '0.6rem', background: 'var(--nc-surface)', border: '1px solid var(--nc-border)', borderRadius: '8px', color: 'var(--nc-text)', fontSize: '0.9rem' }} />
                                    </div>
                                    <div style={{ padding: '0.8rem', background: 'rgba(244,201,93,0.06)', borderRadius: '8px', border: '1px solid rgba(244,201,93,0.15)' }}>
                                        <div style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)' }}>{isFa ? 'کل درآمد:' : 'Total revenue:'}</div>
                                        <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.2rem', color: 'var(--nc-gold)' }}>
                                            {fmtMoney(form.quantity * form.price_per_unit)}
                                        </div>
                                    </div>
                                    <button type="submit" className="nc-btn nc-btn-primary nc-btn-lg" style={{ width: '100%' }}>
                                        ➕ {isFa ? 'ایجاد آگهی' : 'CREATE OFFER'}
                                    </button>
                                </form>
                            </div>
                        </div>
                    )}
                </div>

                {/* Right Panel */}
                <div style={{ width: '240px', flexShrink: 0, padding: '0.6rem 0.6rem 0.6rem 0', overflow: 'auto' }} className="nc-scroll">
                    <div className="nc-panel" style={{ marginBottom: '0.6rem' }}>
                        <div className="nc-panel-header" style={{ color: 'var(--nc-gold)', fontSize: '0.75rem' }}>
                            <span>📋</span> {isFa ? 'کشور من' : 'MY NATION'}
                        </div>
                        <div className="nc-panel-body">
                            {myCountries.length > 0 ? (
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.3rem' }}>
                                    {myCountries.map(c => (
                                        <button key={c.id} className={`nc-btn ${selectedCountry?.id === c.id ? 'nc-btn-primary' : ''}`} style={{ width: '100%', justifyContent: 'flex-start' }} onClick={() => setSelectedCountry(c)}>
                                            {c.name}
                                        </button>
                                    ))}
                                </div>
                            ) : (
                                <div className="nc-empty" style={{ padding: '1rem' }}>
                                    <span>{isFa ? 'کشوری ندارید' : 'No nation'}</span>
                                </div>
                            )}
                        </div>
                    </div>

                    <div className="nc-panel">
                        <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)', fontSize: '0.75rem' }}>
                            <span>📊</span> {isFa ? 'آمار بازار' : 'MARKET STATS'}
                        </div>
                        <div className="nc-panel-body">
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'کل آگهی‌ها' : 'Total'}</span><span className="nc-stat-val">{offers.length}</span></div>
                                <div className="nc-stat"><span className="nc-stat-label">{isFa ? 'فروش من' : 'Mine'}</span><span className="nc-stat-val" style={{ color: 'var(--nc-cyan)' }}>{myOffers.length}</span></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
