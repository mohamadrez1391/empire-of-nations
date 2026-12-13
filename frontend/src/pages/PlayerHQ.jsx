/**
 * Player HQ — the account hub.
 *
 * Everything on this screen comes from GET /api/v1/auth/me/hq/. Fields
 * whose gameplay rules are not implemented yet arrive as
 * `implemented: false` with null values and are rendered as an explicit
 * "not in play yet" state. Nothing here is invented client-side.
 */
import { useState, useEffect, useCallback } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

/** Renders a value, or an honest "not implemented" marker. */
function Value({ value, format, isFa, missingLabel, className }) {
    if (value === null || value === undefined) {
        return (
            <span className={`hq-na ${className || ''}`}>
                {isFa ? 'هنوز فعال نیست' : missingLabel || 'Not in play yet'}
            </span>
        )
    }
    return <span className={className}>{format ? format(value) : value}</span>
}

function StatCard({ label, value, sub, tone, isFa, missing }) {
    return (
        <div className={`hq-stat ${tone ? `hq-stat--${tone}` : ''}`}>
            <div className="hq-stat__label">{label}</div>
            {missing ? (
                <div className="hq-na">{isFa ? 'هنوز فعال نیست' : 'Not in play yet'}</div>
            ) : (
                <div className="hq-stat__value">{value}</div>
            )}
            {sub && <div className="hq-stat__sub">{sub}</div>}
        </div>
    )
}

function playtimeLabel(seconds, isFa) {
    if (seconds === null || seconds === undefined) return null
    const h = Math.floor(seconds / 3600)
    const d = Math.floor(h / 24)
    if (d > 0) return isFa ? `${d} روز` : `${d}d`
    if (h > 0) return isFa ? `${h} ساعت` : `${h}h`
    return isFa ? `${Math.floor(seconds / 60)} دقیقه` : `${Math.floor(seconds / 60)}m`
}

export default function PlayerHQ({ user, onEnterWorld }) {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()

    const [hq, setHq] = useState(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)

    const load = useCallback(() => {
        setLoading(true)
        api.getHQ()
            .then(data => { setHq(data); setError(null) })
            .catch(err => setError(err.message || 'Failed to load account'))
            .finally(() => setLoading(false))
    }, [])

    useEffect(() => { load() }, [load])

    const t = (en, fa) => (isFa ? fa : en)

    if (loading) {
        return (
            <div className="hq-shell hq-shell--loading">
                <div className="hq-loading">
                    <div className="hq-loading__mark">👑</div>
                    <div>{t('SUMMONING HEADQUARTERS', 'در حال بارگذاری ستاد فرماندهی')}</div>
                </div>
            </div>
        )
    }

    if (error) {
        return (
            <div className="hq-shell hq-shell--error">
                <div className="hq-error">
                    <h2>{t('Headquarters unavailable', 'ستاد در دسترس نیست')}</h2>
                    <p className="hq-error__detail">{error}</p>
                    <button className="hq-btn" onClick={load}>
                        {t('RETRY', 'تلاش دوباره')}
                    </button>
                </div>
            </div>
        )
    }

    if (!hq) return null

    const { player, progression, playtime, stats, worlds, joinable_worlds: joinable,
            notifications, achievements, feed } = hq
    const prog = progression || {}
    const hasProg = prog.implemented === true

    return (
        <div className="hq-shell">
            {/* ── Identity banner ─────────────────────────────────────── */}
            <header className="hq-header">
                <div className="hq-header__crest">👑</div>
                <div className="hq-header__id">
                    <h1 className="hq-header__name">{player.display_name}</h1>
                    <div className="hq-header__meta">
                        <span className="hq-tag">@{player.username}</span>
                        {hasProg && <span className="hq-tag hq-tag--gold">LV {prog.level}</span>}
                        {player.is_superuser && <span className="hq-tag hq-tag--admin">ADMIN</span>}
                    </div>
                </div>

                <div className="hq-header__progress">
                    {hasProg ? (
                        <>
                            <div className="hq-xp-row">
                                <span className="hq-xp-label">XP</span>
                                <span className="hq-xp-value">
                                    {fmtCompact(prog.xp)} / {fmtCompact(prog.xp_to_next)}
                                </span>
                            </div>
                            <div className="hq-xp-track">
                                <div
                                    className="hq-xp-fill"
                                    style={{ width: `${Math.min(100, (prog.xp / Math.max(1, prog.xp_to_next)) * 100)}%` }}
                                />
                            </div>
                        </>
                    ) : (
                        <div className="hq-header__noprogress">
                            {t('Progression not yet in play', 'سیستم پیشرفت هنوز فعال نیست')}
                        </div>
                    )}
                </div>

                <div className="hq-header__currencies">
                    <div className="hq-currency" title={t('Premium currency', 'ارز پرمیوم')}>
                        <span className="hq-currency__icon">💎</span>
                        <Value value={prog.diamonds} isFa={isFa} missingLabel="—" className="hq-currency__value" />
                    </div>
                    <div className="hq-currency" title={t('Treasury across your nations', 'خزانه مجموع کشورها')}>
                        <span className="hq-currency__icon">💰</span>
                        <span className="hq-currency__value">{fmtMoney(stats.total_treasury)}</span>
                    </div>
                </div>

                <button className="hq-btn hq-btn--ghost" onClick={() => navigate('/profile')}>
                    {t('SETTINGS', 'تنظیمات')}
                </button>
            </header>

            {/* ── Account statistics ──────────────────────────────────── */}
            <section className="hq-section">
                <h2 className="hq-section__title">
                    {t('Campaign Record', 'آمار کارزار')}
                </h2>
                <div className="hq-stat-grid">
                    <StatCard label={t('Worlds joined', 'جهان‌ها')} value={stats.worlds_joined} />
                    <StatCard label={t('Nations held', 'کشورها')} value={stats.countries_held} />
                    <StatCard label={t('Provinces held', 'استان‌ها')} value={stats.provinces_held} />
                    <StatCard label={t('Active wars', 'جنگ‌های فعال')} value={stats.active_wars}
                              tone={stats.active_wars > 0 ? 'warn' : null} />
                    <StatCard label={t('Active battles', 'نبردهای فعال')} value={stats.active_battles}
                              tone={stats.active_battles > 0 ? 'danger' : null} />
                    <StatCard label={t('Battles fought', 'نبردهای کل')} value={stats.battles_fought} />
                    <StatCard label={t('Troops deployed', 'نیروی مستقر')}
                              value={fmtCompact(stats.total_troops)} />
                    <StatCard label={t('Total population', 'جمعیت')}
                              value={fmtCompact(stats.total_population)} />
                    <StatCard label={t('Military power', 'توان نظامی')}
                              value={fmtCompact(stats.total_military_power)} />
                    <StatCard label={t('Total GDP', 'تولید ناخالص')}
                              value={fmtMoney(stats.total_gdp)} />
                    <StatCard
                        label={t('Time since enlistment', 'مدت عضویت')}
                        value={playtimeLabel(playtime?.seconds, isFa)}
                        sub={playtime?.precise === false
                            ? t('measured from account creation', 'از زمان ساخت حساب')
                            : null}
                        isFa={isFa}
                    />
                    <StatCard
                        label={t('Account level', 'سطح حساب')}
                        value={prog.level}
                        missing={!hasProg}
                        isFa={isFa}
                    />
                </div>
            </section>

            <div className="hq-columns">
                {/* ── Your nations ──────────────────────────────────── */}
                <section className="hq-section hq-section--wide">
                    <h2 className="hq-section__title">
                        {t('Your Nations', 'کشورهای شما')}
                    </h2>

                    {worlds.length === 0 ? (
                        <div className="hq-empty">
                            <p>{t('You do not yet command a nation.', 'هنوز کشوری ندارید.')}</p>
                            <p className="hq-empty__hint">
                                {t('Choose a world below to begin.', 'از بخش جهان‌ها یکی را انتخاب کنید.')}
                            </p>
                        </div>
                    ) : (
                        <div className="hq-world-list">
                            {worlds.map(w => (
                                <article key={w.country_id} className="hq-world">
                                    <div className="hq-world__head">
                                        <div className="hq-world__titles">
                                            <div className="hq-world__name">{w.country_name}</div>
                                            <div className="hq-world__realm">{w.world_name}</div>
                                        </div>
                                        <div className="hq-world__turn">
                                            <span className="hq-turn__label">
                                                {t('Turn', 'نوبت')}
                                            </span>
                                            <span className="hq-turn__value">{w.world_turn}</span>
                                        </div>
                                    </div>

                                    <div className="hq-world__stats">
                                        <div><span>{t('Treasury', 'خزانه')}</span><b>{fmtMoney(w.treasury)}</b></div>
                                        <div><span>{t('GDP', 'تولید')}</span><b>{fmtMoney(w.gdp)}</b></div>
                                        <div><span>{t('Population', 'جمعیت')}</span><b>{fmtCompact(w.population)}</b></div>
                                        <div><span>{t('Provinces', 'استان')}</span><b>{w.province_count}</b></div>
                                        <div><span>{t('Troops', 'نیرو')}</span><b>{fmtCompact(w.garrisoned_troops)}</b></div>
                                        <div><span>{t('Military', 'ارتش')}</span><b>{fmtCompact(w.military_power)}</b></div>
                                        <div><span>{t('Tech', 'فناوری')}</span><b>{w.technology_level}</b></div>
                                        <div><span>{t('Approval', 'محبوبیت')}</span><b>{w.public_approval}%</b></div>
                                    </div>

                                    <div className="hq-world__flags">
                                        {w.at_war && (
                                            <span className="hq-flag hq-flag--war">
                                                ⚔ {t('At war', 'در جنگ')} ({w.active_wars})
                                            </span>
                                        )}
                                        {w.active_battles > 0 && (
                                            <span className="hq-flag hq-flag--battle">
                                                🔥 {w.active_battles} {t('battles', 'نبرد')}
                                            </span>
                                        )}
                                        {w.alliance ? (
                                            <span className="hq-flag hq-flag--alliance">
                                                🤝 {w.alliance.name}
                                            </span>
                                        ) : (
                                            <span className="hq-flag hq-flag--none">
                                                {t('No alliance', 'بدون اتحاد')}
                                            </span>
                                        )}
                                    </div>

                                    {/* A claimed country is permanent; the button
                                        resumes play rather than re-selecting. */}
                                    <button
                                        className="hq-btn hq-btn--primary hq-world__enter"
                                        onClick={() => onEnterWorld(w.world_id, w.country_id)}
                                    >
                                        {t('COMMAND NATION', 'اداره کشور')}
                                    </button>
                                </article>
                            ))}
                        </div>
                    )}
                </section>

                {/* ── Side column ───────────────────────────────────── */}
                <div className="hq-side">
                    <section className="hq-section">
                        <h2 className="hq-section__title">
                            {t('Open Worlds', 'جهان‌های فعال')}
                        </h2>
                        {joinable.length === 0 ? (
                            <div className="hq-empty hq-empty--small">
                                {t('No further worlds available.', 'جهان دیگری در دسترس نیست.')}
                            </div>
                        ) : (
                            <ul className="hq-join-list">
                                {joinable.slice(0, 8).map(w => (
                                    <li key={w.id} className="hq-join">
                                        <div className="hq-join__info">
                                            <div className="hq-join__name">{w.name}</div>
                                            <div className="hq-join__meta">
                                                {w.era} · {t('Turn', 'نوبت')} {w.turn} ·{' '}
                                                {w.player_count} {t('players', 'بازیکن')} ·{' '}
                                                {w.province_count} {t('provinces', 'استان')}
                                            </div>
                                        </div>
                                        <button
                                            className="hq-btn hq-btn--small"
                                            onClick={() => onEnterWorld(w.id, null)}
                                        >
                                            {t('ENTER', 'ورود')}
                                        </button>
                                    </li>
                                ))}
                            </ul>
                        )}
                    </section>

                    <section className="hq-section">
                        <h2 className="hq-section__title">
                            {t('Orders & Alerts', 'دستورها و هشدارها')}
                            {notifications.length > 0 && (
                                <span className="hq-badge">{notifications.length}</span>
                            )}
                        </h2>
                        {notifications.length === 0 ? (
                            <div className="hq-empty hq-empty--small">
                                {t('No new orders.', 'دستور جدیدی نیست.')}
                            </div>
                        ) : (
                            <ul className="hq-notif-list">
                                {notifications.slice(0, 8).map(n => (
                                    <li key={n.id} className={`hq-notif hq-notif--${n.category}`}>
                                        <div className="hq-notif__title">{n.title}</div>
                                        {n.body && <div className="hq-notif__body">{n.body}</div>}
                                    </li>
                                ))}
                            </ul>
                        )}
                    </section>

                    <section className="hq-section">
                        <h2 className="hq-section__title">
                            {t('Awards', 'نشان‌ها')}
                        </h2>
                        {achievements?.unlocked?.length ? (
                            <ul className="hq-award-list">
                                {achievements.unlocked.map(a => (
                                    <li key={a.id} className={`hq-award hq-award--${a.tier}`}>
                                        <span className="hq-award__medal">
                                            {a.tier === 'gold' ? '🥇' : a.tier === 'silver' ? '🥈' : '🥉'}
                                        </span>
                                        <div>
                                            <div className="hq-award__name">{a.name}</div>
                                            <div className="hq-award__desc">{a.description}</div>
                                        </div>
                                    </li>
                                ))}
                            </ul>
                        ) : (
                            <div className="hq-empty hq-empty--small">
                                {t('No awards unlocked yet.', 'هنوز نشانی باز نشده است.')}
                            </div>
                        )}
                    </section>

                    <section className="hq-section">
                        <h2 className="hq-section__title">
                            {t('World Chronicle', 'رویدادهای جهان')}
                        </h2>
                        {feed.length === 0 ? (
                            <div className="hq-empty hq-empty--small">
                                {t('Nothing has happened yet.', 'هنوز اتفاقی نیفتاده است.')}
                            </div>
                        ) : (
                            <ul className="hq-feed">
                                {feed.slice(0, 10).map(e => (
                                    <li key={e.id} className={`hq-feed__item hq-feed__item--${e.category}`}>
                                        {e.message}
                                    </li>
                                ))}
                            </ul>
                        )}
                    </section>
                </div>
            </div>
        </div>
    )
}
