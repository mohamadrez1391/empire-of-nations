import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function Login({ onLogin }) {
    const { t } = useTranslation()
    const [form, setForm] = useState({ username: '', password: '' })
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e) => {
        e.preventDefault()
        setError('')
        setLoading(true)
        try {
            const { access, refresh } = await api.login(form)
            // Save tokens BEFORE calling getMe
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
                <h1>{t('auth.login_title')}</h1>
                <p className="auth-subtitle">{t('app_tagline')}</p>
                {error && <div className="alert alert-error">{error}</div>}
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>{t('auth.username')}</label>
                        <input type="text" value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} required />
                    </div>
                    <div className="form-group">
                        <label>{t('auth.password')}</label>
                        <input type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} required />
                    </div>
                    <button type="submit" className="btn-gold btn-full" disabled={loading}>
                        {loading ? t('common.loading') : t('auth.login_btn')}
                    </button>
                </form>
                <p className="auth-switch">
                    {t('auth.no_account')} <Link to="/register">{t('auth.register_link')}</Link>
                </p>
            </div>
        </div>
    )
}
