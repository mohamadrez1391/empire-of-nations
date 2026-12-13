import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { useMyCountry } from '../hooks/useMyCountry'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

function commandRank(countries, wars) {
  if (countries >= 3 || wars >= 3) return { en: 'High Command', fa: 'فرماندهی عالی', stars: 4 }
  if (countries >= 2 || wars >= 1) return { en: 'Warlord', fa: 'جنگ‌سالار', stars: 3 }
  if (countries >= 1) return { en: 'Governor', fa: 'فرماندار', stars: 2 }
  return { en: 'Recruit', fa: 'سرباز', stars: 1 }
}

export default function Profile({ user, setUser }) {
  const { t, i18n } = useTranslation()
  const isFa = i18n.language === 'fa'
  const navigate = useNavigate()
    const { backTo } = useMyCountry()
  const [stats, setStats] = useState(null)
  const [countries, setCountries] = useState([])
  const [displayName, setDisplayName] = useState(user.display_name || '')
  const [language, setLanguage] = useState(user.language || 'en')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [loading, setLoading] = useState(true)
  const [msg, setMsg] = useState('')
  const [tab, setTab] = useState('identity')

  useEffect(() => {
    Promise.all([
      api.getUserStats().catch(() => null),
      api.getCountries(`owner_id=${user.id}`).catch(() => []),
    ])
      .then(([s, c]) => { setStats(s); setCountries(c || []) })
      .finally(() => setLoading(false))
  }, [user.id])

  const handleUpdateProfile = async (e) => {
    e.preventDefault()
    setMsg('')
    try {
      const updated = await api.updateMe({ display_name: displayName, language })
      setUser(updated)
      if (language !== i18n.language) i18n.changeLanguage(language)
      setMsg(t('common.success'))
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleChangePassword = async (e) => {
    e.preventDefault()
    setMsg('')
    if (newPassword !== confirmPassword) {
      setMsg(t('auth.passwords_mismatch'))
      return
    }
    try {
      await api.changePassword({ current_password: currentPassword, new_password: newPassword })
      setMsg(t('common.success'))
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
    } catch (err) {
      setMsg(err.message)
    }
  }

  const handleLanguageChange = async (lang) => {
    setLanguage(lang)
    try {
      await api.updateLanguage(lang)
      i18n.changeLanguage(lang)
    } catch {}
  }

  if (loading) return <div className="loading-screen"><div className="spinner" /></div>

  const s = stats || {}
  const rank = commandRank(countries.length, s.total_wars || 0)
  const memberSince = user.created_at
    ? new Date(user.created_at).toLocaleDateString(isFa ? 'fa-IR' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric' })
    : '—'

  return (
    <div className="nc-shell game-page">
      {msg && (
        <div className={`alert ${msg === t('common.success') ? 'alert-success' : 'alert-error'}`} style={{ marginBottom: '1rem' }}>
          {msg}
        </div>
      )}

      {/* ─── COMMANDER DOSSIER HUD ─── */}
      <div className="cmd-header" style={{ marginBottom: '1rem' }}>
        <div className="cmd-identity">
          <span className="rank-ring">{(user.display_name || user.username || 'U')[0].toUpperCase()}</span>
          <div>
            <div className="cmd-name t-display">{user.display_name || user.username}</div>
            <div className="cmd-sub">
              <span className="rank-chip">
                {'★'.repeat(rank.stars)} {isFa ? rank.fa : rank.en}
              </span>
              <span>@{user.username}</span>
              <span>{isFa ? 'عضو از' : 'Enlisted'} {memberSince}</span>
            </div>
          </div>
        </div>
        <div className="cmd-actions">
          {[
            { id: 'identity', icon: '🎖️', label: isFa ? ' هویت' : 'Identity' },
            { id: 'stats', icon: '📊', label: isFa ? 'آمار' : 'Stats' },
            { id: 'nations', icon: '👑', label: isFa ? 'کشورها' : 'Nations' },
            { id: 'settings', icon: '⚙️', label: isFa ? 'تنظیمات' : 'Settings' },
          ].map(item => (
            <button key={item.id} onClick={() => setTab(item.id)} title={item.label}
              style={{
                width: '42px', height: '42px', borderRadius: '50%', cursor: 'pointer', fontSize: '1.05rem',
                background: tab === item.id ? 'rgba(214,172,69,0.16)' : 'radial-gradient(circle at 50% 32%, #1a2030 0%, #090c13 75%)',
                border: tab === item.id ? '1px solid var(--gold-light)' : '1px solid rgba(255,255,255,0.1)',
                boxShadow: tab === item.id ? '0 0 16px rgba(214,172,69,0.35)' : '0 4px 12px rgba(0,0,0,0.5)',
              }}>{item.icon}</button>
          ))}
        </div>
      </div>

      {/* ─── IDENTITY TAB ─── */}
      {tab === 'identity' && (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.9rem' }}>
            {/* Left: Player Identity */}
            <div className="nc-panel">
              <div className="nc-panel-header">{isFa ? ' هویت فرمانده' : 'Commander Identity'}</div>
              <div className="nc-panel-body">
                <div className="rank-ring" style={{ width: '80px', height: '80px', fontSize: '2rem', margin: '0 auto 0.8rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  {(user.display_name || user.username || 'U')[0].toUpperCase()}
                </div>
                <div className="t-display" style={{ textAlign: 'center', marginBottom: '0.3rem' }}>
                  {user.display_name || user.username}
                </div>
                <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.8rem', marginBottom: '1rem' }}>
                  @{user.username}
                </div>

                <div className="nc-divider" />

                <div className="nc-insignia" style={{ textAlign: 'center', margin: '0.8rem 0' }}>
                  <div style={{ fontSize: '1.1rem', marginBottom: '0.2rem' }}>
                    {'★'.repeat(rank.stars)}
                  </div>
                  <div style={{ color: 'var(--gold-light)', fontWeight: 600 }}>
                    {isFa ? rank.fa : rank.en}
                  </div>
                </div>

                <div className="nc-divider" />

                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textAlign: 'center', marginTop: '0.8rem' }}>
                  {isFa ? 'عضو از' : 'Enlisted'} {memberSince}
                </div>
              </div>
            </div>

            {/* Center: Command Summary */}
            <div className="nc-panel">
              <div className="nc-panel-header">{isFa ? 'خلاصه فرماندهی' : 'Command Summary'}</div>
              <div className="nc-panel-body">
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'کشورها' : 'Nations'}</span>
                  <span className="nc-stat-value">{countries.length}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'جنگ‌ها' : 'Wars Fought'}</span>
                  <span className="nc-stat-value">{s.total_wars || 0}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'خزانه کل' : 'Total Treasury'}</span>
                  <span className="nc-stat-value gold">{fmtMoney(s.total_treasury)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'درآمد روزانه' : 'Daily Income'}</span>
                  <span className="nc-stat-value green">{fmtMoney(s.infra_daily_income)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'نیروی نظامی' : 'Military Power'}</span>
                  <span className="nc-stat-value red">{fmtCompact(s.total_military)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'جمعیت' : 'Population'}</span>
                  <span className="nc-stat-value">{fmtCompact(s.total_population)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'تولید ناخالص' : 'GDP'}</span>
                  <span className="nc-stat-value cyan">{fmtMoney(s.total_gdp)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'رضایت متوسط' : 'Avg Approval'}</span>
                  <span className={`nc-stat-value ${s.avg_approval > 50 ? 'green' : 'red'}`}>
                    {s.avg_approval != null ? `${s.avg_approval.toFixed(1)}%` : '—'}
                  </span>
                </div>
              </div>
            </div>

            {/* Right: Achievements */}
            <div className="nc-panel">
              <div className="nc-panel-header">{isFa ? 'افتخارات' : 'Achievements'}</div>
              <div className="nc-panel-body nc-scroll" style={{ maxHeight: '400px' }}>
                <div className="nc-badge" style={{ marginBottom: '0.5rem' }}>
                  {isFa ? '🏅 اولین کشور' : '🏅 First Nation'}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'block' }}>
                    {countries.length > 0 ? (isFa ? 'کسب شده' : 'Earned') : (isFa ? 'قفل' : 'Locked')}
                  </span>
                </div>
                <div className="nc-badge" style={{ marginBottom: '0.5rem' }}>
                  {isFa ? '⚔️ جنگ‌سالار' : '⚔️ Warlord'}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'block' }}>
                    {(s.total_wars || 0) >= 1 ? (isFa ? 'کسب شده' : 'Earned') : (isFa ? 'قفل' : 'Locked')}
                  </span>
                </div>
                <div className="nc-badge" style={{ marginBottom: '0.5rem' }}>
                  {isFa ? '🏦 خزانه‌دار' : '🏦 Treasurer'}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'block' }}>
                    {(s.total_treasury || 0) >= 1000000 ? (isFa ? 'کسب شده' : 'Earned') : (isFa ? 'قفل' : 'Locked')}
                  </span>
                </div>
                <div className="nc-badge" style={{ marginBottom: '0.5rem' }}>
                  {isFa ? '🌍 امپراتور' : '🌍 Empire Builder'}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'block' }}>
                    {countries.length >= 3 ? (isFa ? 'کسب شده' : 'Earned') : (isFa ? 'قفل' : 'Locked')}
                  </span>
                </div>
                <div className="nc-badge" style={{ marginBottom: '0.5rem' }}>
                  {isFa ? '⭐ فرمانده عالی' : '⭐ High Command'}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', display: 'block' }}>
                    {rank.stars >= 4 ? (isFa ? 'کسب شده' : 'Earned') : (isFa ? 'قفل' : 'Locked')}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ─── STATS TAB ─── */}
      {tab === 'stats' && (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
          <div className="nc-panel">
            <div className="nc-panel-header">{isFa ? 'آمار دقیق' : 'Detailed Statistics'}</div>
            <div className="nc-panel-body">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '0.8rem' }}>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'خزانه کل' : 'Total Treasury'}</span>
                  <span className="nc-stat-value gold">{fmtMoney(s.total_treasury)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'درآمد روزانه' : 'Daily Income'}</span>
                  <span className="nc-stat-value green">{fmtMoney(s.infra_daily_income)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'نیروی نظامی' : 'Military Power'}</span>
                  <span className="nc-stat-value red">{fmtCompact(s.total_military)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'جمعیت' : 'Population'}</span>
                  <span className="nc-stat-value">{fmtCompact(s.total_population)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'تولید ناخالص' : 'GDP'}</span>
                  <span className="nc-stat-value cyan">{fmtMoney(s.total_gdp)}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'رضایت متوسط' : 'Avg Approval'}</span>
                  <span className={`nc-stat-value ${s.avg_approval > 50 ? 'green' : 'red'}`}>
                    {s.avg_approval != null ? `${s.avg_approval.toFixed(1)}%` : '—'}
                  </span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'جنگ‌ها' : 'Wars Fought'}</span>
                  <span className="nc-stat-value">{s.total_wars || 0}</span>
                </div>
                <div className="nc-stat">
                  <span className="nc-stat-label">{isFa ? 'کشورها' : 'Nations'}</span>
                  <span className="nc-stat-value">{countries.length}</span>
                </div>
              </div>
            </div>
          </div>

          {(s.infra_breakdown || []).length > 0 && (
            <div className="nc-panel" style={{ marginTop: '0.9rem' }}>
              <div className="nc-panel-header">{isFa ? 'زیرساخت‌ها' : 'Infrastructure'}</div>
              <div className="nc-panel-body nc-scroll" style={{ maxHeight: '300px' }}>
                {s.infra_breakdown.map((item, i) => (
                  <div key={i} className="nation-row" style={{ cursor: 'default' }}>
                    <span style={{ fontSize: '1.3rem' }}>{item.icon}</span>
                    <span className="nation-meta">
                      <span className="nation-name">{item.name}</span>
                      <br />
                      <span className="nation-sub">
                        {item.daily_income > 0 && <>💰 +{fmtMoney(item.daily_income)}/day · </>}
                        {item.approval > 0 && <>👍 +{item.approval}% · </>}
                        ×{item.count}
                      </span>
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ─── NATIONS TAB ─── */}
      {tab === 'nations' && (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
          <div className="nc-panel">
            <div className="nc-panel-header">{isFa ? 'کشورهای تحت فرمان' : 'Nations Under Command'}</div>
            <div className="nc-panel-body nc-scroll" style={{ maxHeight: '500px' }}>
              {countries.length === 0 ? (
                <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.85rem', padding: '1rem' }}>
                  {isFa ? 'هنوز کشوری ندارید' : 'No nations yet'}
                  <br />
                  <button className="nc-btn nc-btn-primary" onClick={() => navigate(backTo)} style={{ marginTop: '0.5rem' }}>
                    {isFa ? 'انتخاب کشور' : 'Pick a Nation'}
                  </button>
                </div>
              ) : (
                countries.map(c => (
                  <div key={c.id} className="nation-row" onClick={() => navigate(`/countries/${c.id}`)}>
                    <span className="nation-meta">
                      <span className="nation-name">{c.name}</span>
                      <br />
                      <span className="nation-sub">
                        💰 {fmtMoney(c.treasury)} · ⚔️ {fmtCompact(c.military_power)} · 👥 {fmtCompact(c.population)} · 👍 {c.public_approval != null ? `${c.public_approval.toFixed(1)}%` : '—'}
                      </span>
                    </span>
                    <span className="nation-badges">
                      <span className={`nc-badge ${c.at_war ? 'badge-danger' : 'badge-success'}`}>
                        {c.at_war ? '⚔️' : '🕊️'}
                      </span>
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* ─── SETTINGS TAB ─── */}
      {tab === 'settings' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '0.9rem', animation: 'fadeIn 0.3s ease' }}>
          <div className="nc-panel">
            <div className="nc-panel-header">{isFa ? 'پروفایل' : 'Profile'}</div>
            <div className="nc-panel-body">
              <form onSubmit={handleUpdateProfile}>
                <div className="form-group">
                  <label>{t('auth.username')}</label>
                  <input type="text" value={user.username} disabled style={{ opacity: 0.6 }} />
                </div>
                <div className="form-group">
                  <label>{t('auth.email')}</label>
                  <input type="email" value={user.email} disabled style={{ opacity: 0.6 }} />
                </div>
                <div className="form-group">
                  <label>{t('auth.display_name')}</label>
                  <input type="text" value={displayName} onChange={e => setDisplayName(e.target.value)} />
                </div>
                <div className="form-group">
                  <label>{t('common.language')}</label>
                  <select value={language} onChange={e => handleLanguageChange(e.target.value)}>
                    <option value="en">{t('common.english')}</option>
                    <option value="fa">{t('common.farsi')}</option>
                  </select>
                </div>
                <button type="submit" className="nc-btn nc-btn-primary" style={{ width: '100%' }}>{t('common.save')}</button>
              </form>
            </div>
          </div>

          <div className="nc-panel">
            <div className="nc-panel-header">{isFa ? 'رمز عبور' : 'Password'}</div>
            <div className="nc-panel-body">
              <form onSubmit={handleChangePassword}>
                <div className="form-group">
                  <label>{isFa ? 'رمز فعلی' : 'Current Password'}</label>
                  <input type="password" value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} required />
                </div>
                <div className="form-group">
                  <label>{isFa ? 'رمز جدید' : 'New Password'}</label>
                  <input type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} required minLength={8} />
                </div>
                <div className="form-group">
                  <label>{t('auth.confirm_password')}</label>
                  <input type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} required minLength={8} />
                </div>
                <button type="submit" className="nc-btn nc-btn-primary" style={{ width: '100%' }}>{t('common.save')}</button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
