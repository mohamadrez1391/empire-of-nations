import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact, fmtMoney, fmtMoneyFull, fmtFull } from '../utils/format'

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

export default function Countries({ user }) {
    const { t, i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const [countries, setCountries] = useState([])
    const [total, setTotal] = useState(0)
    const [loading, setLoading] = useState(true)
    const [search, setSearch] = useState('')
    const [page, setPage] = useState(0)
    const [myFilter, setMyFilter] = useState(false)
    const limit = 20

    const loadCountries = (skip = 0, q = '') => {
        setLoading(true)
        const params = `skip=${skip}&limit=${limit}${q ? `&search=${encodeURIComponent(q)}` : ''}`
        api.getCountries(params)
            .then(res => {
                const items = res.items || res
                setCountries(items)
                setTotal(res.total || items.length)
            })
            .finally(() => setLoading(false))
    }

    useEffect(() => { loadCountries() }, [])

    const handleSearch = () => { setPage(0); loadCountries(0, search) }
    const totalPages = Math.ceil(total / limit)

    const myCountries = countries.filter(c => c.owner_id === user?.id)
    const displayCountries = myFilter ? myCountries : countries

    if (loading) return <div className="loading-screen"><div className="spinner" /></div>

    return (
        <div className="game-page">
            {/* Command bar replaces old header grid */}
            <nav className="nc-command-bar" style={{ marginBottom: '1rem' }}>
                <Link to="/map" className="nc-brand">
                    <span>🏳️</span>
                    <span>{isFa ? 'انتخاب کشور' : 'Pick Nation'}, {user.display_name || user.username}</span>
                </Link>
                <span className="nc-command-turn">{total} {isFa ? 'کشور' : 'nations'}</span>
                <div className="nc-actions">
                    <input type="text" placeholder={`${t('common.search')}...`}
                        value={search} onChange={e => setSearch(e.target.value)}
                        onKeyDown={e => e.key === 'Enter' && handleSearch()}
                        style={{ background: 'var(--nc-bg-3)', border: '1px solid rgba(255,255,255,0.08)',
                            borderRadius: 'var(--radius-sm)', padding: '0.4rem 0.7rem',
                            color: 'var(--text-primary)', fontSize: '0.7rem', width: '200px' }}
                    />
                    <button className="nc-btn nc-btn-secondary" onClick={handleSearch}>
                        {isFa ? 'جستجو' : 'Search'}
                    </button>
                    {user && myCountries.length > 0 && (
                        <button className="nc-btn nc-btn-info" onClick={() => setMyFilter(!myFilter)}>
                            {isFa ? `کشورهای من (${myCountries.length})` : `Mine (${myCountries.length})`}
                        </button>
                    )}
                </div>
            </nav>

            {/* Nation list: modular display, no card grid */}
            <div style={{ marginBottom: '0.5rem' }}>
                <span style={{ color: 'var(--gold-light)', fontSize: '0.7rem', fontWeight: 700, letterSpacing: '0.04em' }}>
                    {isFa ? 'کشورهای من' : 'My Nations'}
                </span>
            </div>
            {myCountries.length === 0 && (
                <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', padding: '0.4rem 0' }}>
                    {isFa ? 'هنوز کشوری ندارید — از نقشه یا دنیا یک کشور انتخاب کنید.' : 'No nations yet — claim one from a world.'}
                </div>
            )}
            {displayCountries.map(c => (
                <Link key={c.id} to={`/countries/${c.id}`} style={{
                    display: 'block', margin: '0.3rem 0', padding: '0.4rem 0',
                    borderBottom: '1px solid rgba(255,255,255,0.07)',
                    color: 'var(--text-primary)',
                    fontSize: '0.72rem',
                    transition: 'all var(--nc-normal)',
                }}>
                    <span style={{ color: 'var(--gold-light)', fontSize: '1rem', flexShrink: 0 }}>{FLAG_MAP[c.name] || c.flag || '🏴'}</span>
                    <span style={{ flex: 1, color: 'var(--text-secondary)' }}>{c.name}</span>
                    <span style={{ color: 'var(--text-tertiary)', fontSize: '0.62rem' }}>
                        {c.visible === false ? (isFa ? 'نامشخص' : 'Unknown') : ''} · ⚔ {c.power_band || (isFa ? 'نامشخص' : '?')} · 👥 {fmtCompact(c.population)}
                    </span>
                </Link>
            ))}
            {displayCountries.length === 0 && (
                <div style={{ padding: '0.5rem', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.7rem' }}>
                    {isFa ? 'کشوری یافت نشد.' : 'No nations found.'}
                </div>
            )}
            {!myFilter && totalPages > 1 && (
                <div style={{ marginTop: '0.5rem', display: 'flex', justifyContent: 'center', gap: '0.25rem', flexWrap: 'wrap' }}>
                    <button disabled={page === 0} onClick={() => { setPage(p => p - 1); loadCountries((page - 1) * limit, search) }} style={{
                        background: 'transparent', border: '1px solid rgba(255,255,255,0.08)', color: 'var(--text-tertiary)',
                        padding: '0.3rem 0.5rem', fontSize: '0.65rem', borderRadius: 'var(--radius-sm)', cursor: 'pointer'
                    }}>←</button>
                    {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => (
                        <button key={i} style={{
                            background: page === i ? 'var(--nc-gold-2)' : 'var(--nc-bg-3)',
                            color: page === i ? '#0b0a07' : 'var(--text-secondary)',
                            padding: '0.3rem 0.5rem', fontSize: '0.65rem', borderRadius: 'var(--radius-sm)',
                            margin: '0 0.1rem', cursor: 'pointer'
                        }} onClick={() => { setPage(i); loadCountries(i * limit, search) }}>
                            {i + 1}
                        </button>
                    ))}
                    <button disabled={page >= totalPages - 1} onClick={() => { setPage(p => p + 1); loadCountries((page + 1) * limit, search) }} style={{
                        background: 'transparent', border: '1px solid rgba(255,255,255,0.08)', color: 'var(--text-tertiary)',
                        padding: '0.3rem 0.5rem', fontSize: '0.65rem', borderRadius: 'var(--radius-sm)', cursor: 'pointer'
                    }}>→</button>
                </div>
            )}
        </div>
    )
}