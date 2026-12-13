import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'

const ERA_OPTIONS = [
    { value: 'ww1', labelFa: 'جنگ جهانی اول' },
    { value: 'ww2', labelFa: 'جنگ جهانی دوم' },
    { value: 'cold_war', labelFa: 'جنگ سرد' },
    { value: 'modern', labelFa: 'عصر مدرن' },
]

const EQUIPMENT_CATEGORIES = [
    { value: 'infantry', labelFa: 'پیاده‌نظام' },
    { value: 'armor', labelFa: 'زرهی' },
    { value: 'artillery', labelFa: 'توپخانه' },
    { value: 'air_defense', labelFa: 'پدافند' },
    { value: 'air_force', labelFa: 'هوایی' },
    { value: 'drones', labelFa: 'پهپاد' },
    { value: 'navy', labelFa: 'دریایی' },
    { value: 'missiles', labelFa: 'موشک' },
    { value: 'cyber', labelFa: 'سایبری' },
    { value: 'special', labelFa: 'ویژه' },
    { value: 'space', labelFa: 'فضا' },
]

const INPUT_STYLE = { width: '100%', padding: '0.5rem', background: '#0c0e18', border: '1px solid #1a1c2e', borderRadius: '8px', color: '#e8e8f0', fontSize: '0.85rem', direction: 'rtl' }
const LABEL_STYLE = { display: 'block', color: '#7878a0', fontSize: '0.7rem', marginBottom: '0.25rem' }

export default function AdminPanel() {
    const { i18n } = useTranslation()
    const navigate = useNavigate()
    const [adminToken, setAdminToken] = useState(null)
    const [tab, setTab] = useState('dashboard')
    const [loginForm, setLoginForm] = useState({ username: '', password: '' })
    const [loginError, setLoginError] = useState('')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')
    const [authenticated, setAuthenticated] = useState(false)
    const [stats, setStats] = useState({})
    const [worlds, setWorlds] = useState([])
    const [users, setUsers] = useState([])
    const [equipment, setEquipment] = useState([])
    const [events, setEvents] = useState([])
    const [worldForm, setWorldForm] = useState({
        name: '', era: 'modern', max_players: 0,
        game_start_hour: 9, game_end_hour: 3, hours_per_day: 3, total_days: 4
    })

    // Check for existing valid token on mount
    useEffect(() => {
        const savedToken = localStorage.getItem('eon-admin-token')
        if (savedToken) {
            fetch('/api/v1/admin/stats/', {
                headers: { 'Authorization': `Bearer ${savedToken}`, 'Content-Type': 'application/json' }
            }).then(res => {
                if (res.ok) { setAdminToken(savedToken); setAuthenticated(true) }
                else { localStorage.removeItem('eon-admin-token'); setAdminToken(null); setAuthenticated(false) }
            }).catch(() => { localStorage.removeItem('eon-admin-token'); setAdminToken(null); setAuthenticated(false) })
        }
    }, [])

    const doFetch = async (url, opts = {}) => {
        const res = await fetch(url, {
            headers: { 'Authorization': `Bearer ${adminToken}`, 'Content-Type': 'application/json' },
            ...opts
        })
        if (res.status === 401) {
            localStorage.removeItem('eon-admin-token')
            setAdminToken(null)
            setAuthenticated(false)
            throw new Error('جلسه تمام شد. دوباره وارد شوید.')
        }
        if (!res.ok) {
            const err = await res.json().catch(() => ({}))
            throw new Error(err.detail || `خطای HTTP ${res.status}`)
        }
        const text = await res.text()
        return text ? JSON.parse(text) : {}
    }

    const loadStats = async () => { try { setStats(await doFetch('/api/v1/admin/stats/')); setError('') } catch (e) { setError(e.message) } }
    const loadWorlds = async () => { try { setWorlds(await doFetch('/api/v1/admin/worlds/')); setError('') } catch (e) { setError(e.message) } }
    const loadUsers = async () => { try { setUsers(await doFetch('/api/v1/admin/users/')); setError('') } catch (e) { setError(e.message) } }
    const loadEquipment = async () => { try { setEquipment(await doFetch('/api/v1/admin/equipment/')); setError('') } catch (e) { setError(e.message) } }
    const loadEvents = async () => { try { setEvents(await doFetch('/api/v1/admin/events/')); setError('') } catch (e) { setError(e.message) } }

    useEffect(() => {
        if (authenticated && adminToken) {
            setLoading(true)
            Promise.all([loadStats(), loadWorlds()]).finally(() => setLoading(false))
        }
    }, [authenticated, adminToken])

    useEffect(() => {
        if (authenticated && adminToken) {
            if (tab === 'users') loadUsers()
            if (tab === 'equipment') loadEquipment()
            if (tab === 'events') loadEvents()
        }
    }, [tab, authenticated, adminToken])

    const handleLogin = async (e) => {
        e.preventDefault()
        setLoginError('')
        setLoading(true)
        try {
            const res = await fetch('/api/v1/admin/login/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(loginForm)
            })
            const data = await res.json()
            if (!res.ok) throw new Error(data.detail || 'ورود ناموفق بود')
            localStorage.setItem('eon-admin-token', data.access)
            setAdminToken(data.access)
            setAuthenticated(true)
        } catch (err) { setLoginError(err.message) }
        finally { setLoading(false) }
    }

    const handleLogout = () => {
        localStorage.removeItem('eon-admin-token')
        setAdminToken(null)
        setAuthenticated(false)
        setStats({}); setWorlds([]); setUsers([]); setEquipment([]); setEvents([])
    }

    const handleCreateWorld = async (e) => {
        e.preventDefault()
        try {
            await doFetch('/api/v1/admin/worlds/', { method: 'POST', body: JSON.stringify(worldForm) })
            loadWorlds()
            setWorldForm({ name: '', era: 'modern', max_players: 0, game_start_hour: 9, game_end_hour: 3, hours_per_day: 3, total_days: 4 })
        } catch (err) { alert(err.message) }
    }


    const handleDeleteWorld = async (id) => {
        if (!confirm('این دنیا حذف شود؟')) return
        try { await doFetch('/api/v1/admin/worlds/' + id + '/', { method: 'DELETE' }); loadWorlds() } catch (e) { alert('خطا: ' + e.message) }
    }

    const handleBulkCreateCountries = async (id) => {
        if (!confirm('کشورهای پیش‌فرض برای این دنیا ساخته شود؟')) return
        try {
            const result = await doFetch('/api/v1/admin/worlds/' + id + '/countries/', { method: 'POST' })
            alert(result.count + ' کشور ساخته شد!')
            loadWorlds()
        } catch (e) { alert(e.message) }
    }
    const handleDeleteEquipment = async (id) => {
        if (!confirm('این تجهیزات حذف شود؟')) return
        try { await doFetch(`/api/v1/admin/equipment/${id}/`, { method: 'DELETE' }); loadEquipment() } catch (e) { alert(e.message) }
    }

    const handleAddEquipment = async (data) => {
        try { await doFetch('/api/v1/admin/equipment/', { method: 'POST', body: JSON.stringify(data) }); loadEquipment() } catch (e) { alert(e.message) }
    }

    // ═══ Login Screen ═══
    if (!authenticated) {
        return (
            <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#06070d' }}>
                <div style={{ background: '#0e1019', border: '1px solid #1a1c2e', borderRadius: '16px', padding: '2.5rem', width: '100%', maxWidth: '400px', boxShadow: '0 8px 48px rgba(0,0,0,0.7)' }}>
                    <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
                        <svg viewBox="0 0 60 60" width="50" height="50" style={{ marginBottom: '0.5rem' }}>
                            <circle cx="30" cy="30" r="28" fill="none" stroke="#e84057" strokeWidth="2"/>
                            <path d="M30 8 L34 22 L48 22 L37 32 L41 46 L30 36 L19 46 L23 32 L12 22 L26 22 Z" fill="#e84057" opacity="0.9"/>
                        </svg>
                        <h1 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", fontSize: '1.5rem' }}>پنل ادمین</h1>
                        <p style={{ color: '#4a4a6a', fontSize: '0.85rem' }}>وردواَر</p>
                    </div>
                    {loginError && <div style={{ padding: '0.6rem', background: 'rgba(232,64,87,0.15)', border: '1px solid #e84057', borderRadius: '8px', color: '#e84057', marginBottom: '1rem', fontSize: '0.85rem', textAlign: 'center' }}>{loginError}</div>}
                    <form onSubmit={handleLogin}>
                        <div style={{ marginBottom: '1rem' }}>
                            <label style={LABEL_STYLE}>نام کاربری</label>
                            <input type="text" value={loginForm.username} onChange={e => setLoginForm({ ...loginForm, username: e.target.value })}
                                style={INPUT_STYLE} onFocus={e => e.target.style.borderColor = '#e84057'} onBlur={e => e.target.style.borderColor = '#1a1c2e'} required />
                        </div>
                        <div style={{ marginBottom: '1.5rem' }}>
                            <label style={LABEL_STYLE}>رمز عبور</label>
                            <input type="password" value={loginForm.password} onChange={e => setLoginForm({ ...loginForm, password: e.target.value })}
                                style={INPUT_STYLE} onFocus={e => e.target.style.borderColor = '#e84057'} onBlur={e => e.target.style.borderColor = '#1a1c2e'} required />
                        </div>
                        <button type="submit" disabled={loading}
                            style={{ width: '100%', padding: '0.8rem', background: 'linear-gradient(135deg, #e84057, #c03040)', color: 'white', border: 'none', borderRadius: '8px', fontWeight: 700, fontSize: '0.9rem', cursor: loading ? 'not-allowed' : 'pointer', opacity: loading ? 0.7 : 1 }}>
                            {loading ? 'در حال ورود...' : 'ورود'}
                        </button>
                    </form>
                    <div style={{ textAlign: 'center', marginTop: '1rem' }}>
                        <button onClick={() => navigate('/')} style={{ background: 'transparent', border: 'none', color: '#7878a0', cursor: 'pointer', fontSize: '0.8rem' }}>← بازگشت به بازی</button>
                    </div>
                </div>
            </div>
        )
    }

    // ═══ Main Panel ═══
    const TABS = [
        { id: 'dashboard', icon: '📊', label: 'داشبورد' },
        { id: 'worlds', icon: '🌍', label: 'دنیاها' },
        { id: 'users', icon: '👥', label: 'کاربران' },
        { id: 'equipment', icon: '⚔️', label: 'تجهیزات' },
        { id: 'events', icon: '📜', label: 'رویدادها' },
    ]

    return (
        <div style={{ display: 'flex', height: '100%', background: '#06070d' }}>
            {/* Sidebar */}
            <nav style={{ width: '220px', background: '#0a0c16', borderRight: '1px solid #1a1c2e', padding: '1.5rem 0', display: 'flex', flexDirection: 'column', flexShrink: 0, position: 'relative', height: '100%' }}>
                <div style={{ padding: '0 1rem', marginBottom: '1.5rem' }}>
                    <h2 style={{ color: '#e84057', fontSize: '1rem', fontFamily: "'Orbitron', sans-serif" }}>پنل ادمین</h2>
                    <p style={{ color: '#4a4a6a', fontSize: '0.7rem', marginTop: '0.25rem' }}>وردواَر</p>
                </div>
                <div style={{ flex: 1, padding: '0 0.5rem' }}>
                    {TABS.map(tb => (
                        <button key={tb.id} onClick={() => setTab(tb.id)}
                            style={{ width: '100%', textAlign: 'right', padding: '0.6rem 0.8rem', background: tab === tb.id ? '#e84057' : 'transparent', color: tab === tb.id ? 'white' : '#7878a0', border: 'none', borderRadius: '8px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: tab === tb.id ? 700 : 400, marginBottom: '0.25rem', transition: 'all 0.2s' }}>
                            {tb.icon} {tb.label}
                        </button>
                    ))}
                </div>
                <div style={{ padding: '0.75rem' }}>
                    <button onClick={() => { loadStats(); loadWorlds() }} style={{ width: '100%', padding: '0.5rem', background: '#e84057', color: 'white', border: 'none', borderRadius: '8px', cursor: 'pointer', fontSize: '0.8rem', fontWeight: 600, marginBottom: '0.5rem' }}>🔄 بروزرسانی</button>
                    <button onClick={handleLogout} style={{ width: '100%', padding: '0.5rem', background: 'transparent', border: '1px solid #1a1c2e', borderRadius: '8px', cursor: 'pointer', color: '#7878a0', fontSize: '0.8rem' }}>خروج</button>
                </div>
            </nav>

            {/* Content */}
            <div style={{ flex: 1, padding: '2rem', overflowY: 'auto' }}>
                {error && <div style={{ padding: '0.75rem', background: 'rgba(232,64,87,0.15)', border: '1px solid #e84057', borderRadius: '8px', color: '#e84057', marginBottom: '1rem', fontSize: '0.85rem' }}>⚠️ {error}</div>}

                {/* ═══ Dashboard ═══ */}
                {tab === 'dashboard' && (
                    <div>
                        <h2 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", marginBottom: '1.5rem', fontSize: '1.3rem' }}>📊 داشبورد</h2>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: '1rem' }}>
                            {[
                                { label: 'کاربران', value: stats.users || 0, color: '#e84057' },
                                { label: 'کاربران فعال', value: stats.active_users || 0, color: '#34d399' },
                                { label: 'دنیاها', value: stats.worlds || 0, color: '#e84057' },
                                { label: 'کشورها', value: stats.countries || 0, color: '#e84057' },
                                { label: 'اشغال شده', value: stats.occupied || 0, color: '#34d399' },
                                { label: 'خالی', value: stats.available || 0, color: '#38bdf8' },
                                { label: 'در جنگ', value: stats.at_war || 0, color: '#e84057' },
                                { label: 'کل خزانه', value: `$${(stats.total_treasury || 0).toLocaleString()}`, color: '#e84057' },
                                { label: 'نیروی نظامی', value: (stats.total_military || 0).toLocaleString(), color: '#e84057' },
                                { label: 'تجهیزات', value: (stats.units || 0).toLocaleString(), color: '#34d399' },
                                { label: 'ساختمان‌ها', value: stats.buildings || 0, color: '#34d399' },
                                { label: 'ائتلاف‌ها', value: stats.alliances || 0, color: '#e84057' },
                                { label: 'نبردها', value: stats.battles || 0, color: '#e84057' },
                                { label: 'رضایت متوسط', value: `${stats.avg_approval || 0}%`, color: '#34d399' },
                                { label: 'فناوری متوسط', value: `سطح ${stats.avg_tech || 0}`, color: '#e84057' },
                            ].map((s, i) => (
                                <div key={i} style={{ padding: '1.25rem', background: '#0e1019', border: '1px solid #1a1c2e', borderRadius: '12px', textAlign: 'center', transition: 'all 0.3s' }}
                                    onMouseOver={e => { e.currentTarget.style.borderColor = '#e84057'; e.currentTarget.style.transform = 'translateY(-2px)' }}
                                    onMouseOut={e => { e.currentTarget.style.borderColor = '#1a1c2e'; e.currentTarget.style.transform = 'none' }}>
                                    <div style={{ fontFamily: "'Orbitron', sans-serif", color: s.color, fontWeight: 700, fontSize: '1.3rem' }}>{s.value}</div>
                                    <div style={{ color: '#4a4a6a', fontSize: '0.75rem', marginTop: '0.25rem' }}>{s.label}</div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* ═══ Worlds ═══ */}
                {tab === 'worlds' && (
                    <div>
                        <h2 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", marginBottom: '1.5rem', fontSize: '1.3rem' }}>🌍 دنیاها</h2>

                        {/* Create World Form */}
                        <div style={{ background: '#0e1019', border: '1px solid #1a1c2e', borderRadius: '12px', padding: '1.5rem', marginBottom: '1.5rem' }}>
                            <h3 style={{ color: '#e84057', marginBottom: '1rem', fontSize: '0.95rem' }}>🌍 ایجاد دنیای جدید</h3>
                            <form onSubmit={handleCreateWorld}>
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: '0.75rem', marginBottom: '1rem' }}>
                                    <div>
                                        <label style={LABEL_STYLE}>نام دنیا</label>
                                        <input type="text" value={worldForm.name} onChange={e => setWorldForm({ ...worldForm, name: e.target.value })} style={INPUT_STYLE} required />
                                    </div>
                                    <div>
                                        <label style={LABEL_STYLE}>دوره زمانی</label>
                                        <select value={worldForm.era} onChange={e => setWorldForm({ ...worldForm, era: e.target.value })} style={INPUT_STYLE}>
                                            {ERA_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.labelFa}</option>)}
                                        </select>
                                    </div>
                                    <div>
                                        <label style={LABEL_STYLE}>حداکثر بازیکن</label>
                                        <input type="number" value={worldForm.max_players} onChange={e => setWorldForm({ ...worldForm, max_players: parseInt(e.target.value) || 0 })} min="0" style={INPUT_STYLE} />
                                    </div>
                                </div>
                                <div style={{ borderTop: '1px solid #1a1c2e', paddingTop: '0.75rem', marginBottom: '0.75rem' }}>
                                    <div style={{ color: '#38bdf8', fontSize: '0.75rem', fontWeight: 600, marginBottom: '0.5rem' }}>⏰ زمان‌بندی بازی (به وقت ایران)</div>
                                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: '0.75rem' }}>
                                        <div>
                                            <label style={LABEL_STYLE}>ساعت شروع</label>
                                            <input type="number" value={worldForm.game_start_hour} onChange={e => setWorldForm({ ...worldForm, game_start_hour: parseInt(e.target.value) || 0 })} min="0" max="23" style={{...INPUT_STYLE, borderColor: '#38bdf8'}} />
                                            <div style={{ color: '#4a4a6a', fontSize: '0.6rem', marginTop: '0.2rem' }}>مثلاً 9 = 9 صبح</div>
                                        </div>
                                        <div>
                                            <label style={LABEL_STYLE}>ساعت پایان</label>
                                            <input type="number" value={worldForm.game_end_hour} onChange={e => setWorldForm({ ...worldForm, game_end_hour: parseInt(e.target.value) || 0 })} min="0" max="23" style={{...INPUT_STYLE, borderColor: '#38bdf8'}} />
                                            <div style={{ color: '#4a4a6a', fontSize: '0.6rem', marginTop: '0.2rem' }}>مثلاً 3 = 3 صبح</div>
                                        </div>
                                        <div>
                                            <label style={LABEL_STYLE}>ساعت در روز</label>
                                            <input type="number" value={worldForm.hours_per_day} onChange={e => setWorldForm({ ...worldForm, hours_per_day: parseInt(e.target.value) || 1 })} min="1" max="24" style={{...INPUT_STYLE, borderColor: '#38bdf8'}} />
                                            <div style={{ color: '#4a4a6a', fontSize: '0.6rem', marginTop: '0.2rem' }}>هر چند ساعت یه نوبت</div>
                                        </div>
                                        <div>
                                            <label style={LABEL_STYLE}>تعداد روزها</label>
                                            <input type="number" value={worldForm.total_days} onChange={e => setWorldForm({ ...worldForm, total_days: parseInt(e.target.value) || 1 })} min="1" style={{...INPUT_STYLE, borderColor: '#38bdf8'}} />
                                            <div style={{ color: '#4a4a6a', fontSize: '0.6rem', marginTop: '0.2rem' }}>کل مدت بازی</div>
                                        </div>
                                    </div>
                                </div>
                                <button type="submit" style={{ width: '100%', padding: '0.7rem', background: '#e84057', color: 'white', border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: 600, fontSize: '0.9rem' }}>🌍 ایجاد دنیا</button>
                            </form>
                        </div>

                        {/* Worlds List */}
                        {worlds.map(w => (
                            <div key={w.id} style={{ background: '#0e1019', border: '1px solid #1a1c2e', borderRadius: '12px', padding: '1rem', marginBottom: '0.75rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
                                <div>
                                    <h3 style={{ color: '#e84057', fontSize: '0.95rem', marginBottom: '0.25rem' }}>{w.name}</h3>
                                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                                        <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: '#0c0e18', color: '#7878a0' }}>{w.era}</span>
                                        <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: 'rgba(52,211,153,0.15)', color: '#34d399' }}>فعال</span>
                                        <span style={{ color: '#7878a0', fontSize: '0.8rem' }}>نوبت {w.turn} | {w.country_count || 0} بازیکن</span>
                                    </div>
                                    <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem', fontSize: '0.75rem', color: '#38bdf8' }}>
                                        <span>🕐 {w.game_start_hour || 9}:00 - {w.game_end_hour || 3}:00</span>
                                        <span>⏱ {w.hours_per_day || 3} ساعت/روز</span>
                                        <span>📅 {w.total_days || 4} روز</span>
                                    </div>
                                </div>
                                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                                    {(!w.country_count || w.country_count === 0) && (
                                        <button onClick={() => handleBulkCreateCountries(w.id)} style={{ padding: '0.35rem 0.75rem', background: '#34d399', color: '#06070d', border: 'none', borderRadius: '8px', cursor: 'pointer', fontSize: '0.8rem', fontWeight: 600 }}>+ ایجاد کشورها</button>
                                    )}
                                    <button onClick={() => handleDeleteWorld(w.id)} style={{ padding: '0.35rem 0.75rem', background: 'transparent', border: '1px solid #e84057', color: '#e84057', borderRadius: '8px', cursor: 'pointer', fontSize: '0.8rem' }}>🗑 حذف</button>
                                </div>
                            </div>
                        ))}
                        {worlds.length === 0 && <p style={{ color: '#4a4a6a', textAlign: 'center', padding: '2rem' }}>هنوز دنیایی وجود ندارد</p>}
                    </div>
                )}

                {/* ═══ Users ═══ */}
                {tab === 'users' && (
                    <div>
                        <h2 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", marginBottom: '1.5rem', fontSize: '1.3rem' }}>👥 کاربران ({users.length})</h2>
                        <div style={{ overflowX: 'auto' }}>
                            <table style={{ width: '100%', borderCollapse: 'collapse', background: '#0e1019', borderRadius: '12px', overflow: 'hidden' }}>
                                <thead>
                                    <tr>
                                        {['شناسه', 'نام کاربری', 'ایمیل', 'کشورها', 'وضعیت', 'تاریخ عضویت'].map(h => (
                                            <th key={h} style={{ padding: '0.75rem', textAlign: 'right', background: '#0a0c16', color: '#e84057', fontSize: '0.8rem' }}>{h}</th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {users.map(u => (
                                        <tr key={u.id} style={{ borderBottom: '1px solid #1a1c2e' }}>
                                            <td style={{ padding: '0.75rem', fontSize: '0.85rem' }}>{u.id}</td>
                                            <td style={{ padding: '0.75rem', fontWeight: 600 }}>{u.display_name || u.username}</td>
                                            <td style={{ padding: '0.75rem', fontSize: '0.8rem', color: '#7878a0' }}>{u.email}</td>
                                            <td style={{ padding: '0.75rem' }}>
                                                {(u.countries || []).map(c => (
                                                    <span key={c.id} style={{ padding: '0.1rem 0.4rem', background: '#0c0e18', borderRadius: '4px', fontSize: '0.7rem', marginLeft: '0.25rem' }}>{c.name}</span>
                                                ))}
                                                {(!u.countries || u.countries.length === 0) && <span style={{ color: '#4a4a6a', fontSize: '0.8rem' }}>-</span>}
                                            </td>
                                            <td style={{ padding: '0.75rem' }}>
                                                <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: u.is_active ? 'rgba(52,211,153,0.15)' : 'rgba(232,64,87,0.15)', color: u.is_active ? '#34d399' : '#e84057' }}>
                                                    {u.is_active ? 'فعال' : 'غیرفعال'}
                                                </span>
                                                {u.is_superuser && <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: 'rgba(245,158,11,0.15)', color: '#f59e0b', marginLeft: '0.25rem' }}>ادمین</span>}
                                            </td>
                                            <td style={{ padding: '0.75rem', fontSize: '0.75rem', color: '#7878a0' }}>{new Date(u.date_joined).toLocaleDateString('fa-IR')}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                        {users.length === 0 && <p style={{ color: '#4a4a6a', textAlign: 'center', padding: '2rem' }}>کاربری یافت نشد</p>}
                    </div>
                )}

                {/* ═══ Equipment ═══ */}
                {tab === 'equipment' && (
                    <div>
                        <h2 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", marginBottom: '1.5rem', fontSize: '1.3rem' }}>⚔️ تجهیزات ({equipment.length})</h2>
                        <div style={{ overflowX: 'auto' }}>
                            <table style={{ width: '100%', borderCollapse: 'collapse', background: '#0e1019', borderRadius: '12px', overflow: 'hidden' }}>
                                <thead>
                                    <tr>
                                        {['نام', 'دسته‌بندی', 'قیمت', 'قدرت', 'دفاع', 'برد', 'تعداد', 'عملیات'].map(h => (
                                            <th key={h} style={{ padding: '0.75rem', textAlign: 'right', background: '#0a0c16', color: '#e84057', fontSize: '0.8rem' }}>{h}</th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {equipment.map(e => (
                                        <tr key={e.id} style={{ borderBottom: '1px solid #1a1c2e' }}>
                                            <td style={{ padding: '0.75rem', fontWeight: 600, fontSize: '0.85rem' }}>{e.name}</td>
                                            <td style={{ padding: '0.75rem' }}><span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: '#0c0e18', color: '#7878a0' }}>{e.category}</span></td>
                                            <td style={{ padding: '0.75rem', color: '#e84057' }}>${e.price.toLocaleString()}</td>
                                            <td style={{ padding: '0.75rem', color: '#e84057' }}>⚔️{e.power}</td>
                                            <td style={{ padding: '0.75rem', color: '#34d399' }}>🛡️{e.defense}</td>
                                            <td style={{ padding: '0.75rem' }}>{e.range_km > 0 ? `${e.range_km}km` : '-'}</td>
                                            <td style={{ padding: '0.75rem' }}>{e.quantity_per_purchase}</td>
                                            <td style={{ padding: '0.75rem' }}>
                                                <button onClick={() => handleDeleteEquipment(e.id)} style={{ padding: '0.3rem 0.6rem', background: 'transparent', border: '1px solid #e84057', color: '#e84057', borderRadius: '6px', cursor: 'pointer', fontSize: '0.75rem' }}>🗑 حذف</button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                        {equipment.length === 0 && <p style={{ color: '#4a4a6a', textAlign: 'center', padding: '2rem' }}>تجهیزاتی تعریف نشده</p>}
                    </div>
                )}

                {/* ═══ Events ═══ */}
                {tab === 'events' && (
                    <div>
                        <h2 style={{ color: '#e84057', fontFamily: "'Orbitron', sans-serif", marginBottom: '1.5rem', fontSize: '1.3rem' }}>📜 رویدادها ({events.length})</h2>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                            {events.map(e => (
                                <div key={e.id} style={{ display: 'flex', gap: '0.75rem', padding: '0.6rem 0.75rem', background: '#0e1019', borderRadius: '8px', fontSize: '0.85rem', alignItems: 'center' }}>
                                    <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: '#0c0e18', color: '#e84057', whiteSpace: 'nowrap' }}>{e.world_name}</span>
                                    <span style={{ padding: '0.15rem 0.5rem', borderRadius: '999px', fontSize: '0.7rem', background: '#0c0e18', color: '#7878a0' }}>{e.category}</span>
                                    <span style={{ flex: 1, color: '#e8e8f0' }}>{e.message}</span>
                                    <span style={{ fontSize: '0.7rem', color: '#4a4a6a', whiteSpace: 'nowrap' }}>{new Date(e.created_at).toLocaleString('fa-IR')}</span>
                                </div>
                            ))}
                            {events.length === 0 && <p style={{ color: '#4a4a6a', textAlign: 'center', padding: '2rem' }}>هنوز رویدادی وجود ندارد</p>}
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}
