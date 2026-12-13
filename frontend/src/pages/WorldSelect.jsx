/**
 * World and country selection.
 *
 * Flow rules enforced here:
 *   • A world the player already holds a country in goes straight to that
 *     country's lobby — the picker is never shown for it.
 *   • A country is locked the moment it is claimed. There is no "change
 *     country" control; the backend refuses it too, so hiding the button
 *     here is presentation, not the security boundary.
 */
import { useState, useEffect, useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact } from '../utils/format'

const GOVERNMENT_LABEL = {
    republic: 'Republic', monarchy: 'Monarchy', empire: 'Empire',
    democracy: 'Democracy', dictatorship: 'Dictatorship', theocracy: 'Theocracy',
    confederation: 'Confederation', oligarchy: 'Oligarchy',
}

export default function WorldSelect({ worldId, user, onBack }) {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()

    const [hq, setHq] = useState(null)
    const [available, setAvailable] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [claiming, setClaiming] = useState(null)
    const [search, setSearch] = useState('')

    const t = (en, fa) => (isFa ? fa : en)

    const load = useCallback(async () => {
        setLoading(true)
        try {
            const [hqData, countries] = await Promise.all([
                api.getHQ(),
                api.getCountries(),
            ])
            setHq(hqData)
            const pool = countries.items || countries || []
            setAvailable(pool.filter(c => c.status === 'available'))
            setError(null)
        } catch (err) {
            setError(err.message || 'Failed to load worlds')
        } finally {
            setLoading(false)
        }
    }, [])

    useEffect(() => { load() }, [load])

    /** Jump straight into the lobby when the player already commands here. */
    useEffect(() => {
        if (!hq || !worldId) return
        const held = hq.worlds?.find(w => w.world_id === Number(worldId))
        if (held) {
            navigate(`/country/${held.country_id}`, { replace: true })
        }
    }, [hq, worldId, navigate])

    async function claim(countryId) {
        setClaiming(countryId)
        try {
            const updated = await api.claimCountry(countryId)
            setError(null)
            navigate(`/country/${updated.id}`, { replace: true })
        } catch (err) {
            setError(err.message || 'Could not take command of that nation')
        } finally {
            setClaiming(null)
        }
    }

    if (loading) {
        return (
            <div className="ws-shell ws-shell--loading">
                <div className="ws-loading">{t('SURVEYING THE WORLD…', 'در حال بررسی جهان…')}</div>
            </div>
        )
    }

    const heldWorlds = hq?.worlds || []
    const filtered = available.filter(c =>
        !search || (c.name || '').toLowerCase().includes(search.toLowerCase())
    )

    return (
        <div className="ws-shell">
            <header className="ws-header">
                {onBack && (
                    <button className="ws-btn ws-btn--ghost" onClick={onBack}>
                        ← {t('HEADQUARTERS', 'ستاد فرماندهی')}
                    </button>
                )}
                <div className="ws-header__titles">
                    <h1>{t('Choose Your Nation', 'کشور خود را انتخاب کنید')}</h1>
                    <p>
                        {t(
                            'This choice is permanent for the campaign.',
                            'این انتخاب برای این کارزار دائمی است.'
                        )}
                    </p>
                </div>
            </header>

            {error && <div className="ws-error">{error}</div>}

            {/* Worlds already joined are resumable, not re-selectable. */}
            {heldWorlds.length > 0 && (
                <section className="ws-section">
                    <h2 className="ws-section__title">{t('Campaigns In Progress', 'کارزارهای جاری')}</h2>
                    <div className="ws-held-grid">
                        {heldWorlds.map(w => (
                            <button
                                key={w.country_id}
                                className="ws-held"
                                onClick={() => navigate(`/country/${w.country_id}`)}
                            >
                                <div className="ws-held__name">{w.country_name}</div>
                                <div className="ws-held__realm">{w.world_name}</div>
                                <div className="ws-held__stats">
                                    <span>{w.province_count} {t('provinces', 'استان')}</span>
                                    <span>{fmtCompact(w.garrisoned_troops)} {t('troops', 'نیرو')}</span>
                                </div>
                                <div className="ws-held__lock">
                                    🔒 {t('LOCKED', 'قفل شده')}
                                </div>
                            </button>
                        ))}
                    </div>
                </section>
            )}

            <section className="ws-section">
                <div className="ws-section__head">
                    <h2 className="ws-section__title">
                        {t('Available Nations', 'کشورهای در دسترس')}
                    </h2>
                    <input
                        className="ws-search"
                        placeholder={t('Search nations…', 'جستجوی کشور…')}
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                    />
                </div>

                {filtered.length === 0 ? (
                    <div className="ws-empty">
                        {t('No available nations match that search.',
                           'کشوری با این جستجو پیدا نشد.')}
                    </div>
                ) : (
                    <div className="ws-grid">
                        {filtered.map(c => (
                            <article key={c.id} className="ws-card">
                                <div className="ws-card__top">
                                    <div className="ws-card__name">{c.name}</div>
                                    <div className="ws-card__gov">
                                        {GOVERNMENT_LABEL[c.government_type] || c.government_type}
                                    </div>
                                </div>
                                <div className="ws-card__stats">
                                    <div><span>{t('Population', 'جمعیت')}</span><b>{fmtCompact(c.population)}</b></div>
                                    <div><span>{t('GDP', 'تولید')}</span><b>{fmtCompact(c.gdp)}</b></div>
                                    <div><span>{t('Military', 'ارتش')}</span><b>{fmtCompact(c.military_power)}</b></div>
                                    <div><span>{t('Treasury', 'خزانه')}</span><b>{fmtCompact(c.treasury)}</b></div>
                                </div>
                                <button
                                    className="ws-btn ws-btn--primary ws-card__take"
                                    disabled={claiming === c.id}
                                    onClick={() => claim(c.id)}
                                >
                                    {claiming === c.id
                                        ? t('TAKING COMMAND…', 'در حال تحویل…')
                                        : t('TAKE COMMAND', 'تصدی فرماندهی')}
                                </button>
                            </article>
                        ))}
                    </div>
                )}
            </section>
        </div>
    )
}
