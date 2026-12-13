import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function Register({ onLogin }) {
    const { t } = useTranslation()
    const [form, setForm] = useState({ username: '', email: '', password: '', confirm_password: '', display_name: '' })
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e) => {
        e.preventDefault()
        setError('')
        const email = form.email.trim()
        const pw = form.password.trim()
        const cpw = form.confirm_password.trim()
        if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setError(t('auth.invalid_email') || 'Please enter a valid email address')
            return
        }
        if (pw !== cpw) {
            setError(t('auth.passwords_mismatch'))
            return
        }
        if (pw.length < 8) {
            setError(t('auth.password_too_short') || 'Password must be at least 8 characters')
            return
        }
        setLoading(true)
        try {
            await api.register({
                username: form.username.trim(),
                email: form.email.trim(),
                password: pw,
                confirm_password: cpw,
                display_name: form.display_name.trim(),
            })
            const { access, refresh } = await api.login({ username: form.username.trim(), password: pw })
            localStorage.setItem('eon-token', access)
            if (refresh) localStorage.setItem('eon-refresh', refresh)
            const user = await api.getMe()
            onLogin(user, access, refresh)
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="auth-page">
            <div className="auth-card">
                <div className="auth-logo">
                    <img src="/logo-nc.png" alt="NationCraft" style={{ height: '80px', filter: 'drop-shadow(0 0 20px rgba(201,168,76,0.5))' }} />
                </div>
                <h1>{t('auth.register_title')}</h1>
                <p className="auth-subtitle">{t('app_tagline')}</p>
                {error && <div className="alert alert-error">{error}</div>}
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>{t('auth.username')}</label>
                        <input type="text" value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} required minLength={3} maxLength={50} pattern="[a-zA-Z0-9_]+" />
                    </div>
                    <div className="form-group">
                        <label>{t('auth.email')}</label>
                        <input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} required />
                    </div>
                    <div className="form-group">
                        <label>{t('auth.display_name')}</label>
                        <input type="text" value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })} />
                    </div>
                    <div className="form-group">
                        <label>{t('auth.password')}</label>
                        <input type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} required minLength={8} maxLength={128} />
                    </div>
                    <div className="form-group">
                        <label>{t('auth.confirm_password')}</label>
                        <input type="password" value={form.confirm_password} onChange={e => setForm({ ...form, confirm_password: e.target.value })} required minLength={8} maxLength={128} />
                    </div>
                    <button type="submit" className="btn-gold btn-full" disabled={loading}>
                        {loading ? t('common.loading') : t('auth.register_btn')}
                    </button>
                </form>
                <p className="auth-switch">
                    {t('auth.has_account')} <Link to="/login">{t('auth.login_link')}</Link>
                </p>
            </div>
        </div>
    )
}
