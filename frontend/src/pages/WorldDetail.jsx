import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'

const safeToFixed = (val, digits = 0) => (val != null ? Number(val).toFixed(digits) : '0')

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

const FLAG_COLORS = {
    'Turkey': '#e30a17', 'France': '#002395', 'Germany': '#000000', 'Italy': '#008C45',
    'UK': '#012169', 'Russia': '#0039A6', 'USA': '#3C3B6E', 'China': '#DE2910',
    'Japan': '#BC002D', 'Brazil': '#009739', 'India': '#FF9933', 'Iran': '#239F40',
    'Iraq': '#CE1126', 'Egypt': '#CE1126', 'Israel': '#0038B8', 'Pakistan': '#01411C',
    'South Korea': '#003478', 'Australia': '#00008B', 'Canada': '#FF0000', 'Mexico': '#006847',
    'Spain': '#AA151B', 'Greece': '#0D5EAF', 'Poland': '#DC143C', 'Ukraine': '#005BBB',
    'Sweden': '#006AA7', 'Norway': '#BA0C2F',
}

function CountryFlag({ name, size = 'md' }) {
    const emoji = FLAG_MAP[name]
    const color = FLAG_COLORS[name] || '#c9a84c'
    const code = name.substring(0, 2).toUpperCase()
    const sizes = { sm: 36, md: 56, lg: 80 }
    const px = sizes[size] || 56
    const fontSize = size === 'sm' ? '0.65rem' : size === 'lg' ? '1rem' : '0.8rem'

    if (emoji) {
        return (
            <div style={{
                width: px, height: px, borderRadius: px * 0.28,
                background: `linear-gradient(135deg, ${color}15, ${color}08)`,
                border: `1px solid ${color}30`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: px * 0.5,
                filter: `drop-shadow(0 0 12px ${color}30)`,
            }}>{emoji}</div>
        )
    }
    return (
        <div style={{
            width: px, height: px, borderRadius: px * 0.28,
            background: `linear-gradient(135deg, ${color}20, ${color}08)`,
            border: `1px solid ${color}35`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontFamily: "'Cinzel','Orbitron',serif",
            fontSize, fontWeight: 900, color,
            textShadow: `0 0 15px ${color}50`,
            letterSpacing: '0.05em',
        }}>{code}</div>
    )
}

const GOVT_LABELS = {
    republic: { en: 'Republic', fa: 'جمهوری' },
    monarchy: { en: 'Monarchy', fa: 'پادشاهی' },
    dictatorship: { en: 'Dictatorship', fa: 'دیکتاتوری' },
    theocracy: { en: 'Theocracy', fa: 'تئوکراسی' },
}

export default function WorldDetail({ user }) {
    const { t, i18n } = useTranslation()
    const { id } = useParams()
    const navigate = useNavigate()
    const [world, setWorld] = useState(null)
    const [countries, setCountries] = useState([])
    const [events, setEvents] = useState([])
    const [combatLogs, setCombatLogs] = useState([])
    const [loading, setLoading] = useState(true)
    const [tab, setTab] = useState('countries')
    const [claiming, setClaiming] = useState(null)

    const loadData = () => {
        return Promise.all([api.getWorld(id), api.getCountries(`world_id=${id}`), api.getWorldEvents(id), api.getWorldCombatLogs(id)])
            .then(([w, c, e, cl]) => {
                setWorld(w)
                const countryList = Array.isArray(c) ? c : (c.items || [])
                setCountries(countryList)
                setEvents(Array.isArray(e) ? e : (e.items || []))
                setCombatLogs(Array.isArray(cl) ? cl : (cl.items || []))
                // Check if user already has a country in this world
                const uid = user ? Number(user.id) : null
                const owned = countryList.find(co => co.owner_id != null && Number(co.owner_id) === uid)
                setMyCountryState(owned || null)
            })
    }

    const [myCountryState, setMyCountryState] = useState(null)

    const userId = user ? Number(user.id) : null

    useEffect(() => {
        loadData().then(() => {
            // If user already has a country in this world, redirect to country page
            const uid = user ? Number(user.id) : null
            if (uid) {
                api.getCountries(`world_id=${id}`).then(res => {
                    const countries = Array.isArray(res) ? res : (res.items || [])
                    const myCountry = countries.find(c => c.owner_id != null && Number(c.owner_id) === uid)
                    if (myCountry) navigate(`/countries/${myCountry.id}`, { replace: true })
                }).catch(() => {})
            }
        }).finally(() => setLoading(false))
    }, [id])

    const handleAdvance = async () => {
        try {
            await api.advanceWorld(id)
            await loadData()
        } catch (err) { alert(err.message) }
    }

    const handleClaim = async (countryId) => {
        setClaiming(countryId)
        try {
            await api.claimCountry(countryId)
            // Immediately update local state
            const claimed = countries.find(c => c.id === countryId)
            if (claimed) setMyCountryState({ ...claimed, owner_id: userId, status: 'taken' })
            await loadData()
        } catch (err) { alert(err.message) }
        setClaiming(null)
    }

    if (loading) return <div className="loading-screen"><div className="spinner" /></div>
    if (!world) return <div className="page"><h1>{t('common.error')}</h1></div>

    const myCountry = myCountryState
    const hasCountryInWorld = myCountry != null
    const availableCountries = countries.filter(c => !c.owner_id)
    const takenCountries = countries.filter(c => c.owner_id)

    const getCountryName = (cid) => countries.find(c => c.id === cid)?.name || `#${cid}`

    return (
        <div className="page" style={{ animation: 'fadeIn 0.4s ease' }}>
            {/* World Header - Game Style */}
            <div style={{
                background: 'linear-gradient(135deg, #0e1019 0%, #1a1c2e 50%, #0e1019 100%)',
                border: '1px solid rgba(212,168,67,0.3)',
                borderRadius: 'var(--radius-lg)',
                padding: '2rem 2.5rem',
                marginBottom: '1.5rem',
                position: 'relative',
                overflow: 'hidden',
            }}>
                <div style={{ position: 'absolute', top: 0, right: 0, width: '200px', height: '200px', background: 'radial-gradient(circle, rgba(212,168,67,0.08) 0%, transparent 70%)', pointerEvents: 'none' }} />
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                    <div>
                        <h1 style={{ fontFamily: 'var(--font-game)', color: 'var(--gold)', fontSize: '1.8rem', marginBottom: '0.5rem' }}>{world.name}</h1>
                        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                            <span className="badge badge-success">
                                {i18n.language === 'fa' ? '🟢 فعال' : '🟢 Active'}
                            </span>
                            <span className="badge">{world.era}</span>
                            {world.start_year && <span className="badge">📅 {world.start_year}{world.end_year ? `–${world.end_year}` : ''}</span>}
                            <span className="badge">🔄 {i18n.language === 'fa' ? 'نوبت' : 'Turn'} {world.turn}</span>
                            <span className="badge">👥 {countries.length} {i18n.language === 'fa' ? 'کشور' : 'countries'}</span>
                            <span className="badge">🕐 {world.game_start_hour || 9}:00 - {world.game_end_hour || 3}:00</span>
                            <span className="badge">⏱ {world.hours_per_day || 3}h/day</span>
                            <span className="badge">📅 {world.total_days || 4} {i18n.language === 'fa' ? 'روز' : 'days'}</span>
                        </div>
                        {world.description && (
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginTop: '0.75rem', maxWidth: '640px', lineHeight: 1.6 }}>{world.description}</p>
                        )}
                        {Array.isArray(world.major_powers) && world.major_powers.length > 0 && (
                            <div style={{ marginTop: '0.6rem', display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
                                <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{i18n.language === 'fa' ? '🏛 قدرت‌های بزرگ:' : '🏛 Major Powers:'}</span>
                                {world.major_powers.map((mp, i) => (
                                    <span key={i} className="badge badge-warning" style={{ fontSize: '0.72rem' }}>{mp}</span>
                                ))}
                            </div>
                        )}
                    </div>
                    {user?.is_superuser && (
                        <button className="btn btn-primary btn-game" onClick={handleAdvance}>
                            ⏭ {i18n.language === 'fa' ? 'پیشرفت نوبت' : 'Advance Turn'}
                        </button>
                    )}
                </div>
            </div>

            {/* World Status Banner */}
            {false && (
                <div className="dash-card" style={{ marginBottom: '1.5rem', border: '2px solid var(--danger)', textAlign: 'center', padding: '2rem' }}>
                    <h2 style={{ color: 'var(--danger)', marginBottom: '0.5rem' }}>
                        {i18n.language === 'fa' ? 'بازی تمام شد!' : 'Game Over!'}
                    </h2>
                    <p style={{ color: 'var(--text-secondary)' }}>
                        {i18n.language === 'fa' ? 'این دنیا دیگر فعال نیست' : 'This world is no longer active'}
                    </p>
                </div>
            )}

            {/* Claim Country Section */}
            {user && !hasCountryInWorld && availableCountries.length > 0 && (
                <div className="dash-card" style={{ marginBottom: '1.5rem', border: '2px solid var(--gold)' }}>
                    <h3 style={{ color: 'var(--gold)', marginBottom: '0.75rem' }}>
                        {i18n.language === 'fa' ? 'یک کشور انتخاب کنید!' : 'Pick Your Country!'}
                    </h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem', fontSize: '0.9rem' }}>
                        {i18n.language === 'fa'
                            ? `${availableCountries.length} کشور در انتظار بازیکن هستند`
                            : `${availableCountries.length} countries are waiting for a player`}
                    </p>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '0.75rem' }}>
                        {availableCountries.map(c => (
                            <div key={c.id} style={{ padding: '1rem', background: 'var(--bg-input)', borderRadius: 'var(--radius)', border: '1px solid var(--border)', transition: 'all 0.2s' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                                    <span style={{ fontSize: '1.5rem' }}>{FLAG_MAP[c.name] || '🏴'}</span>
                                    <div>
                                        <div style={{ fontWeight: 700, color: 'var(--gold)' }}>{c.name}</div>
                                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{GOVT_LABELS[c.government_type]?.[i18n.language] || c.government_type}</div>
                                    </div>
                                </div>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.25rem', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.75rem' }}>
                                    <span>👥 {(c.population || 0).toLocaleString()}</span>
                                    <span>💰 ${(c.treasury || 0).toLocaleString()}</span>
                                    <span>⚔️ {(c.military_power || 0).toLocaleString()}</span>
                                    <span>🏛 Lv.{c.technology_level || 1}</span>
                                </div>
                                <button className="btn btn-primary btn-full" disabled={claiming === c.id} onClick={() => handleClaim(c.id)}>
                                    {claiming === c.id ? t('common.loading') : (i18n.language === 'fa' ? 'انتخاب این کشور' : 'Claim This Country')}
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* My Country Banner */}
            {myCountry && (
                <Link to={`/countries/${myCountry.id}`} style={{
                    display: 'block', marginBottom: '1.5rem',
                    padding: '1.5rem 2rem',
                    background: 'linear-gradient(135deg, rgba(201,168,76,0.1) 0%, rgba(8,8,20,0.5) 100%)',
                    backdropFilter: 'blur(20px)',
                    WebkitBackdropFilter: 'blur(20px)',
                    border: '1px solid rgba(201,168,76,0.3)',
                    borderRadius: '20px',
                    textDecoration: 'none',
                    color: '#e8e8f0',
                    transition: 'all 0.4s',
                    position: 'relative',
                    overflow: 'hidden',
                }}>
                    <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,0.5), transparent)' }} />
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1.2rem' }}>
                        <CountryFlag name={myCountry.name} size="lg" />
                        <div style={{ flex: 1 }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.3rem' }}>
                                <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", color: '#c9a84c', margin: 0, fontSize: '1.1rem', fontWeight: 800 }}>{myCountry.name}</h3>
                                <span style={{ fontSize: '0.6rem', fontWeight: 700, padding: '0.2rem 0.5rem', borderRadius: '6px', background: 'rgba(201,168,76,0.12)' }}>👑</span>
                            </div>
                            <div style={{ display: 'flex', gap: '1rem', color: '#6a6a90', fontSize: '0.8rem' }}>
                                <span>💰 ${safeToFixed(myCountry.treasury)}</span>
                                <span>⚔️ {myCountry.military_power || 0}</span>
                                <span>👍 {safeToFixed(myCountry.public_approval)}%</span>
                                <span>🏛️ Lv.{myCountry.technology_level || 1}</span>
                            </div>
                        </div>
                        <span style={{ color: '#c9a84c', fontSize: '1.5rem', opacity: 0.6 }}>→</span>
                    </div>
                </Link>
            )}

            {/* Tabs */}
            <div className="tabs">
                <button className={`tab ${tab === 'countries' ? 'active' : ''}`} onClick={() => setTab('countries')}>
                    {i18n.language === 'fa' ? `کشورها (${countries.length})` : `Countries (${countries.length})`}
                </button>
                <button className={`tab ${tab === 'events' ? 'active' : ''}`} onClick={() => setTab('events')}>
                    {t('world.events')}
                </button>
                <button className={`tab ${tab === 'combat' ? 'active' : ''}`} onClick={() => setTab('combat')}>
                    {t('admin.combat_logs')}
                </button>
            </div>

            {/* Countries Tab */}
            {tab === 'countries' && (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1rem' }}>
                    {countries.map((c, i) => {
                        const isMine = Number(c.owner_id) === userId
                        const flagEmoji = FLAG_MAP[c.name] || '🏴'
                        return (
                        <Link key={c.id} to={`/countries/${c.id}`} style={{
                            display: 'block',
                            padding: '1.5rem',
                            background: isMine
                                ? 'linear-gradient(135deg, rgba(201,168,76,0.08) 0%, rgba(8,8,20,0.5) 100%)'
                                : 'rgba(8,8,20,0.45)',
                            backdropFilter: 'blur(15px)',
                            WebkitBackdropFilter: 'blur(15px)',
                            border: isMine ? '1px solid rgba(201,168,76,0.3)' : '1px solid rgba(201,168,76,0.06)',
                            borderRadius: '18px',
                            textDecoration: 'none',
                            color: '#e8e8f0',
                            transition: 'all 0.4s cubic-bezier(.175,.885,.32,1.275)',
                            animation: `fadeIn 0.3s ease ${i * 0.05}s both`,
                            position: 'relative',
                            overflow: 'hidden',
                        }}
                        onMouseOver={e => { e.currentTarget.style.transform = 'translateY(-6px)'; e.currentTarget.style.boxShadow = '0 20px 50px rgba(0,0,0,0.4), 0 0 30px rgba(201,168,76,0.08)'; e.currentTarget.style.borderColor = 'rgba(201,168,76,0.4)' }}
                        onMouseOut={e => { e.currentTarget.style.transform = 'none'; e.currentTarget.style.boxShadow = 'none'; e.currentTarget.style.borderColor = isMine ? 'rgba(201,168,76,0.3)' : 'rgba(201,168,76,0.06)' }}>
                            {/* Top glow line */}
                            <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,0.3), transparent)' }} />

                            {/* Country Header */}
                            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                                <CountryFlag name={c.name} size="md" />
                                <div style={{ flex: 1 }}>
                                    <div style={{ fontWeight: 800, fontSize: '1rem', fontFamily: "'Cinzel','Vazirmatn',serif", color: '#c9a84c', letterSpacing: '0.02em' }}>{c.name}</div>
                                    <div style={{ fontSize: '0.7rem', color: '#5a5a80', marginTop: '0.15rem' }}>{GOVT_LABELS[c.government_type]?.[i18n.language] || c.government_type}</div>
                                </div>
                            </div>

                            {/* Badges */}
                            <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
                                {isMine && <span style={{ fontSize: '0.6rem', fontWeight: 700, padding: '0.2rem 0.5rem', borderRadius: '6px', background: 'rgba(201,168,76,0.12)', color: '#c9a84c' }}>👑 {i18n.language === 'fa' ? 'مال شما' : 'Yours'}</span>}
                                {c.owner_id && !isMine && <span style={{ fontSize: '0.6rem', fontWeight: 600, padding: '0.2rem 0.5rem', borderRadius: '6px', background: 'rgba(100,100,120,0.15)', color: '#6a6a90' }}>{i18n.language === 'fa' ? 'اشغال شده' : 'Taken'}</span>}
                                {!c.owner_id && <span style={{ fontSize: '0.6rem', fontWeight: 600, padding: '0.2rem 0.5rem', borderRadius: '6px', background: 'rgba(66,201,176,0.12)', color: '#42c9b0' }}>{i18n.language === 'fa' ? 'قابل انتخاب' : 'Available'}</span>}
                                <span style={{
                                    fontSize: '0.6rem', fontWeight: 600, padding: '0.2rem 0.5rem', borderRadius: '6px',
                                    background: c.at_war ? 'rgba(232,92,92,0.12)' : 'rgba(66,201,176,0.1)',
                                    color: c.at_war ? '#e85c5c' : '#42c9b0',
                                }}>
                                    {c.at_war ? '⚔ War' : '🕊 Peace'}
                                </span>
                            </div>

                            {/* Stats */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.5rem', padding: '0.75rem', background: 'rgba(0,0,0,0.2)', borderRadius: '12px' }}>
                                {[
                                    { icon: '💰', value: `$${safeToFixed(c.treasury)}`, color: '#f0d060' },
                                    { icon: '⚔️', value: c.military_power || 0, color: '#e85c5c' },
                                    { icon: '🏛️', value: `Lv.${c.technology_level || 1}`, color: '#a06cd5' },
                                    { icon: '👍', value: `${safeToFixed(c.public_approval)}%`, color: '#42c9b0' },
                                ].map((s, j) => (
                                    <div key={j} style={{ textAlign: 'center' }}>
                                        <div style={{ fontSize: '0.9rem', marginBottom: '0.2rem' }}>{s.icon}</div>
                                        <div style={{ fontFamily: "'Orbitron',sans-serif", fontSize: '0.7rem', color: s.color, fontWeight: 700 }}>{s.value}</div>
                                    </div>
                                ))}
                            </div>
                        </Link>
                        )
                    })}
                </div>
            )}

            {/* Events Tab */}
            {tab === 'events' && (
                <div className="dash-card">
                    <div className="event-list">
                        {events.slice(0, 30).map(e => (
                            <div key={e.id} className={`event-item event-${e.category}`}>
                                <span className="event-category">{t(`events.${e.category}`)}</span>
                                <span className="event-message">{e.message}</span>
                            </div>
                        ))}
                        {events.length === 0 && <p className="empty">{t('common.no_data')}</p>}
                    </div>
                </div>
            )}

            {/* Combat Tab */}
            {tab === 'combat' && (
                <div className="dash-card">
                    <div className="event-list">
                        {combatLogs.slice(0, 30).map(cl => (
                            <div key={cl.id} className="event-item event-war">
                                <span className="event-category">{cl.domain}</span>
                                <span>
                                    <strong>{getCountryName(cl.attacker_id)}</strong> vs <strong>{getCountryName(cl.defender_id)}</strong>
                                    {cl.winner_id && <> — Winner: <strong>{getCountryName(cl.winner_id)}</strong></>}
                                    {cl.summary && <><br /><small>{cl.summary}</small></>}
                                </span>
                            </div>
                        ))}
                        {combatLogs.length === 0 && <p className="empty">{t('common.no_data')}</p>}
                    </div>
                </div>
            )}
        </div>
    )
}
