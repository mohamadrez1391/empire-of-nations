import { useState, useEffect, useMemo, useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import StrategyMap from '../map/core/StrategyMap'
import { fmtCompact, fmtMoney } from '../utils/format'

const FLAG_MAP = {
    'Ottoman Empire': '🏰', 'British Empire': '🇬🇧', 'France': '🇫🇷', 'Germany': '🇩🇪',
    'Russia': '🇷🇺', 'USSR': '☭', 'Austria-Hungary': '🏰', 'Italy': '🇮🇹',
    'USA': '🇺🇸', 'Japan': '🇯🇵', 'Serbia': '🇷🇸', 'Nazi Germany': '🏴',
    'United Kingdom': '🇬🇧', 'China': '🇨🇳', 'Poland': '🇵🇱', 'Turkey': '🇹🇷',
    'West Germany': '🇩🇪', 'India': '🇮🇳', 'Brazil': '🇧🇷', 'UK': '🇬🇧',
    'Iran': '🇮🇷', 'Iraq': '🇮🇶', 'Syria': '🇸🇾', 'Egypt': '🇪🇬',
    'Saudi Arabia': '🇸🇦', 'Israel': '🇮🇱', 'Pakistan': '🇵🇰', 'Afghanistan': '🇦🇫',
    'South Korea': '🇰🇷', 'North Korea': '🇰🇵', 'Vietnam': '🇻🇳', 'Thailand': '🇹🇭',
    'Indonesia': '🇮🇩', 'Australia': '🇦🇺', 'Canada': '🇨🇦', 'Mexico': '🇲🇽',
    'Argentina': '🇦🇷', 'Colombia': '🇨🇴', 'Chile': '🇨🇱', 'Peru': '🇵🇪',
    'Spain': '🇪🇸', 'Portugal': '🇵🇹', 'Netherlands': '🇳🇱', 'Belgium': '🇧🇪',
    'Sweden': '🇸🇪', 'Norway': '🇳🇴', 'Denmark': '🇩🇰', 'Finland': '🇫🇮',
    'Switzerland': '🇨🇭', 'Austria': '🇦🇹', 'Greece': '🇬🇷', 'Romania': '🇷🇴',
    'Ukraine': '🇺🇦', 'Belarus': '🇧🇾', 'Kazakhstan': '🇰🇿', 'Uzbekistan': '🇺🇿',
    'South Africa': '🇿🇦', 'Nigeria': '🇳🇬', 'Kenya': '🇰🇪', 'Ethiopia': '🇪🇹',
    'Morocco': '🇲🇦', 'Algeria': '🇩🇿', 'Libya': '🇱🇾', 'Tunisia': '🇹🇳',
    'Ireland': '🇮🇪', 'Czech Republic': '🇨🇿', 'Hungary': '🇭🇺', 'Slovakia': '🇸🇰',
    'Croatia': '🇭🇷', 'Bulgaria': '🇧🇬', 'Slovenia': '🇸🇮', 'Lithuania': '🇱🇹',
    'Latvia': '🇱🇻', 'Estonia': '🇪🇪', 'Georgia': '🇬🇪', 'Armenia': '🇦🇲',
    'Azerbaijan': '🇦🇿', 'Turkmenistan': '🇹🇲', 'Kyrgyzstan': '🇰🇬', 'Tajikistan': '🇹🇯',
    'Mongolia': '🇲🇳', 'Nepal': '🇳🇵', 'Bangladesh': '🇧🇩', 'Sri Lanka': '🇱🇰',
    'Myanmar': '🇲🇲', 'Cambodia': '🇰🇭', 'Laos': '🇱🇦', 'Malaysia': '🇲🇾',
    'Philippines': '🇵🇭', 'Singapore': '🇸🇬', 'Taiwan': '🇹🇼', 'New Zealand': '🇳🇿',
    'Cuba': '🇨🇺', 'Jamaica': '🇯🇲', 'Panama': '🇵🇦', 'Venezuela': '🇻🇪',
    'Ecuador': '🇪🇨', 'Bolivia': '🇧🇴', 'Paraguay': '🇵🇾', 'Uruguay': '🇺🇾',
    'Guatemala': '🇬🇹', 'Honduras': '🇭🇳', 'El Salvador': '🇸🇻', 'Nicaragua': '🇳🇮',
    'Costa Rica': '🇨🇷', 'Dominican Republic': '🇩🇴', 'Haiti': '🇭🇹', 'Iceland': '🇮🇸',
    'Luxembourg': '🇱🇺', 'Malta': '🇲🇹', 'Cyprus': '🇨🇾', 'Somalia': '🇸🇴',
    'Sudan': '🇸🇩', 'Chad': '🇹🇩', 'Niger': '🇳🇪', 'Mali': '🇲🇱',
    'Cameroon': '🇨🇲', 'Ghana': '🇬🇭', 'Tanzania': '🇹🇿', 'Uganda': '🇺🇬',
    'Congo': '🇨🇩', 'Angola': '🇦🇴', 'Mozambique': '🇲🇿', 'Zimbabwe': '🇿🇼',
    'Namibia': '🇳🇦', 'Madagascar': '🇲🇬', 'Brunei': '🇧🇳', 'East Timor': '🇹🇱',
    'Maldives': '🇲🇻', 'Bhutan': '🇧🇹',
}

const RAIL_ITEMS = [
    { id: 'overview', icon: '👑', label: 'Overview', labelFa: 'نمای کلی' },
    { id: 'military', icon: '⚔️', label: 'Military', labelFa: 'نظامی', route: '/military' },
    { id: 'shop', icon: '🛒', label: 'Mil. Shop', labelFa: 'فروشگاه', route: '/military', tab: 'shop' },
    { id: 'attack', icon: '🗡️', label: 'Attack', labelFa: 'حمله', route: '/military', tab: 'forces' },
    { id: 'economy', icon: '📊', label: 'Economy', labelFa: 'اقتصاد', route: '/economy' },
    { id: 'buildings', icon: '🏛️', label: 'Buildings', labelFa: 'ساختمان', route: '/economy', tab: 'buildings' },
    { id: 'diplomacy', icon: '🕊️', label: 'Diplomacy', labelFa: 'دیپلماسی', route: '/diplomacy' },
    { id: 'technology', icon: '🔬', label: 'Technology', labelFa: 'فناوری', route: '/technology' },
    { id: 'intelligence', icon: '👁️', label: 'Intelligence', labelFa: 'اطلاعات', route: '/intelligence' },
]

const NOTIF_ICONS = {
    attack: { icon: '⚔️', color: '#FF5364' },
    war: { icon: '🔥', color: '#FF5364' },
    diplomacy: { icon: '🕊️', color: '#3B82F6' },
    trade: { icon: '💰', color: '#FFB547' },
    event: { icon: '📰', color: '#A78BFA' },
    default: { icon: '📡', color: '#AFC4D0' },
}

export default function Dashboard({ user }) {
    const { t, i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()
    const [countries, setCountries] = useState([])
    const [worlds, setWorlds] = useState([])
    const [stats, setStats] = useState({})
    const [loading, setLoading] = useState(true)
    const [offlineIncome, setOfflineIncome] = useState(null)
    const [notifications, setNotifications] = useState([])
    const [activeRail, setActiveRail] = useState('overview')
    const [selectedCountry, setSelectedCountry] = useState(null)
    const [selectedProvince, setSelectedProvince] = useState(null)
    const [mapData, setMapData] = useState(null)
    const [mapError, setMapError] = useState(null)

    useEffect(() => {
        Promise.all([
            api.getCountries(`owner_id=${user.id}`),
            api.getWorlds(),
            api.getUserStats(),
        ]).then(([c, w, s]) => {
            const myCountries = Array.isArray(c) ? c : (c.items || [])
            setCountries(myCountries)
            setWorlds(Array.isArray(w) ? w : (w.items || []))
            setStats(s || {})
            if (myCountries.length > 0) setSelectedCountry(myCountries[0])
            myCountries.forEach(country => {
                api.collectOfflineIncome(country.id).then(res => {
                    if (res && res.total_collected > 0) setOfflineIncome(res)
                }).catch(() => {})
            })
        }).catch(() => {}).finally(() => setLoading(false))
    }, [])

    // Live game state for the map layer: ownership, garrisons, contested
    // provinces and the leaderboard. Refetched when the player switches
    // country so the map always reflects the world they are actually in.
    useEffect(() => {
        const worldId = selectedCountry?.world_id
        if (!worldId) return
        let cancelled = false
        api.getWorldMap(worldId)
            .then(data => { if (!cancelled) { setMapData(data); setMapError(null) } })
            .catch(err => { if (!cancelled) setMapError(err.message || 'Failed to load map state') })
        return () => { cancelled = true }
    }, [selectedCountry?.world_id])

    useEffect(() => {
        const fetchNotifications = async () => {
            try {
                const res = await api.getNotifications?.()
                if (res && Array.isArray(res)) {
                    setNotifications(res.slice(0, 8))
                } else {
                    setNotifications(generateFallbackNotifications())
                }
            } catch {
                setNotifications(generateFallbackNotifications())
            }
        }
        fetchNotifications()
    }, [countries, stats])

    function generateFallbackNotifications() {
        const items = []
        if (countries.length > 0) {
            items.push({
                id: 'welcome', type: 'event',
                title: isFa ? 'خوش آمدید!' : 'Welcome, Commander!',
                message: isFa ? `${countries.length} کشور تحت فرمان شماست` : `${countries.length} nation${countries.length !== 1 ? 's' : ''} under your command`,
                time: isFa ? 'اکنون' : 'Now',
            })
        }
        if ((stats.total_wars || 0) > 0) {
            items.push({
                id: 'war-alert', type: 'war',
                title: isFa ? 'جنگ فعال' : 'WAR ACTIVE',
                message: isFa ? `${stats.total_wars} جنگ در جریان` : `${stats.total_wars} active war${stats.total_wars !== 1 ? 's' : ''}`,
                time: isFa ? 'فعال' : 'Active',
            })
        }
        items.push(
            { id: 'intel-1', type: 'diplomacy', title: isFa ? 'گزارش اطلاعاتی' : 'Intelligence Report', message: isFa ? 'وضعیت جهانی در حال تغییر' : 'Global situation is shifting', time: '5m ago' },
            { id: 'trade-1', type: 'trade', title: isFa ? 'تجارت جدید' : 'Trade Route Available', message: isFa ? 'مسیر تجاری جدید شناسایی شد' : 'New trade route identified', time: '12m ago' },
        )
        return items
    }

    const myCountries = countries
    const activeWorlds = useMemo(() => (Array.isArray(worlds) ? worlds : []), [worlds])
    const totalMilitary = myCountries.reduce((s, c) => s + (c.military_power || 0), 0)
    const totalTreasury = myCountries.reduce((s, c) => s + (c.treasury || 0), 0)

    const mapWorldId = useMemo(() => {
        if (selectedCountry) return selectedCountry.world_id
        if (myCountries.length > 0) return myCountries[0].world_id
        return activeWorlds.length > 0 ? activeWorlds[0].id : null
    }, [selectedCountry, myCountries, activeWorlds])

    const handleMapCountryClick = useCallback((country) => {
        if (country) {
            setSelectedProvince(country)
        }
    }, [])

    if (loading) return <div className="loading-screen"><div className="spinner" /></div>

    const currentTurn = activeWorlds.length > 0 ? (activeWorlds[0].turn || 1) : 1
    const currentSeason = ['Spring', 'Summer', 'Autumn', 'Winter'][currentTurn % 4]
    const currentYear = 2027 + Math.floor(currentTurn / 4)

    const resources = [
        { icon: '💰', label: 'Gold', val: fmtMoney(totalTreasury), rate: `+${fmtMoney(Math.floor(totalTreasury * 0.05))}`, up: true },
        { icon: '🌾', label: 'Pop', val: fmtCompact(myCountries.reduce((s, c) => s + (c.population || 4200000), 0)), rate: `+${fmtCompact(Math.floor(myCountries.length * 2100))}`, up: true },
        { icon: '⛏️', label: 'Prod', val: fmtCompact(Math.floor(totalMilitary * 0.6)), rate: `+${fmtCompact(Math.floor(totalMilitary * 0.08))}`, up: true },
        { icon: '🛢️', label: 'Oil', val: fmtCompact(Math.floor(myCountries.length * 1200)), rate: `-${fmtCompact(Math.floor(myCountries.length * 200))}`, up: false },
        { icon: '🔬', label: 'Tech', val: fmtCompact(Math.floor(myCountries.length * 840)), rate: `+${fmtCompact(Math.floor(myCountries.length * 84))}`, up: true },
        { icon: '💜', label: 'Cult', val: fmtCompact(Math.floor(myCountries.length * 320)), rate: `+${fmtCompact(Math.floor(myCountries.length * 32))}`, up: true },
    ]

    const militaryUnits = [
        { icon: '🎖️', name: isFa ? 'پیاده‌نظام' : 'Infantry', count: Math.floor(totalMilitary * 0.4) },
        { icon: '🛡️', name: isFa ? 'زرهی' : 'Armor', count: Math.floor(totalMilitary * 0.25) },
        { icon: '💣', name: isFa ? 'توپخانه' : 'Artillery', count: Math.floor(totalMilitary * 0.2) },
        { icon: '⚓', name: isFa ? 'نیروی دریایی' : 'Navy', count: Math.floor(totalMilitary * 0.15) },
    ]

    const prov = selectedProvince || selectedCountry

    return (
        <div className="cc-shell">
            {/* ═══ MAP IS THE FULL-SCREEN BACKGROUND ═══ */}
            <div className="cc-map-bg">
                {mapData
                    ? <StrategyMap
                        worldId={selectedCountry?.world_id}
                        mapData={mapData}
                        playerCountry={selectedCountry}
                        selectedCountry={selectedCountry?.name || null}
                        onSelectCountry={(c) => {
                            if (c && c.name) {
                                const match = countries.find(ct => ct.name === c.name)
                                if (match) setSelectedCountry(match)
                            }
                        }}
                        onSelectProvince={(p) => {
                            if (p) setSelectedProvince(p)
                        }}
                        onHoverCountry={() => {}}
                      />
                    : (
                        <div className="cc-map-empty">
                            <span className="cc-map-empty-icon">🌍</span>
                            <span>{isFa ? 'در حال بارگذاری نقشه...' : 'Loading map...'}</span>
                        </div>
                    )
                }
            </div>

            {/* ═══ ALL UI FLOATS OVER THE MAP ═══ */}

            {/* ── TOP HUD: floating strip ── */}
            <div className="cc-hud-top">
                <div className="cc-hud-brand">
                    <div className="cc-hud-crown">👑</div>
                    <span className="cc-hud-title">NATIONCRAFT</span>
                </div>

                <div className="cc-hud-turn">
                    <span className="cc-hud-turn-num">TURN {currentTurn}</span>
                    <span className="cc-hud-turn-date">{currentSeason} {currentYear}</span>
                </div>

                <div className="cc-hud-resources">
                    {resources.map((r, i) => (
                        <div key={i} className="cc-hud-res">
                            <span className="cc-hud-res-icon">{r.icon}</span>
                            <div className="cc-hud-res-data">
                                <span className="cc-hud-res-val">{r.val}</span>
                                <span className={`cc-hud-res-rate ${r.up ? 'up' : 'down'}`}>{r.rate}</span>
                            </div>
                        </div>
                    ))}
                </div>

                <div className="cc-hud-actions">
                    <button className="cc-hud-btn" title={isFa ? 'تنظیمات' : 'Settings'} onClick={() => navigate('/profile')}>⚙️</button>
                    <button className="cc-hud-btn" title={isFa ? 'اعلان‌ها' : 'Notifications'}>
                        🔔
                        {notifications.length > 0 && <span className="cc-hud-notif">{notifications.length}</span>}
                    </button>
                </div>
            </div>

            {/* ── LEFT RAIL: floating vertical icons ── */}
            <nav className="cc-hud-rail">
                {RAIL_ITEMS.map(item => (
                    <button
                        key={item.id}
                        className={`cc-hud-rail-btn ${activeRail === item.id ? 'active' : ''}`}
                        onClick={() => {
                            setActiveRail(item.id)
                            if (item.route) navigate(item.route)
                        }}
                        title={isFa ? item.labelFa : item.label}
                    >
                        <span className="cc-hud-rail-icon">{item.icon}</span>
                        <span className="cc-hud-rail-label">{isFa ? item.labelFa : item.label}</span>
                    </button>
                ))}
            </nav>

            {/* ── COUNTRY IDENTITY: floating upper-left ── */}
            {prov && (
                <div className="cc-hud-country">
                    <div className="cc-hud-country-flag">
                        {FLAG_MAP[prov.name] || prov.flag || '🏴'}
                    </div>
                    <div className="cc-hud-country-info">
                        <div className="cc-hud-country-name">{prov.name}</div>
                        <div className="cc-hud-country-sub">
                            {isFa ? 'پایتخت' : 'Capital'} · Pop {fmtCompact(prov.population || 4200000)} · 💰{fmtMoney(prov.treasury || 0)}
                        </div>
                    </div>
                    <div className="cc-hud-country-stats">
                        <div className="cc-hud-stat">
                            <span className="cc-hud-stat-label">Loyalty</span>
                            <span className="cc-hud-stat-val">{prov.approval || 78}%</span>
                        </div>
                        <div className="cc-hud-stat">
                            <span className="cc-hud-stat-label">Defense</span>
                            <span className="cc-hud-stat-val">{fmtCompact(prov.military_power || 0)}</span>
                        </div>
                    </div>
                </div>
            )}

            {/* ── OBJECTIVE: floating upper-right ── */}
            <div className="cc-hud-objective">
                <div className="cc-hud-obj-head">
                    <span>⚡</span> {isFa ? 'هدف' : 'OBJECTIVE'}
                </div>
                <div className="cc-hud-obj-body">
                    <div className="cc-hud-obj-title">🛡️ {isFa ? 'دفاع از سرزمین' : 'Defend Your Province'}</div>
                    <div className="cc-hud-obj-desc">{isFa ? 'سرزمین خود را برای ۵ نوبت حفظ کنید' : 'Hold the province for 5 more turns'}</div>
                    <div className="cc-hud-bar">
                        <div className="cc-hud-bar-fill" style={{ width: '60%' }} />
                    </div>
                    <div className="cc-hud-bar-label">60%</div>
                </div>
            </div>

            {/* ── EVENTS: floating right side ── */}
            <div className="cc-hud-events">
                <div className="cc-hud-events-head">
                    <span>🔥</span> {isFa ? 'رویدادها' : 'EVENTS'}
                </div>
                <div className="cc-hud-events-list">
                    {notifications.length === 0 && (
                        <div className="cc-hud-ev-empty">{isFa ? 'رویدادی نیست' : 'No events'}</div>
                    )}
                    {notifications.slice(0, 4).map((n, i) => {
                        const s = NOTIF_ICONS[n.type] || NOTIF_ICONS.default
                        return (
                            <div key={n.id || i} className="cc-hud-ev">
                                <span className="cc-hud-ev-ico" style={{ background: s.color + '22', color: s.color }}>{s.icon}</span>
                                <div className="cc-hud-ev-body">
                                    <div className="cc-hud-ev-title">{n.title}</div>
                                    <div className="cc-hud-ev-desc">{n.message}</div>
                                </div>
                            </div>
                        )
                    })}
                </div>
            </div>

            {/* ── MILITARY HUD: floating lower-left ── */}
            <div className="cc-hud-military">
                <div className="cc-hud-mil-head">
                    <span>⚔️</span> {isFa ? 'نظامی' : 'MILITARY'}
                </div>
                <div className="cc-hud-mil-list">
                    {militaryUnits.map((u, i) => (
                        <div key={i} className="cc-hud-mil-row">
                            <span className="cc-hud-mil-icon">{u.icon}</span>
                            <span className="cc-hud-mil-name">{u.name}</span>
                            <span className="cc-hud-mil-count">{fmtCompact(u.count)}</span>
                        </div>
                    ))}
                </div>
            </div>

            {/* ── BOTTOM COMMAND DECK: floating at bottom ── */}
            <div className="cc-hud-deck">
                <div className="cc-hud-deck-player">
                    <div className="cc-hud-deck-portrait">
                        {selectedCountry ? (FLAG_MAP[selectedCountry.name] || selectedCountry.flag || '👑') : '👑'}
                    </div>
                    <div className="cc-hud-deck-name">
                        {selectedCountry ? selectedCountry.name : (isFa ? 'بدون کشور' : 'No Nation')}
                    </div>
                </div>

                <div className="cc-hud-deck-commands">
                    <button className="cc-hud-deck-btn" title={isFa ? 'حمله' : 'Attack'} onClick={() => navigate('/military')}>
                        <span className="cc-hud-deck-btn-icon">🗡️</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'حمله' : 'ATTACK'}</span>
                    </button>
                    <button className="cc-hud-deck-btn" title={isFa ? 'فروشگاه نظامی' : 'Mil. Shop'} onClick={() => navigate('/military')}>
                        <span className="cc-hud-deck-btn-icon">🛒</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'فروشگاه' : 'SHOP'}</span>
                    </button>
                    <button className="cc-hud-deck-btn" title={isFa ? 'ساختمان‌ها' : 'Build'} onClick={() => navigate('/economy')}>
                        <span className="cc-hud-deck-btn-icon">🏛️</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'ساختمان' : 'BUILD'}</span>
                    </button>
                    <button className="cc-hud-deck-btn" title={isFa ? 'نظامی' : 'Military'} onClick={() => navigate('/military')}>
                        <span className="cc-hud-deck-btn-icon">⚔️</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'نظامی' : 'MILITARY'}</span>
                    </button>
                    <button className="cc-hud-deck-btn primary" title={isFa ? 'فرمان' : 'Orders'} onClick={() => selectedCountry && navigate(`/countries/${selectedCountry.id}`)}>
                        <span className="cc-hud-deck-btn-icon">👑</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'فرمان' : 'ORDERS'}</span>
                    </button>
                    <button className="cc-hud-deck-btn" title={isFa ? 'دیپلماسی' : 'Diplomacy'} onClick={() => navigate('/diplomacy')}>
                        <span className="cc-hud-deck-btn-icon">🕊️</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'دیپلماسی' : 'DIPLOMACY'}</span>
                    </button>
                    <button className="cc-hud-deck-btn" title={isFa ? 'فناوری' : 'Technology'} onClick={() => navigate('/technology')}>
                        <span className="cc-hud-deck-btn-icon">🔬</span>
                        <span className="cc-hud-deck-btn-label">{isFa ? 'فناوری' : 'TECH'}</span>
                    </button>
                </div>
            </div>

            {/* ── PROVINCE INSPECTOR: appears on map click ── */}
            {selectedProvince && (
                <div className="cc-hud-inspector">
                    <div className="cc-hud-insp-head">
                        <span>🏰</span> {selectedProvince.name || selectedProvince.country}
                        <button className="cc-hud-insp-close" onClick={() => setSelectedProvince(null)}>✕</button>
                    </div>
                    <div className="cc-hud-insp-body">
                        {selectedProvince.country && (
                            <div className="cc-hud-insp-row">
                                <span>🏴</span><span>{isFa ? 'کشور' : 'Country'}</span>
                                <span className="cc-hud-insp-val">{selectedProvince.country}</span>
                            </div>
                        )}
                        {selectedProvince.name && (
                            <div className="cc-hud-insp-row">
                                <span>📍</span><span>{isFa ? 'استان' : 'Province'}</span>
                                <span className="cc-hud-insp-val">{selectedProvince.name}</span>
                            </div>
                        )}
                        <div className="cc-hud-insp-row" style={{ marginTop: 8, justifyContent: 'center' }}>
                            <Link
                                to={selectedProvince.country ? `/countries?name=${encodeURIComponent(selectedProvince.country)}` : '/worlds'}
                                className="gbtn"
                                style={{ fontSize: 11, padding: '6px 16px' }}
                            >
                                {isFa ? 'مشاهده کشور' : 'VIEW NATION'}
                            </Link>
                        </div>
                    </div>
                </div>
            )}

            {/* ── OFFLINE INCOME TOAST ── */}
            {offlineIncome && (
                <div className="cc-hud-toast">
                    <span>💰</span>
                    <span>{isFa ? 'درآمد آفلاین:' : 'OFFLINE:'}</span>
                    <span className="cc-hud-toast-val">{fmtMoney(offlineIncome.total_collected)}</span>
                </div>
            )}
        </div>
    )
}
