/**
 * Country lobby — the map IS the game screen.
 *
 * Replaces the old dashboard-style page. The map fills the viewport, the
 * strategic header sits on top of it, and the six gameplay domains open
 * as panels over the map rather than routing to separate pages.
 *
 * The country is fixed by the URL and enforced by the backend; there is
 * no country switcher here, because the server refuses one.
 */
import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import DiplomaticChamber from '../map/diplomacy/DiplomaticChamber'
import { fmtCompact, fmtMoney } from '../utils/format'
import StrategyMap from '../map/core/StrategyMap'
import MapOverlay from '../map/overlays/MapOverlay'

const DOMAINS = [
    { key: 'military', icon: '⚔️', en: 'MILITARY', fa: 'نظامی' },
    { key: 'economy', icon: '📊', en: 'ECONOMY', fa: 'اقتصاد' },
    { key: 'infrastructure', icon: '🏗️', en: 'BUILD', fa: 'ساخت' },
    { key: 'logistics', icon: '🚛', en: 'LOGISTICS', fa: 'لجستیک' },
    { key: 'intelligence', icon: '👁️', en: 'INTEL', fa: 'اطلاعات' },
    { key: 'diplomacy', icon: '🤝', en: 'DIPLOMACY', fa: 'دیپلماسی' },
]

export default function CountryLobby({ user }) {
    const { id } = useParams()
    const navigate = useNavigate()
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const t = (en, fa) => (isFa ? fa : en)

    const [country, setCountry] = useState(null)
    const [mapData, setMapData] = useState(null)
    const [strategy, setStrategy] = useState(null)
    const [hq, setHq] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [overlay, setOverlay] = useState(null)

    const load = useCallback(async () => {
        if (!id) return
        setError(null)
        let c
        try {
            c = await api.getCountry(id)
            setCountry(c)
        } catch (err) {
            // 403/404 here means the country is not the player's.
            setError(err.message || 'Not your country')
            setLoading(false)
            return
        }

        try {
            const [md, st, h] = await Promise.all([
                api.getWorldMap(c.world_id).catch(() => null),
                api.getStrategy(c.id).catch(() => null),
                api.getHQ().catch(() => null),
            ])
            setMapData(md)
            setStrategy(st)
            setHq(h)
        } catch (err) {
            setError(err.message || 'Failed to load world')
        } finally {
            setLoading(false)
        }
    }, [id])

    useEffect(() => { load() }, [id])

    /** Refresh the operational layer without re-downloading geometry. */
    const refreshStrategy = useCallback(async () => {
        if (!country?.id) return
        const st = await api.getStrategy(country.id).catch(() => null)
        setStrategy(st)
    }, [country?.id])

    if (loading) {
        return (
            <div className="cl-shell cl-shell--loading">
                <div className="cl-loading">{t('SUMMONING THE WAR ROOM…', 'در حال آماده‌سازی اتاق جنگ…')}</div>
            </div>
        )
    }

    if (error) {
        return (
            <div className="cl-shell cl-shell--loading">
                <div className="cl-error">
                    <h2>{t('Access denied', 'دسترسی مجاز نیست')}</h2>
                    <p>{error}</p>
                    <Link className="cl-btn" to="/hq">{t('BACK TO HEADQUARTERS', 'بازگشت به ستاد')}</Link>
                </div>
            </div>
        )
    }

    if (!country) return null

    const world = mapData?.world_name || `World ${country.world_id}`
    const turn = hq?.worlds?.find(w => w.country_id === country.id)?.world_turn ?? mapData?.turn
    const atWar = hq?.worlds?.find(w => w.country_id === country.id)?.at_war ?? country.at_war
    const activeWars = hq?.worlds?.find(w => w.country_id === country.id)?.active_wars ?? 0
    const activeBattles = strategy?.battles?.length ?? 0
    const armies = strategy?.armies?.length ?? 0
    const troops = (strategy?.armies || []).reduce((sum, a) => sum + (a.total || 0), 0)

    return (
        <div className="cl-shell">
            {/* The map is the screen. */}
            {mapData ? (
                <div className="cl-map">
                    <StrategyMap
                        worldId={country.world_id}
                        mapData={mapData}
                        strategy={strategy}
                        playerCountry={country}
                        selectedCountry={country.name}
                        onSelectCountry={() => {}}
                        onSelectProvince={() => {}}
                        // The deck below is the primary navigation, so the
                        // map's own mode rail would just duplicate it.
                        hideModeBar
                        // The player already chose this nation, so the map
                        // opens framed on their own territory.
                        autoFit
                    />
                </div>
            ) : (
                <div className="cl-map cl-map--loading">
                    {t('Loading theatre…', 'در حال بارگذاری جبهه…')}
                </div>
            )}

            {/* Strategic header */}
            <header className="cl-header">
                <Link to="/hq" className="cl-back" title={t('Headquarters', 'ستاد')}>←</Link>
                <div className="cl-identity">
                    <div className="cl-name">{country.name}</div>
                    <div className="cl-realm">{world} · {t('Turn', 'نوبت')} {turn ?? '—'}</div>
                </div>
                <div className="cl-stats">
                    <div className="cl-stat"><span>💰</span><b>{fmtMoney(country.treasury)}</b></div>
                    <div className="cl-stat"><span>📈</span><b>{fmtMoney(country.gdp)}</b></div>
                    <div className="cl-stat"><span>👥</span><b>{fmtCompact(country.population)}</b></div>
                    <div className="cl-stat"><span>⚔️</span><b>{fmtCompact(country.military_power)}</b></div>
                    <div className="cl-stat"><span>🎖️</span><b>{fmtCompact(troops)}</b></div>
                    <div className="cl-stat"><span>🔬</span><b>{country.technology_level}</b></div>
                </div>
                <div className="cl-alerts">
                    {atWar && <span className="cl-alert cl-alert--war">⚔ {t('At war', 'در جنگ')}{activeWars ? ` (${activeWars})` : ''}</span>}
                    {activeBattles > 0 && (
                        <Link className="cl-alert cl-alert--battle" to={`/battle/${strategy.battles[0].id}`}>
                            🔥 {activeBattles} {t('battle', 'نبرد')}
                        </Link>
                    )}
                    {armies > 0 && <span className="cl-alert">🏰 {armies} {t('garrisons', 'پادگان')}</span>}
                </div>
            </header>

            {/* Domain deck — every button opens a real overlay or screen. */}
            <nav className="cl-deck">
                {DOMAINS.map(d => (
                    <button
                        key={d.key}
                        className={`cl-deck__btn ${overlay === d.key ? 'is-open' : ''}`}
                        onClick={() => setOverlay(overlay === d.key ? null : d.key)}
                    >
                        <span className="cl-deck__icon">{d.icon}</span>
                        <span className="cl-deck__label">{isFa ? d.fa : d.en}</span>
                    </button>
                ))}
                <Link className="cl-deck__btn" to="/technology">
                    <span className="cl-deck__icon">🔬</span>
                    <span className="cl-deck__label">{t('TECH', 'فناوری')}</span>
                </Link>
                <Link className="cl-deck__btn" to="/market">
                    <span className="cl-deck__icon">🛒</span>
                    <span className="cl-deck__label">{t('MARKET', 'بازار')}</span>
                </Link>
                <Link className="cl-deck__btn" to="/profile">
                    <span className="cl-deck__icon">👤</span>
                    <span className="cl-deck__label">{t('SELF', 'من')}</span>
                </Link>
            </nav>

            {overlay && overlay !== 'diplomacy' && (
                <MapOverlay
                    domain={overlay}
                    country={country}
                    strategy={strategy}
                    isFa={isFa}
                    onClose={() => setOverlay(null)}
                    onChanged={refreshStrategy}
                />
            )}

            {/* Diplomacy is a full-screen chamber layered over the map, so
                the map stays exactly where the player left it. */}
            {overlay === 'diplomacy' && (
                <DiplomaticChamber
                    key={country.id}
                    countryId={country.id}
                    worldId={country.world_id}
                    onClose={() => setOverlay(null)}
                />
            )}
        </div>
    )
}
