import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact } from '../utils/format'

const ERA_CAMPAIGNS = {
    ww1: {
        icon: '⚔️',
        name: 'World War I',
        nameFa: 'جنگ جهانی اول',
        years: '1914 – 1918',
        description: 'The Great War. Allied Powers versus Central Powers in a devastating global conflict that reshaped empires and redrew the map of Europe.',
        descriptionFa: 'جنگ بزرگ. قدرت‌های متفقین در برابر قدرت‌های مرکزی در یک درگیری جهانی ویرانگر.',
        color: 'orange',
        accent: '#FFB547',
        glow: 'rgba(255,181,71,0.15)',
        badgeClass: 'orange',
    },
    ww2: {
        icon: '🔥',
        name: 'World War II',
        nameFa: 'جنگ جهانی دوم',
        years: '1939 – 1945',
        description: 'The deadliest conflict in human history. Axis versus Allies across every theater of war from Europe to the Pacific.',
        descriptionFa: 'مرگبارترین درگیری در تاریخ بشریت. محور در برابر متفقین در تمام تئاترهای جنگ.',
        color: 'red',
        accent: '#FF5364',
        glow: 'rgba(255,83,100,0.15)',
        badgeClass: 'red',
    },
    cold_war: {
        icon: '❄️',
        name: 'Cold War',
        nameFa: 'جنگ سرد',
        years: '1947 – 1991',
        description: 'Nuclear standoff between superpowers. Proxy wars, espionage, and the race for ideological dominance.',
        descriptionFa: 'بن‌بست هسته‌ای بین ابرقدرت‌ها. جنگ‌های نیابتی، جاسوسی و مسابقه برای تسلط ایدئولوژیک.',
        color: 'cyan',
        accent: '#22D3EE',
        glow: 'rgba(34,211,238,0.15)',
        badgeClass: 'cyan',
    },
    modern: {
        icon: '🌐',
        name: 'Modern World',
        nameFa: 'دنیای مدرن',
        years: '1991 – Present',
        description: 'The contemporary era of geopolitical competition. New alliances, economic warfare, and technological supremacy.',
        descriptionFa: 'عصر معاصر رقابت ژئوپلیتیکی. اتحادهای جدید، جنگ اقتصادی و تسلط فناوری.',
        color: 'gold',
        accent: '#F4C95D',
        glow: 'rgba(244,201,93,0.15)',
        badgeClass: 'gold',
    },
}

const ERA_ORDER = ['ww1', 'ww2', 'cold_war', 'modern']

export default function Worlds({ user }) {
    const { t, i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()

    const [worlds, setWorlds] = useState([])
    const [myCountries, setMyCountries] = useState([])
    const [loading, setLoading] = useState(true)
    const [selectedWorld, setSelectedWorld] = useState(null)

    useEffect(() => {
        setLoading(true)
        Promise.all([
            api.getWorlds(),
            api.getCountries(`owner_id=${user.id}`),
        ]).then(([w, c]) => {
            const items = Array.isArray(w) ? w : (w.items || [])
            setWorlds(items)
            setMyCountries(Array.isArray(c) ? c : (c.items || []))
        }).finally(() => setLoading(false))
    }, [user.id])

    const grouped = {}
    ERA_ORDER.forEach(k => { grouped[k] = [] })
    worlds.forEach(w => {
        const era = w.era || 'modern'
        if (!grouped[era]) grouped[era] = []
        grouped[era].push(w)
    })

    const totalPlayers = worlds.reduce((s, w) => s + (w.country_count || 0), 0)

    const getWorldLink = (worldId) => {
        const myCountry = myCountries.find(c => c.world_id === worldId)
        return myCountry ? `/countries/${myCountry.id}` : `/worlds/${worldId}`
    }

    if (loading) {
        return (
            <div className="nc-shell" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <div className="loading-screen"><div className="spinner" /></div>
            </div>
        )
    }

    return (
        <div className="nc-shell" style={{ overflow: 'auto' }}>
            <style>{`
                .nc-campaign-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
                    gap: 1rem;
                    padding: 1rem 1.5rem;
                }
                .nc-campaign-card {
                    position: relative;
                    background: var(--nc-glass);
                    backdrop-filter: blur(14px);
                    border: 1px solid var(--nc-border);
                    border-radius: 12px;
                    overflow: hidden;
                    cursor: pointer;
                    transition: transform 0.2s, box-shadow 0.2s, border-color 0.2s;
                    display: flex;
                    flex-direction: column;
                }
                .nc-campaign-card:hover {
                    transform: translateY(-4px);
                    box-shadow: 0 8px 32px rgba(0,0,0,0.45);
                }
                .nc-campaign-card::before {
                    content: '';
                    position: absolute;
                    top: 0; left: 0; right: 0; height: 3px;
                    opacity: 0.8;
                    transition: opacity 0.2s;
                }
                .nc-campaign-card:hover::before { opacity: 1; }
                .nc-campaign-card[data-era="ww1"]::before { background: linear-gradient(90deg, #FFB547, #FF8C00); }
                .nc-campaign-card[data-era="ww2"]::before { background: linear-gradient(90deg, #FF5364, #CC2233); }
                .nc-campaign-card[data-era="cold_war"]::before { background: linear-gradient(90deg, #22D3EE, #0EA5E9); }
                .nc-campaign-card[data-era="modern"]::before { background: linear-gradient(90deg, #F4C95D, #D4A520); }
                .nc-campaign-card[data-era="ww1"]:hover { border-color: rgba(255,181,71,0.35); }
                .nc-campaign-card[data-era="ww2"]:hover { border-color: rgba(255,83,100,0.35); }
                .nc-campaign-card[data-era="cold_war"]:hover { border-color: rgba(34,211,238,0.35); }
                .nc-campaign-card[data-era="modern"]:hover { border-color: rgba(244,201,93,0.35); }
                .nc-campaign-icon {
                    font-size: 2.6rem;
                    line-height: 1;
                    filter: drop-shadow(0 0 12px rgba(255,255,255,0.12));
                }
                .nc-campaign-top {
                    position: relative;
                    padding: 1.2rem 1.2rem 0.8rem;
                    display: flex;
                    align-items: flex-start;
                    gap: 1rem;
                }
                .nc-campaign-top::after {
                    content: '';
                    position: absolute;
                    inset: 0;
                    opacity: 0.06;
                    pointer-events: none;
                    transition: opacity 0.3s;
                }
                .nc-campaign-card:hover .nc-campaign-top::after { opacity: 0.1; }
                .nc-campaign-card[data-era="ww1"] .nc-campaign-top::after { background: radial-gradient(ellipse at 30% 40%, rgba(255,181,71,0.5) 0%, transparent 60%); }
                .nc-campaign-card[data-era="ww2"] .nc-campaign-top::after { background: radial-gradient(ellipse at 30% 40%, rgba(255,83,100,0.5) 0%, transparent 60%); }
                .nc-campaign-card[data-era="cold_war"] .nc-campaign-top::after { background: radial-gradient(ellipse at 30% 40%, rgba(34,211,238,0.5) 0%, transparent 60%); }
                .nc-campaign-card[data-era="modern"] .nc-campaign-top::after { background: radial-gradient(ellipse at 30% 40%, rgba(244,201,93,0.5) 0%, transparent 60%); }
                .nc-campaign-info {
                    flex: 1;
                    min-width: 0;
                    position: relative;
                    z-index: 1;
                }
                .nc-campaign-name {
                    font-family: var(--font-game);
                    font-size: 1rem;
                    font-weight: 800;
                    color: var(--nc-text);
                    letter-spacing: 0.04em;
                    text-transform: uppercase;
                    line-height: 1.2;
                }
                .nc-campaign-years {
                    font-family: var(--font-display);
                    font-size: 0.72rem;
                    color: var(--nc-text-muted);
                    letter-spacing: 0.05em;
                    margin-top: 0.2rem;
                }
                .nc-campaign-desc {
                    padding: 0 1.2rem;
                    font-size: 0.72rem;
                    line-height: 1.55;
                    color: var(--nc-text-secondary);
                    position: relative;
                    z-index: 1;
                    flex: 1;
                }
                .nc-campaign-stats {
                    display: flex;
                    gap: 1rem;
                    padding: 0.8rem 1.2rem;
                    flex-wrap: wrap;
                }
                .nc-campaign-stat {
                    display: flex;
                    flex-direction: column;
                    gap: 0.05rem;
                }
                .nc-campaign-stat-val {
                    font-family: var(--font-display);
                    font-weight: 700;
                    font-size: 1rem;
                    font-variant-numeric: tabular-nums;
                }
                .nc-campaign-stat-lbl {
                    font-size: 0.56rem;
                    text-transform: uppercase;
                    letter-spacing: 0.06em;
                    color: var(--nc-text-muted);
                }
                .nc-campaign-footer {
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    padding: 0.7rem 1.2rem;
                    border-top: 1px solid rgba(255,255,255,0.04);
                    gap: 0.5rem;
                }
                .nc-campaign-worlds {
                    font-size: 0.65rem;
                    color: var(--nc-text-muted);
                    letter-spacing: 0.04em;
                }
                .nc-campaign-enter {
                    padding: 0.35rem 0.8rem;
                    font-size: 0.7rem;
                    font-weight: 700;
                    text-transform: uppercase;
                    letter-spacing: 0.06em;
                    cursor: pointer;
                    border: 1px solid rgba(255,255,255,0.12);
                    background: rgba(31,88,112,0.45);
                    color: var(--nc-text-secondary);
                    border-radius: 8px;
                    transition: all 0.18s;
                }
                .nc-campaign-enter:hover {
                    border-color: rgba(244,201,93,0.5);
                    background: linear-gradient(135deg, rgba(22,63,86,0.85) 0%, rgba(7,30,46,0.85) 100%);
                    color: var(--nc-gold);
                    box-shadow: 0 0 14px rgba(244,201,93,0.2);
                }
                .nc-detail-overlay {
                    position: fixed;
                    inset: 0;
                    z-index: 2000;
                    background: rgba(2,3,6,0.8);
                    backdrop-filter: blur(8px);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    padding: 1.5rem;
                    animation: fadeIn 0.2s ease;
                }
                .nc-detail-panel {
                    width: 100%;
                    max-width: 560px;
                    max-height: 85vh;
                    overflow-y: auto;
                    background: linear-gradient(180deg, #10131c 0%, #090b12 100%);
                    border: 1px solid var(--nc-border);
                    border-radius: 16px;
                    box-shadow: 0 24px 64px rgba(0,0,0,0.7);
                    animation: slideUp 0.25s ease;
                }
                .nc-detail-panel::-webkit-scrollbar { width: 5px; }
                .nc-detail-panel::-webkit-scrollbar-track { background: transparent; }
                .nc-detail-panel::-webkit-scrollbar-thumb { background: rgba(244,201,93,0.15); border-radius: 4px; }
                .nc-detail-top {
                    position: relative;
                    padding: 1.5rem;
                    overflow: hidden;
                }
                .nc-detail-top::before {
                    content: '';
                    position: absolute;
                    top: 0; left: 0; right: 0; height: 3px;
                }
                .nc-detail-bg {
                    position: absolute;
                    inset: 0;
                    opacity: 0.08;
                    pointer-events: none;
                }
                .nc-detail-close {
                    position: absolute;
                    top: 1rem; right: 1rem;
                    background: rgba(0,0,0,0.5);
                    border: 1px solid rgba(255,255,255,0.1);
                    color: var(--nc-text-secondary);
                    width: 32px; height: 32px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    cursor: pointer;
                    font-size: 1rem;
                    border-radius: 8px;
                    transition: all 0.15s;
                    z-index: 2;
                }
                .nc-detail-close:hover {
                    background: rgba(255,83,100,0.25);
                    border-color: rgba(255,83,100,0.5);
                    color: #FF9290;
                }
                .nc-detail-grid {
                    display: grid;
                    grid-template-columns: repeat(3, 1fr);
                    gap: 0.5rem;
                    padding: 0 1.5rem;
                }
                .nc-detail-stat {
                    text-align: center;
                    padding: 0.6rem 0.4rem;
                    background: rgba(0,0,0,0.3);
                    border: 1px solid rgba(255,255,255,0.05);
                    border-radius: 8px;
                }
                .nc-detail-stat-val {
                    font-family: var(--font-display);
                    font-weight: 700;
                    font-size: 1.1rem;
                }
                .nc-detail-stat-lbl {
                    font-size: 0.55rem;
                    text-transform: uppercase;
                    letter-spacing: 0.06em;
                    color: var(--nc-text-muted);
                    margin-top: 0.1rem;
                }
                .nc-detail-body {
                    padding: 1rem 1.5rem 1.5rem;
                    display: flex;
                    flex-direction: column;
                    gap: 0.8rem;
                }
                .nc-detail-desc {
                    font-size: 0.75rem;
                    line-height: 1.6;
                    color: var(--nc-text-secondary);
                }
                .nc-detail-actions {
                    display: flex;
                    gap: 0.5rem;
                    padding-top: 0.3rem;
                }
                .nc-detail-actions button {
                    flex: 1;
                }
                .nc-overview-bar {
                    display: flex;
                    gap: 0.6rem;
                    padding: 0.6rem 1.5rem;
                    flex-wrap: wrap;
                    align-items: center;
                }
                .nc-overview-pill {
                    display: inline-flex;
                    align-items: center;
                    gap: 0.35rem;
                    padding: 0.3rem 0.7rem;
                    font-size: 0.68rem;
                    font-weight: 700;
                    border-radius: 8px;
                    background: rgba(0,0,0,0.25);
                    border: 1px solid rgba(255,255,255,0.06);
                    color: var(--nc-text-secondary);
                }
                .nc-overview-pill .val {
                    font-family: var(--font-display);
                    font-weight: 700;
                }
                @media (max-width: 760px) {
                    .nc-campaign-grid { grid-template-columns: 1fr; padding: 0.8rem; }
                    .nc-detail-panel { max-width: 100%; }
                    .nc-detail-grid { grid-template-columns: repeat(2, 1fr); }
                }
                @media (prefers-reduced-motion: reduce) {
                    .nc-campaign-card, .nc-detail-overlay, .nc-detail-panel { animation: none !important; transition: none !important; }
                }
            `}</style>

            {/* ── Header ── */}
            <div className="nc-panel" style={{ margin: '1rem 1.5rem 0', borderRadius: '12px' }}>
                <div className="nc-panel-header" style={{ justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                        <span style={{ fontSize: '1.2rem' }}>🗺️</span>
                        <span style={{ color: 'var(--nc-gold)' }}>
                            {isFa ? 'انتخاب تئاتر عملیات' : 'THEATER SELECTION'}
                        </span>
                    </div>
                    <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                        <span className="nc-badge gold">
                            {worlds.length} {isFa ? 'کمپین' : 'CAMPAIGNS'}
                        </span>
                        <span className="nc-badge cyan">
                            {fmtCompact(totalPlayers)} {isFa ? 'بازیکن' : 'PLAYERS'}
                        </span>
                    </div>
                </div>

                {/* ── Overview Stats ── */}
                <div className="nc-overview-bar">
                    {ERA_ORDER.map(key => {
                        const era = ERA_CAMPAIGNS[key]
                        const count = grouped[key]?.length || 0
                        return (
                            <div key={key} className="nc-overview-pill">
                                <span>{era.icon}</span>
                                <span>{isFa ? era.nameFa : era.name}</span>
                                <span className="val" style={{ color: era.accent }}>{count}</span>
                            </div>
                        )
                    })}
                    {myCountries.length > 0 && (
                        <div className="nc-overview-pill">
                            <span>👤</span>
                            <span>{isFa ? 'ملت‌های من' : 'MY NATIONS'}</span>
                            <span className="val" style={{ color: '#35D07F' }}>{myCountries.length}</span>
                        </div>
                    )}
                </div>
            </div>

            <div className="nc-divider" style={{ margin: '0.8rem 1.5rem' }} />

            {/* ── Campaign Grid ── */}
            {worlds.length > 0 ? (
                <div className="nc-campaign-grid">
                    {ERA_ORDER.map(key => {
                        const era = ERA_CAMPAIGNS[key]
                        const eraWorlds = grouped[key] || []
                        if (eraWorlds.length === 0) return null

                        const totalNations = eraWorlds.reduce((s, w) => s + (w.country_count || 0), 0)
                        const avgTurn = Math.round(eraWorlds.reduce((s, w) => s + (w.turn || 0), 0) / eraWorlds.length)
                        const myCount = eraWorlds.filter(w =>
                            myCountries.some(c => c.world_id === w.id)
                        ).length
                        const activeCount = eraWorlds.filter(w =>
                            w.status === 'active' || !w.status
                        ).length

                        return (
                            <div
                                key={key}
                                className="nc-campaign-card"
                                data-era={key}
                                onClick={() => {
                                    if (eraWorlds.length === 1) {
                                        navigate(getWorldLink(eraWorlds[0].id))
                                    } else {
                                        setSelectedWorld({ eraKey: key, era, worlds: eraWorlds })
                                    }
                                }}
                            >
                                <div className="nc-campaign-top">
                                    <span className="nc-campaign-icon">{era.icon}</span>
                                    <div className="nc-campaign-info">
                                        <div className="nc-campaign-name">
                                            {isFa ? era.nameFa : era.name}
                                        </div>
                                        <div className="nc-campaign-years">{era.years}</div>
                                    </div>
                                    <span className={`nc-badge ${era.badgeClass}`}>
                                        {eraWorlds.length} {isFa ? 'کمپین' : 'WORLDS'}
                                    </span>
                                </div>

                                <div className="nc-campaign-desc">
                                    {isFa ? era.descriptionFa : era.description}
                                </div>

                                <div className="nc-campaign-stats">
                                    <div className="nc-campaign-stat">
                                        <span className="nc-campaign-stat-val" style={{ color: era.accent }}>
                                            {fmtCompact(totalNations)}
                                        </span>
                                        <span className="nc-campaign-stat-lbl">
                                            {isFa ? 'ملت' : 'NATIONS'}
                                        </span>
                                    </div>
                                    <div className="nc-campaign-stat">
                                        <span className="nc-campaign-stat-val" style={{ color: 'var(--nc-text)' }}>
                                            {avgTurn}
                                        </span>
                                        <span className="nc-campaign-stat-lbl">
                                            {isFa ? 'نوبت میانگین' : 'AVG TURN'}
                                        </span>
                                    </div>
                                    <div className="nc-campaign-stat">
                                        <span className="nc-campaign-stat-val" style={{ color: '#35D07F' }}>
                                            {activeCount}
                                        </span>
                                        <span className="nc-campaign-stat-lbl">
                                            {isFa ? 'فعال' : 'ACTIVE'}
                                        </span>
                                    </div>
                                    {myCount > 0 && (
                                        <div className="nc-campaign-stat">
                                            <span className="nc-campaign-stat-val" style={{ color: '#22D3EE' }}>
                                                {myCount}
                                            </span>
                                            <span className="nc-campaign-stat-lbl">
                                                {isFa ? 'من' : 'MINE'}
                                            </span>
                                        </div>
                                    )}
                                </div>

                                <div className="nc-campaign-footer">
                                    <span className="nc-campaign-worlds">
                                        {eraWorlds.length === 1
                                            ? eraWorlds[0].name
                                            : `${eraWorlds.length} ${isFa ? 'تئاتر' : 'theaters available'}`
                                        }
                                    </span>
                                    <span className="nc-campaign-enter">
                                        {isFa ? 'ورود' : 'EXPLORE'}
                                    </span>
                                </div>
                            </div>
                        )
                    })}
                </div>
            ) : (
                <div className="nc-empty" style={{ padding: '4rem 2rem' }}>
                    <div className="nc-empty-icon">🗺️</div>
                    <div style={{ fontFamily: 'var(--font-game)', fontSize: '1rem', fontWeight: 800, letterSpacing: '0.08em', color: 'var(--nc-text-muted)' }}>
                        {isFa ? 'هیچ کمپین فعالی نیست' : 'NO ACTIVE CAMPAIGNS'}
                    </div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--nc-text-muted)' }}>
                        {isFa ? 'هیچ تئاتر عملیاتی در دسترس نیست' : 'No theaters available at this time'}
                    </div>
                </div>
            )}

            {/* ── Era Detail Drawer ── */}
            {selectedWorld && (
                <div className="nc-detail-overlay" onClick={() => setSelectedWorld(null)}>
                    <div
                        className="nc-detail-panel nc-scroll"
                        onClick={e => e.stopPropagation()}
                        style={{ borderTop: `3px solid ${selectedWorld.era.accent}` }}
                    >
                        <div className="nc-detail-top">
                            <div
                                className="nc-detail-bg"
                                style={{
                                    background: `radial-gradient(ellipse at 30% 20%, ${selectedWorld.era.glow} 0%, transparent 60%)`
                                }}
                            />
                            <button
                                className="nc-detail-close"
                                onClick={() => setSelectedWorld(null)}
                            >✕</button>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', position: 'relative', zIndex: 1 }}>
                                <span style={{ fontSize: '2.2rem' }}>{selectedWorld.era.icon}</span>
                                <div>
                                    <div style={{ fontFamily: 'var(--font-game)', fontSize: '1.15rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.04em', color: 'var(--nc-text)' }}>
                                        {isFa ? selectedWorld.era.nameFa : selectedWorld.era.name}
                                    </div>
                                    <div style={{ fontFamily: 'var(--font-display)', fontSize: '0.72rem', color: 'var(--nc-text-muted)', letterSpacing: '0.05em', marginTop: '0.15rem' }}>
                                        {selectedWorld.era.years}
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="nc-detail-grid" style={{ marginBottom: '1rem' }}>
                            <div className="nc-detail-stat">
                                <div className="nc-detail-stat-val" style={{ color: selectedWorld.era.accent }}>
                                    {selectedWorld.worlds.length}
                                </div>
                                <div className="nc-detail-stat-lbl">
                                    {isFa ? 'کمپین' : 'WORLDS'}
                                </div>
                            </div>
                            <div className="nc-detail-stat">
                                <div className="nc-detail-stat-val" style={{ color: 'var(--nc-text)' }}>
                                    {fmtCompact(selectedWorld.worlds.reduce((s, w) => s + (w.country_count || 0), 0))}
                                </div>
                                <div className="nc-detail-stat-lbl">
                                    {isFa ? 'ملت' : 'NATIONS'}
                                </div>
                            </div>
                            <div className="nc-detail-stat">
                                <div className="nc-detail-stat-val" style={{ color: '#35D07F' }}>
                                    {selectedWorld.worlds.filter(w => w.status === 'active' || !w.status).length}
                                </div>
                                <div className="nc-detail-stat-lbl">
                                    {isFa ? 'فعال' : 'ACTIVE'}
                                </div>
                            </div>
                        </div>

                        <div className="nc-detail-body">
                            <div className="nc-detail-desc">
                                {isFa ? selectedWorld.era.descriptionFa : selectedWorld.era.description}
                            </div>

                            <div className="nc-divider" />

                            <div style={{ fontFamily: 'var(--font-game)', fontSize: '0.78rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--nc-text-muted)' }}>
                                {isFa ? 'فهرست کمپین‌ها' : 'CAMPAIGN LIST'}
                            </div>

                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                                {selectedWorld.worlds.map(w => {
                                    const myCountry = myCountries.find(c => c.world_id === w.id)
                                    return (
                                        <div
                                            key={w.id}
                                            className="nc-row"
                                            style={{ cursor: 'pointer', borderRadius: '8px' }}
                                            onClick={() => navigate(getWorldLink(w.id))}
                                        >
                                            <div className="nc-row-body">
                                                <div className="nc-row-title">{w.name}</div>
                                                <div className="nc-row-desc">
                                                    {w.turn || 0} {isFa ? 'نوبت' : 'turns'} · {w.country_count || 0} {isFa ? 'ملت' : 'nations'}
                                                </div>
                                            </div>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                                                {myCountry && (
                                                    <span className="nc-badge cyan" style={{ fontSize: '0.6rem' }}>
                                                        ◆ {myCountry.name}
                                                    </span>
                                                )}
                                                <span className="nc-badge green">
                                                    {isFa ? 'فعال' : 'ACTIVE'}
                                                </span>
                                            </div>
                                        </div>
                                    )
                                })}
                            </div>

                            <div className="nc-detail-actions">
                                <button
                                    className="nc-btn nc-btn-primary"
                                    onClick={() => {
                                        const firstWorld = selectedWorld.worlds[0]
                                        navigate(getWorldLink(firstWorld.id))
                                    }}
                                >
                                    {isFa ? 'ورود به اولین کمپین' : 'ENTER FIRST CAMPAIGN'}
                                </button>
                                <button
                                    className="nc-btn"
                                    onClick={() => setSelectedWorld(null)}
                                >
                                    {isFa ? 'بستن' : 'CLOSE'}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}
