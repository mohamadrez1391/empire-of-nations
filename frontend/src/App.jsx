import { useState, useEffect, useCallback, Component } from 'react'
import { Routes, Route, Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from './api/client'
import { fmtCompact } from './utils/format'
import Login from './pages/Login'
import Register from './pages/Register'
import PlayerHQ from './pages/PlayerHQ'
import WorldSelect from './pages/WorldSelect'
import CountryLobby from './pages/CountryLobby'
import FullMap from './pages/FullMap'
import AdminPanel from './pages/AdminPanel'
import Profile from './pages/Profile'
import Market from './pages/Market'
import BattleScreen from './pages/Battle'
import Diplomacy from './pages/Diplomacy'
import Technology from './pages/Technology'
import './styles/hq.css'
import './styles/worldselect.css'
import './styles/lobby.css'
import './styles/diplomatic-chamber.css'

/* ═══════════════════════════════════════════════════════════════════
   Error Boundary
   ═══════════════════════════════════════════════════════════════════ */
class ErrorBoundary extends Component {
    constructor(props) {
        super(props)
        this.state = { hasError: false, error: null }
    }
    static getDerivedStateFromError(error) {
        return { hasError: true, error }
    }
    render() {
        if (this.state.hasError) {
            return (
                <div className="loading-screen" style={{ flexDirection: 'column', gap: '1rem' }}>
                    <h2 style={{ color: 'var(--danger)', fontFamily: 'var(--font-game)' }}>Something went wrong</h2>
                    <p style={{ color: 'var(--text-secondary)' }}>{this.state.error?.message}</p>
                    <button className="btn btn-primary" onClick={() => { this.setState({ hasError: false }); window.location.reload() }}>
                        Reload
                    </button>
                </div>
            )
        }
        return this.props.children
    }
}

/* ═══════════════════════════════════════════════════════════════════
   Toast Notifications
   ═══════════════════════════════════════════════════════════════════ */
function Toast({ toasts, removeToast }) {
    return (
        <div className="toast-container">
            {toasts.map(t => (
                <div key={t.id} className={`toast toast-${t.type}`} onClick={() => removeToast(t.id)}>
                    <span>{t.message}</span>
                </div>
            ))}
        </div>
    )
}

/* ═══════════════════════════════════════════════════════════════════
   Language Switcher
   ═══════════════════════════════════════════════════════════════════ */
function LanguageSwitcher() {
    const { i18n } = useTranslation()
    const toggle = async () => {
        const newLang = i18n.language === 'en' ? 'fa' : 'en'
        i18n.changeLanguage(newLang)
        try { await api.updateLanguage(newLang) } catch {}
    }
    return (
        <button
            onClick={toggle}
            style={{
                padding: '0.35rem 0.8rem',
                fontSize: '0.7rem',
                fontWeight: 800,
                fontFamily: "'Orbitron','Cinzel',sans-serif",
                letterSpacing: '0.08em',
                color: '#c9a84c',
                background: 'rgba(201,168,76,0.08)',
                border: '1px solid rgba(201,168,76,0.2)',
                borderRadius: '8px',
                cursor: 'pointer',
                transition: 'all 0.3s',
                lineHeight: 1,
            }}
            onMouseOver={e => {
                e.currentTarget.style.background = 'rgba(201,168,76,0.18)'
                e.currentTarget.style.borderColor = 'rgba(201,168,76,0.5)'
                e.currentTarget.style.boxShadow = '0 0 15px rgba(201,168,76,0.15)'
            }}
            onMouseOut={e => {
                e.currentTarget.style.background = 'rgba(201,168,76,0.08)'
                e.currentTarget.style.borderColor = 'rgba(201,168,76,0.2)'
                e.currentTarget.style.boxShadow = 'none'
            }}
        >
            {i18n.language === 'en' ? 'فا' : 'EN'}
        </button>
    )
}

/* ═══════════════════════════════════════════════════════════════════
   War HUD — live command strip: primary nation, world turn, treasury,
   manpower, and strategic alert bell fed by real world events.
   Now a compact game-bar with gold/blue/steel tokens, no card.
   ═══════════════════════════════════════════════════════════════════ */
function WarHud() {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const [nation, setNation] = useState(null)
    const [turn, setTurn] = useState(null)
    const [alerts, setAlerts] = useState([])
    const [open, setOpen] = useState(false)

    const load = useCallback(async () => {
        try {
            const me = await api.getMe()
            const list = await api.getCountries(`owner_id=${me.id}`).catch(() => ({ items: [] }))
            const mine = Array.isArray(list) ? list : (list.items || [])
            if (mine.length === 0) return
            const primary = mine[0]
            setNation(primary)
            const world = await api.getWorld(primary.world_id).catch(() => null)
            if (world) setTurn(world.turn)
            const ev = await api.getWorldEvents(primary.world_id, 'limit=20').catch(() => [])
            const items = Array.isArray(ev) ? ev : (ev.items || ev || [])
            setAlerts(items.filter((e) => ['war', 'combat', 'diplomacy'].includes(e.category)).slice(0, 6))
        } catch { /* HUD is best-effort; pages carry full state */ }
    }, [])

    useEffect(() => {
        load()
        const t = setInterval(load, 60000)
        return () => clearInterval(t)
    }, [load])

    if (!nation) return null
    const k = (v) => (v == null ? '?' : fmtCompact(v));
    return (
        <nav className="nc-command-bar">
            <Link to={`/countries/${nation.id}`} className="nc-brand">
                <span>{nation.flag || '🏳️'}</span>
                <span>{nation.name.length > 12 ? nation.name.slice(0, 11) + '…' : nation.name}</span>
            </Link>
            <span className="nc-command-turn">🕰 {turn ?? '—'}</span>
            <span className="nc-command-res"><span>💰 ${k(nation.treasury)}</span><span>👥 ${k(nation.manpower)}</span></span>
            <button className="nc-bell nc-btn" onClick={() => setOpen((o) => !o)} title={isFa ? 'هشدارها' : 'Alerts'}>
                🔔{alerts.length > 0 && <span>{alerts.length}</span>}
            </button>
            {open && (
                <div className="nc-alert-drop">
                    {alerts.length === 0 && <div className="nc-empty">{isFa ? 'هشدار فعالی نیست.' : 'No active alerts.'}</div>}
                    {alerts.map((e, i) => (
                        <div key={i} className="nc-alert"><b>{e.category}</b> {e.message}</div>
                    ))}
                </div>
            )}
        </nav>
    )
}

/* ═══════════════════════════════════════════════════════════════════
   Epic Cinematic Landing Page
   ═══════════════════════════════════════════════════════════════════ */
function LandingPage() {
    const { t, i18n } = useTranslation()
    const navigate = useNavigate()
    const isFa = i18n.language === 'fa'
    const [hoveredEra, setHoveredEra] = useState(null)
    const [openFaq, setOpenFaq] = useState(null)
    const [scrolled, setScrolled] = useState(false)

    useEffect(() => {
        const onScroll = () => setScrolled(window.scrollY > 60)
        window.addEventListener('scroll', onScroll, { passive: true })
        return () => window.removeEventListener('scroll', onScroll)
    }, [])

    const faqItems = [
        { q: isFa ? 'چگونه بازی را شروع کنم؟' : 'How do I start playing?', a: isFa ? 'حساب کاربری بسازید، یک جهان انتخاب کنید، کشور خود را بسازید و شروع به ساخت امپراتوری کنید!' : 'Create an account, choose a world, create your country, and start building your empire!' },
        { q: isFa ? 'آیا می‌توانم با دوستان بازی کنم؟' : 'Can I play with friends?', a: isFa ? 'بله! با سایر بازیکنان ائتلاف تشکیل دهید، منابع را به اشتراک بگذارید و استراتژی‌های نظامی را هماهنگ کنید.' : 'Yes! Form alliances with other players, share resources, and coordinate military strategies.' },
        { q: isFa ? 'شرایط پیروزی چیست؟' : 'What are the victory conditions?', a: isFa ? 'از طریق برتری نظامی، سلطه اقتصادی، بزرگترین ائتلاف، رهبری فناوری یا نفوذ جهانی پیروز شوید.' : 'Win through military supremacy, economic dominance, the largest alliance, technological leadership, or global influence.' },
        { q: isFa ? 'سیستم منابع چگونه کار می‌کند؟' : 'How does the resource system work?', a: isFa ? 'کارخانه برای درآمد، پالایشگاه برای نفت، نیروگاه برای انرژی بسازید و در بازار جهانی معامله کنید.' : 'Build factories for income, refineries for oil, power plants for energy, and trade on the global market.' },
        { q: isFa ? 'آیا بازی رایگان است؟' : 'Is it free to play?', a: isFa ? 'بله، کاملاً رایگان. بدون پرداخت درون‌برنامه‌ای، بدون محدودیت زمانی، بدون مکانیزم پیروزی پولی.' : 'Yes, completely free. No in-app purchases, no time limits, no pay-to-win mechanics.' },
        { q: isFa ? 'آیا می‌توانم روی موبایل بازی کنم؟' : 'Can I play on mobile?', a: isFa ? 'بله! نیشن کرفت کاملاً واکنش‌گرا است و روی هر دستگاهی با مرورگر مدرن کار می‌کند.' : 'Yes! NationCraft is fully responsive and works on any device with a modern browser.' },
        { q: isFa ? 'جنگ‌ها چگونه کار می‌کنند؟' : 'How do wars work?', a: isFa ? 'به ملت‌های رقیب اعلام جنگ کنید، واحدهای نظامی خود را مستقر کنید و به صورت استراتژیک استان‌ها را تسخیر کنید.' : 'Declare war on rival nations, deploy your military units, and strategically attack provinces to conquer territory.' },
        { q: isFa ? 'رویدادهای جهانی چیست؟' : 'What are global events?', a: isFa ? 'رویدادهای پویای جهانی مانند بحران‌های اقتصادی، همه‌گیری و جهش‌های فناوری بر همه ملت‌ها تأثیر می‌گذارند.' : 'Dynamic world events like economic crises, pandemics, and tech breakthroughs affect all nations and create opportunities.' },
        { q: isFa ? 'آیا می‌توانم نوع حکومت کشورم را تغییر دهم؟' : 'Can I change my country\'s government?', a: isFa ? 'بله! از جمهوری، پادشاهی، دیکتاتوری یا حکومت دینی انتخاب کنید. هر کدام تأثیر متفاوتی بر بازی دارد.' : 'Yes! Choose from Republic, Monarchy, Dictatorship, or Theocracy. Each affects gameplay differently.' },
        { q: isFa ? 'ائتلاف‌ها چگونه کار می‌کنند؟' : 'How do alliances work?', a: isFa ? 'ائتلاف بسازید یا به آن بپیوندید، منابع را به اشتراک بگذارید، با متحدان گفتگو کنید و حملات هماهنگ انجام دهید.' : 'Create or join alliances, share resources, chat with allies, and coordinate attacks against common enemies.' },
    ]

    return (
        <div style={{ zoom: 0.9, minHeight: '100vh', fontFamily: "'Cinzel','Orbitron','Inter',sans-serif", color: '#e8e8f0', overflow: 'hidden', position: 'relative' }}>

            {/* ═══ KEYFRAME ANIMATIONS ═══ */}
            <style>{`
                @keyframes shimmer { 0%{background-position:-200% 0} 100%{background-position:200% 0} }
                @keyframes pulse { 0%,100%{opacity:.4;transform:scale(1)} 50%{opacity:1;transform:scale(1.2)} }
                @keyframes glow { 0%,100%{box-shadow:0 0 20px rgba(201,168,76,.3)} 50%{box-shadow:0 0 60px rgba(201,168,76,.7),0 0 120px rgba(201,168,76,.2)} }
                @keyframes goldPulse { 0%,100%{text-shadow:0 0 15px rgba(201,168,76,.6)} 50%{text-shadow:0 0 50px rgba(201,168,76,1),0 0 100px rgba(201,168,76,.5)} }
                @keyframes epicReveal { 0%{opacity:0;transform:scale(.15) rotate(-20deg);filter:blur(30px)} 50%{opacity:.8;transform:scale(1.1) rotate(3deg);filter:blur(0)} 100%{opacity:1;transform:scale(1) rotate(0);filter:blur(0)} }
                @keyframes fadeInUp { from{opacity:0;transform:translateY(80px)} to{opacity:1;transform:translateY(0)} }
                @keyframes fadeIn { from{opacity:0} to{opacity:1} }
                @keyframes scanline { 0%{transform:translateY(-100%)} 100%{transform:translateY(100vh)} }
                @keyframes rotateGlow { from{transform:rotate(0)} to{transform:rotate(360deg)} }
                @keyframes borderPulse { 0%,100%{border-color:rgba(201,168,76,.1)} 50%{border-color:rgba(201,168,76,.5)} }
                @keyframes glitch1 { 0%,100%{clip-path:inset(0 0 97% 0);transform:translate(0)} 15%{clip-path:inset(15% 0 65% 0);transform:translate(-6px,3px)} 30%{clip-path:inset(55% 0 15% 0);transform:translate(6px,-3px)} 50%{clip-path:inset(75% 0 0% 0);transform:translate(-4px,1px)} 70%{clip-path:inset(5% 0 85% 0);transform:translate(4px,-1px)} }
                @keyframes glitch2 { 0%,100%{clip-path:inset(97% 0 0 0);transform:translate(0)} 15%{clip-path:inset(65% 0 15% 0);transform:translate(6px,-3px)} 30%{clip-path:inset(15% 0 55% 0);transform:translate(-6px,3px)} 50%{clip-path:inset(0% 0 75% 0);transform:translate(4px,-1px)} 70%{clip-path:inset(85% 0 5% 0);transform:translate(-4px,1px)} }
                @keyframes textReveal { 0%{opacity:0;letter-spacing:1.2em;filter:blur(15px)} 100%{opacity:1;letter-spacing:.2em;filter:blur(0)} }
                @keyframes ringExpand { 0%{transform:scale(.6);opacity:.8} 100%{transform:scale(3);opacity:0} }
                @keyframes heroPulse { 0%,100%{transform:scale(1);filter:drop-shadow(0 0 40px rgba(201,168,76,.5)) drop-shadow(0 0 80px rgba(201,168,76,.2))} 50%{transform:scale(1.03);filter:drop-shadow(0 0 80px rgba(201,168,76,.8)) drop-shadow(0 0 160px rgba(201,168,76,.3))} }
                @keyframes aurora { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
                @keyframes shimmerBar { 0%{transform:translateX(-100%)} 100%{transform:translateX(250%)} }
                @keyframes breathe { 0%,100%{opacity:.02} 50%{opacity:.07} }
                @keyframes swordGlow { 0%,100%{filter:drop-shadow(0 0 5px rgba(201,168,76,.3))} 50%{filter:drop-shadow(0 0 20px rgba(201,168,76,.8))} }
                @keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-12px)} }
                @keyframes neonFlicker { 0%,100%{opacity:1} 41%{opacity:1} 42%{opacity:.8} 43%{opacity:1} 45%{opacity:.3} 46%{opacity:1} 50%{opacity:1} 55%{opacity:.7} 56%{opacity:1} }
                @keyframes morphBorder { 0%{border-radius:30% 70% 70% 30%/30% 30% 70% 70%} 25%{border-radius:58% 42% 75% 25%/76% 46% 54% 24%} 50%{border-radius:50% 50% 33% 67%/55% 27% 73% 45%} 75%{border-radius:33% 67% 58% 42%/63% 68% 32% 37%} 100%{border-radius:30% 70% 70% 30%/30% 30% 70% 70%} }
                @keyframes slideInLeft { from{opacity:0;transform:translateX(-60px)} to{opacity:1;transform:translateX(0)} }
                @keyframes slideInRight { from{opacity:0;transform:translateX(60px)} to{opacity:1;transform:translateX(0)} }
                @keyframes rotateIn { from{opacity:0;transform:rotate(-180deg) scale(.3)} to{opacity:1;transform:rotate(0) scale(1)} }
                @keyframes bounceIn { 0%{opacity:0;transform:scale(.3)} 50%{opacity:1;transform:scale(1.05)} 70%{transform:scale(.95)} 100%{transform:scale(1)} }
                @keyframes ripple { 0%{transform:scale(0);opacity:1} 100%{transform:scale(4);opacity:0} }
                @keyframes typewriter { from{width:0} to{width:100%} }
                @keyframes cursorBlink { 0%,100%{border-color:#c9a84c} 50%{border-color:transparent} }
                @keyframes hoverGlow { 0%,100%{box-shadow:0 0 20px rgba(201,168,76,.2)} 50%{box-shadow:0 0 40px rgba(201,168,76,.5),0 0 80px rgba(201,168,76,.2)} }
                @keyframes parallaxScroll { 0%{background-position:0 0} 100%{background-position:0 -200px} }
                @keyframes waveMove { 0%{transform:translateX(0)} 100%{transform:translateX(-50%)} }
                @keyframes hexRotate { 0%{transform:rotate(0deg)} 100%{transform:rotate(360deg)} }
                @keyframes shimmerText { 0%{background-position:-200% center} 100%{background-position:200% center} }
                .nc-glass {
                    background: rgba(8,8,20,0.4);
                    backdrop-filter: blur(20px) saturate(180%);
                    -webkit-backdrop-filter: blur(20px) saturate(180%);
                    border: 1px solid rgba(201,168,76,0.12);
                }
                .nc-glass-strong {
                    background: rgba(8,8,20,0.65);
                    backdrop-filter: blur(30px) saturate(200%);
                    -webkit-backdrop-filter: blur(30px) saturate(200%);
                    border: 1px solid rgba(201,168,76,0.18);
                }
                .nc-shimmer-text {
                    font-family: 'Cinzel','Orbitron',serif;
                    background: linear-gradient(90deg, #c9a84c 0%, #f5e6a3 20%, #c9a84c 40%, #f5e6a3 60%, #c9a84c 80%, #f5e6a3 100%);
                    background-size: 200% auto;
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    background-clip: text;
                    animation: shimmerText 4s linear infinite;
                }
                .nc-float-card {
                    transition: all 0.5s cubic-bezier(.175,.885,.32,1.275);
                }
                .nc-float-card:hover {
                    transform: translateY(-16px) scale(1.03);
                    box-shadow: 0 40px 100px rgba(0,0,0,.6), 0 0 60px rgba(201,168,76,.12);
                }
                .nc-hero-title {
                    font-family: 'Cinzel','Orbitron',serif;
                    font-size: clamp(2.5rem, 8vw, 5.5rem);
                    font-weight: 900;
                    line-height: 1.05;
                    letter-spacing: .08em;
                }
                .nc-nav-link {
                    color: #6a6a9a;
                    font-size: 0.85rem;
                    font-weight: 700;
                    letter-spacing: 0.06em;
                    text-decoration: none;
                    transition: all 0.3s;
                    padding: 0.5rem 1.2rem;
                    border-radius: 10px;
                    position: relative;
                    overflow: hidden;
                    display: flex;
                    align-items: center;
                    gap: 0.5rem;
                }
                .nc-nav-link .nc-nav-icon {
                    font-size: 1rem;
                    transition: all 0.3s;
                }
                .nc-nav-link::before {
                    content: '';
                    position: absolute;
                    bottom: 0; left: 50%; width: 0; height: 2px;
                    background: linear-gradient(90deg, transparent, #c9a84c, transparent);
                    transition: all 0.4s cubic-bezier(.175,.885,.32,1.275);
                    transform: translateX(-50%);
                }
                .nc-nav-link:hover {
                    color: #c9a84c;
                    background: rgba(201,168,76,0.06);
                }
                .nc-nav-link:hover::before {
                    width: 80%;
                }
                .nc-nav-link:hover .nc-nav-icon {
                    transform: scale(1.2);
                    filter: drop-shadow(0 0 6px rgba(201,168,76,0.5));
                }
                .nc-header-cta {
                    padding: 0.55rem 1.4rem;
                    font-family: 'Cinzel','Orbitron',serif;
                    font-size: 0.78rem;
                    font-weight: 800;
                    letter-spacing: .06em;
                    background: linear-gradient(135deg, #8b6914, #c9a84c, #f0d060);
                    background-size: 200% 200%;
                    color: #000;
                    border: none;
                    border-radius: 10px;
                    cursor: pointer;
                    transition: all 0.4s cubic-bezier(.175,.885,.32,1.275);
                    box-shadow: 0 4px 20px rgba(201,168,76,0.3);
                    white-space: nowrap;
                }
                .nc-header-cta:hover {
                    transform: translateY(-2px) scale(1.05);
                    box-shadow: 0 8px 30px rgba(201,168,76,0.5);
                    background-position: 100% 0;
                }
                .nc-cta-primary {
                    padding: 1.1rem 3rem;
                    font-family: 'Cinzel','Orbitron',serif;
                    font-size: 1rem;
                    font-weight: 800;
                    letter-spacing: .08em;
                    background: linear-gradient(135deg, #8b6914, #c9a84c, #f0d060);
                    background-size: 200% 200%;
                    color: #000;
                    border: none;
                    border-radius: 16px;
                    cursor: pointer;
                    transition: all 0.5s cubic-bezier(.175,.885,.32,1.275);
                    position: relative;
                    overflow: hidden;
                    box-shadow: 0 8px 40px rgba(201,168,76,.35), inset 0 1px 0 rgba(255,255,255,.2);
                }
                .nc-cta-primary::before {
                    content: '';
                    position: absolute;
                    top: -50%; left: -50%;
                    width: 200%; height: 200%;
                    background: linear-gradient(45deg, transparent, rgba(255,255,255,.15), transparent);
                    transform: rotate(45deg) translateX(-100%);
                    transition: transform 0.8s;
                }
                .nc-cta-primary:hover {
                    transform: translateY(-5px) scale(1.04);
                    box-shadow: 0 16px 60px rgba(201,168,76,.5), 0 0 100px rgba(201,168,76,.15);
                    background-position: 100% 0;
                }
                .nc-cta-primary:hover::before {
                    transform: rotate(45deg) translateX(100%);
                }
                .nc-cta-secondary {
                    padding: 1.1rem 3rem;
                    font-family: 'Cinzel','Orbitron',serif;
                    font-size: 1rem;
                    font-weight: 800;
                    letter-spacing: .08em;
                    background: rgba(8,8,20,0.6);
                    border: 1.5px solid rgba(201,168,76,0.3);
                    border-radius: 16px;
                    cursor: pointer;
                    color: #c9a84c;
                    transition: all 0.5s cubic-bezier(.175,.885,.32,1.275);
                    backdrop-filter: blur(10px);
                }
                .nc-cta-secondary:hover {
                    border-color: #c9a84c;
                    background: rgba(201,168,76,0.06);
                    transform: translateY(-5px);
                    box-shadow: 0 10px 40px rgba(201,168,76,.15);
                }
                .nc-faq-item {
                    background: rgba(8,8,20,0.35);
                    backdrop-filter: blur(15px);
                    border: 1px solid rgba(201,168,76,0.06);
                    border-radius: 16px;
                    overflow: hidden;
                    transition: all 0.4s;
                }
                .nc-faq-item:hover {
                    border-color: rgba(201,168,76,0.2);
                    background: rgba(8,8,20,0.5);
                }
                .nc-faq-item.active {
                    border-color: rgba(201,168,76,0.3);
                    box-shadow: 0 10px 40px rgba(0,0,0,.3), 0 0 20px rgba(201,168,76,.05);
                }
                .nc-era-card {
                    transition: all 0.5s cubic-bezier(.175,.885,.32,1.275);
                    cursor: pointer;
                    position: relative;
                    overflow: hidden;
                }
                .nc-era-card::before {
                    content: '';
                    position: absolute;
                    inset: 0;
                    background: radial-gradient(circle at 50% 120%, rgba(201,168,76,0.08), transparent 70%);
                    opacity: 0;
                    transition: opacity 0.5s;
                }
                .nc-era-card:hover::before {
                    opacity: 1;
                }
                .nc-era-card:hover {
                    transform: translateY(-8px) scale(1.04);
                    box-shadow: 0 20px 60px rgba(0,0,0,.5), 0 0 40px rgba(201,168,76,.1);
                }
                .nc-footer {
                    background: rgba(2,2,8,0.95);
                    backdrop-filter: blur(20px);
                    border-top: 1px solid rgba(201,168,76,0.1);
                    position: relative;
                    overflow: hidden;
                }
                .nc-footer::before {
                    content: '';
                    position: absolute;
                    top: 0; left: 0; right: 0;
                    height: 1px;
                    background: linear-gradient(90deg, transparent, rgba(201,168,76,0.4), transparent);
                }
                .nc-footer-link {
                    color: #6a6a9a;
                    text-decoration: none;
                    transition: all 0.3s;
                    font-size: 0.85rem;
                }
                .nc-footer-link:hover {
                    color: #c9a84c;
                    text-shadow: 0 0 10px rgba(201,168,76,.3);
                }
                .gold-text {
                    background: linear-gradient(135deg, #c9a84c 0%, #f0d060 25%, #c9a84c 50%, #8b6914 75%, #c9a84c 100%);
                    background-size: 200% auto;
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                    background-clip: text; animation: shimmer 3s linear infinite;
                    filter: drop-shadow(0 0 50px rgba(201,168,76,.3));
                }
            `}</style>

            {/* ═══ BOTTOM VIGNETTE ═══ */}
            <div style={{ position: 'fixed', bottom: 0, left: 0, right: 0, height: '40px', zIndex: 100, background: 'linear-gradient(0deg, #000 0%, rgba(0,0,0,0.7) 80%, transparent 100%)', pointerEvents: 'none' }} />

            {/* ═══ HERO BACKGROUND IMAGE ═══ */}
            <div style={{
                position: 'fixed', inset: 0, zIndex: 0,
                backgroundImage: 'url(/hero-bg.jpg)',
                backgroundSize: 'cover',
                backgroundPosition: 'center',
                filter: 'brightness(0.25) saturate(1.3)',
            }} />
            <div style={{ position: 'fixed', inset: 0, zIndex: 0, background: 'linear-gradient(180deg, rgba(0,0,0,0.5) 0%, rgba(3,3,8,0.7) 40%, rgba(3,3,8,0.95) 100%)' }} />

            {/* ═══ GEOMETRIC GRID PATTERN ═══ */}
            <svg style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 0, opacity: .06 }} width="100%" height="100%">
                <defs>
                    <pattern id="hexGrid" x="0" y="0" width="60" height="52" patternUnits="userSpaceOnUse">
                        <polygon points="30,0 60,15 60,37 30,52 0,37 0,15" fill="none" stroke="rgba(201,168,76,0.3)" strokeWidth="0.5" />
                    </pattern>
                </defs>
                <rect width="100%" height="100%" fill="url(#hexGrid)" />
            </svg>

            {/* ═══ VIGNETTE OVERLAY ═══ */}
            <div style={{ position: 'fixed', inset: 0, zIndex: 0, background: 'radial-gradient(ellipse at center, transparent 20%, rgba(0,0,0,.85) 100%)', pointerEvents: 'none' }} />

            {/* ═══ WAR FOG ═══ */}
            <div style={{ position: 'fixed', bottom: 0, left: 0, right: 0, height: '40vh', zIndex: 0, background: 'linear-gradient(to top, rgba(0,0,0,.95) 0%, rgba(0,0,0,.5) 50%, transparent 100%)', pointerEvents: 'none' }} />

            {/* ═══ SCANLINE EFFECT ═══ */}
            <div style={{ position: 'fixed', top: 0, left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,.05), transparent)', animation: 'scanline 5s linear infinite', pointerEvents: 'none', zIndex: 9999 }} />

            {/* ═══ SVG ANIMATED BACKGROUND ═══ */}
            <svg style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 0, opacity: .3 }} viewBox="0 0 1440 900" preserveAspectRatio="none">
                <defs>
                    <linearGradient id="gG" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="rgba(201,168,76,0)"/>
                        <stop offset="50%" stopColor="rgba(201,168,76,.3)"/>
                        <stop offset="100%" stopColor="rgba(201,168,76,0)"/>
                    </linearGradient>
                </defs>
                <path d="M50,450 Q720,20 1390,450" stroke="url(#gG)" fill="none" strokeWidth="1">
                    <animate attributeName="d" dur="16s" repeatCount="indefinite"
                        values="M50,450 Q720,20 1390,450;M50,450 Q720,200 1390,450;M50,450 Q720,20 1390,450"/>
                </path>
                <path d="M0,550 Q720,80 1440,550" stroke="rgba(201,168,76,.08)" fill="none" strokeWidth="1">
                    <animate attributeName="d" dur="20s" repeatCount="indefinite"
                        values="M0,550 Q720,80 1440,550;M0,550 Q720,300 1440,550;M0,550 Q720,80 1440,550"/>
                </path>
                <circle cx="720" cy="450" r="160" stroke="rgba(201,168,76,.04)" fill="none" strokeWidth=".5">
                    <animate attributeName="r" dur="14s" repeatCount="indefinite" values="160;200;160"/>
                </circle>
                <circle cx="720" cy="450" r="300" stroke="rgba(201,168,76,.02)" fill="none" strokeWidth=".3">
                    <animate attributeName="r" dur="20s" repeatCount="indefinite" values="300;350;300"/>
                </circle>
            </svg>

            {/* ═══ HEADER / NAV ═══ */}
            <header style={{
                position: 'fixed', top: 0, left: 0, right: 0, zIndex: 50,
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                padding: scrolled ? '0 3rem' : '0 3rem',
                height: scrolled ? '56px' : '78px',
                background: scrolled
                    ? 'linear-gradient(180deg, rgba(5,5,8,0.95) 0%, rgba(5,5,8,0.92) 100%)'
                    : 'linear-gradient(180deg, rgba(5,5,8,0.88) 0%, rgba(5,5,8,0.72) 100%)',
                backdropFilter: `blur(${scrolled ? 40 : 14}px) saturate(200%)`,
                WebkitBackdropFilter: `blur(${scrolled ? 40 : 14}px) saturate(200%)`,
                borderBottom: '1px solid transparent',
                borderImage: 'linear-gradient(90deg, transparent, rgba(201,168,76,0.4), rgba(201,168,76,0.6), rgba(201,168,76,0.4), transparent) 1',
                boxShadow: scrolled
                    ? '0 4px 40px rgba(0,0,0,0.6), 0 1px 0 rgba(201,168,76,0.12)'
                    : '0 4px 40px rgba(0,0,0,0.4), 0 0 30px rgba(201,168,76,0.04)',
                transition: 'all 0.4s cubic-bezier(.4,0,.2,1)',
                overflow: 'hidden'
            }}>
                {/* Logo + Brand */}
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', position: 'relative', zIndex: 2 }}>
                    <img src="/logo-nc.svg" alt="NC" style={{
                        height: scrolled ? '34px' : '48px',
                        width: scrolled ? '34px' : '48px',
                        objectFit: 'contain',
                        filter: 'drop-shadow(0 0 15px rgba(201,168,76,0.5))',
                        transition: 'all 0.4s cubic-bezier(.4,0,.2,1)',
                    }} />
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0' }}>
                        <span style={{
                            fontFamily: "'Cinzel','Orbitron',serif", fontWeight: 800,
                            fontSize: scrolled ? '0.9rem' : '1.2rem',
                            letterSpacing: '0.2em',
                            color: '#c9a84c',
                            textShadow: '0 0 25px rgba(201,168,76,0.4)',
                            transition: 'all 0.4s',
                            lineHeight: 1.2
                        }}>NATION<span style={{ color: '#8a8ab0', fontWeight: 500 }}>CRAFT</span></span>
                        <span style={{
                            fontFamily: "'Inter','Vazirmatn',sans-serif",
                            fontSize: scrolled ? '0' : '0.6rem',
                            color: '#5a5a80',
                            letterSpacing: '0.15em',
                            fontWeight: 500,
                            transition: 'all 0.4s',
                            overflow: 'hidden',
                            maxHeight: scrolled ? '0' : '12px',
                            opacity: scrolled ? 0 : 0.7,
                        }}>Rule. Build. Conquer.</span>
                    </div>
                </div>

                {/* Nav Links */}
                <nav style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', position: 'relative', zIndex: 2 }}>
                    {[
                        { label: isFa ? 'امکانات' : 'Features', href: '#features', icon: '🏛️' },
                        { label: isFa ? 'عصرها' : 'Eras', href: '#eras', icon: '🕰️' },
                        { label: isFa ? 'سوالات' : 'FAQ', href: '#faq', icon: '❓' },
                    ].map((l, i) => (
                        <a key={i} href={l.href} className="nc-nav-link">
                            <span className="nc-nav-icon">{l.icon}</span>
                            <span>{l.label}</span>
                        </a>
                    ))}
                    <div style={{ width: '1px', height: '28px', background: 'linear-gradient(180deg, transparent, rgba(201,168,76,0.25), transparent)', margin: '0 0.6rem' }} />
                    <LanguageSwitcher />
                    <button onClick={() => navigate('/register')} className="nc-header-cta">
                        {isFa ? 'شروع بازی' : 'Play Now'}
                    </button>
                </nav>
            </header>

            {/* ═══ MAIN CONTENT ═══ */}
            <main style={{ position: 'relative', zIndex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '100vh', padding: '110px 2rem 60px', textAlign: 'center' }}>

                {/* ═══ LOGO SECTION ═══ */}
                <div style={{ position: 'relative', marginBottom: '2.5rem', animation: 'epicReveal 2s ease-out 0.3s both' }}>
                    <div style={{ position: 'absolute', inset: '-80px', background: 'radial-gradient(circle, rgba(201,168,76,.1) 0%, transparent 60%)', borderRadius: '50%', animation: 'pulse 4s ease-in-out infinite' }} />
                    <div style={{ position: 'absolute', inset: '-40px', border: '1px solid rgba(201,168,76,.15)', borderRadius: '50%', animation: 'rotateGlow 20s linear infinite' }}>
                        <div style={{ position: 'absolute', top: '-4px', left: '50%', width: '8px', height: '8px', background: '#c9a84c', borderRadius: '50%', transform: 'translateX(-50%)', boxShadow: '0 0 15px #c9a84c, 0 0 30px rgba(201,168,76,.5)' }} />
                    </div>
                    <div style={{ position: 'absolute', inset: '-60px', border: '1px dashed rgba(201,168,76,.06)', borderRadius: '50%', animation: 'rotateGlow 30s linear infinite reverse' }} />
                    <div style={{ position: 'absolute', inset: '-25px', border: '2px solid rgba(201,168,76,.2)', borderRadius: '50%', animation: 'ringExpand 2.5s ease-out infinite' }} />
                    <div style={{ position: 'absolute', inset: '-25px', border: '2px solid rgba(201,168,76,.2)', borderRadius: '50%', animation: 'ringExpand 2.5s ease-out 0.8s infinite' }} />
                    <div style={{ position: 'absolute', inset: '-25px', border: '2px solid rgba(201,168,76,.2)', borderRadius: '50%', animation: 'ringExpand 2.5s ease-out 1.6s infinite' }} />
                    <img src="/logo-nc.svg" alt={isFa ? 'نیشن کرفت' : 'NationCraft'} style={{ height: '200px', position: 'relative', zIndex: 1, animation: 'heroPulse 5s ease-in-out infinite', filter: 'drop-shadow(0 0 60px rgba(201,168,76,0.5))' }} />
                </div>

                {/* ═══ TITLE SECTION ═══ */}
                <div style={{ textAlign: 'center', marginBottom: '.8rem', animation: 'fadeInUp 1.2s ease-out 0.5s both' }}>
                    <h1 className="nc-hero-title">
                        <span style={{ display: 'block', fontSize: 'clamp(0.8rem, 2.5vw, 1.4rem)', letterSpacing: '.8em', marginBottom: '.5rem', color: 'rgba(201,168,76,.45)', fontWeight: 700, fontFamily: "'Press Start 2P','Cinzel',monospace" }}>NATIONCRAFT</span>
                        <span style={{ position: 'relative', display: 'inline-block' }}>
                            <span className="nc-shimmer-text" style={{ position: 'relative', zIndex: 1 }}>
                                {isFa ? 'نیشن کرفت' : 'RULE NATIONS'}
                            </span>
                            <span style={{ position: 'absolute', top: 0, left: 0, right: 0, color: 'rgba(232,64,87,.5)', animation: 'glitch1 5s infinite linear', pointerEvents: 'none' }}>
                                {isFa ? 'نیشن کرفت' : 'RULE NATIONS'}
                            </span>
                            <span style={{ position: 'absolute', top: 0, left: 0, right: 0, color: 'rgba(56,189,248,.5)', animation: 'glitch2 5s infinite linear', pointerEvents: 'none' }}>
                                {isFa ? 'نیشن کرفت' : 'RULE NATIONS'}
                            </span>
                        </span>
                    </h1>
                </div>

                {/* ═══ TAGLINE ═══ */}
                <p style={{ fontSize: 'clamp(1rem, 2.5vw, 1.6rem)', fontWeight: 800, letterSpacing: '.15em', marginBottom: '.8rem', animation: 'fadeInUp 1s ease-out 0.7s both' }}>
                    <span className="nc-shimmer-text">{isFa ? 'بِساز. فَتُح. حُکومت کُن.' : 'BUILD. CONQUER. RULE.'}</span>
                </p>

                {/* ═══ SUBTITLE ═══ */}
                <p style={{ fontSize: '1rem', color: '#7878a0', maxWidth: '620px', textAlign: 'center', lineHeight: 2.2, marginBottom: '2.5rem', animation: 'fadeInUp 1s ease-out 0.9s both', fontFamily: "'Inter','Vazirmatn',sans-serif" }}>
                    {isFa ? 'بازی استراتژیک چندنفره ژئوپلیتیک — امپراتوری خود را بسازید، با ملل دیگر مذاکره کنید و تاریخ را رقم بزنید.' : 'Build empires, forge alliances, command wars. A multiplayer geopolitical strategy game.'}
                </p>

                {/* ═══ SWORD DIVIDER ═══ */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '1.5rem', margin: '.5rem auto 2.5rem', width: '100%', maxWidth: '600px', animation: 'fadeIn 1s ease-out 1.5s both' }}>
                    <div style={{ flex: 1, height: '1px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,.25))' }} />
                    <div style={{ fontSize: '1.8rem', animation: 'swordGlow 3s ease-in-out infinite' }}>⚔️</div>
                    <div style={{ flex: 1, height: '1px', background: 'linear-gradient(270deg, transparent, rgba(201,168,76,.25))' }} />
                </div>

                {/* ═══ EPIC QUOTE ═══ */}
                <div style={{
                    textAlign: 'center', maxWidth: '680px', marginBottom: '2.5rem',
                    padding: '2rem 2.5rem', position: 'relative',
                    animation: 'fadeInUp 1s ease-out 1.6s both',
                    background: 'rgba(8,8,20,0.3)',
                    backdropFilter: 'blur(15px)',
                    borderRadius: '20px',
                    border: '1px solid rgba(201,168,76,0.08)'
                }}>
                    <span style={{ fontSize: '4rem', color: 'rgba(201,168,76,.12)', lineHeight: 1, display: 'block', marginBottom: '-1rem', fontFamily: "'Cinzel',serif" }}>"</span>
                    <p style={{ fontSize: '1.15rem', fontStyle: 'italic', color: '#8888b0', lineHeight: 2.2, fontFamily: "'Cinzel','Vazirmatn',serif" }}>
                        {isFa ? 'تاریخ را کسانی می‌نویسند که جرأت فرمانروایی دارند.' : 'History is written by those who dare to rule.'}
                    </p>
                </div>

                {/* ═══ STATS ═══ */}
                <div style={{ display: 'flex', gap: '4rem', alignItems: 'center', marginBottom: '3.5rem', animation: 'fadeInUp 1s ease-out 1.7s both' }}>
                    {[[isFa ? '۴' : '4', isFa ? 'عصر' : 'Eras'], [isFa ? '۳۲۵' : '325', isFa ? 'کشور' : 'Nations'], ['∞', isFa ? 'امکانات' : 'Modes']].map(([n, l], i) => (
                        <div key={i} style={{ textAlign: 'center' }}>
                            <div className="nc-shimmer-text" style={{ fontSize: '2rem', fontWeight: 800, fontFamily: "'Orbitron','Cinzel',sans-serif" }}>{n}</div>
                            <div style={{ fontSize: '0.7rem', color: '#4a4a6a', letterSpacing: '0.1em', marginTop: '0.2rem', fontFamily: "'Inter','Vazirmatn',sans-serif" }}>{l}</div>
                        </div>
                    ))}
                </div>

                {/* ═══ CTA BUTTONS ═══ */}
                <div style={{ display: 'flex', gap: '1rem', marginBottom: '5rem', animation: 'fadeInUp 1s ease-out 1.8s both' }}>
                    <button onClick={() => navigate('/register')} className="nc-cta-primary">
                        {isFa ? 'شروع رایگان' : 'Start Free'}
                    </button>
                    <button onClick={() => navigate('/login')} className="nc-cta-secondary">
                        {isFa ? 'ورود' : 'Login'}
                    </button>
                </div>
            </main>

            {/* ═══════════════════════════════════════════════════════════
                FEATURES SECTION - Glassmorphism Cards
                ═══════════════════════════════════════════════════════════ */}
            <section id="features" style={{ position: 'relative', zIndex: 1, maxWidth: '1200px', width: '100%', margin: '0 auto', padding: '6rem 2rem' }}>
                <div style={{ textAlign: 'center', marginBottom: '3.5rem' }}>
                    <div style={{ fontSize: '0.65rem', letterSpacing: '0.3em', color: '#4a4a6a', textTransform: 'uppercase', marginBottom: '0.6rem', fontFamily: "'Press Start 2P','Cinzel',monospace" }}>{isFa ? 'ویژگی‌ها' : 'FEATURES'}</div>
                    <h2 className="nc-shimmer-text" style={{ fontSize: 'clamp(1.6rem, 3.5vw, 2.4rem)', fontWeight: 900, letterSpacing: '.06em' }}>
                        {isFa ? 'امپراتوری خود را فرماندهی کنید' : 'Command Your Empire'}
                    </h2>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.5rem' }}>
                    {[
                        { icon: '🏛️', img: null, title: isFa ? 'ساخت ملت' : 'Nation Building', desc: isFa ? 'کارخانه، نیروگاه، پالایشگاه و پایگاه نظامی بسازید تا اقتصاد و ارتش خود را تقویت کنید.' : 'Factories, power plants, refineries & military bases to strengthen your economy and army.' },
                        { icon: '⚔️', img: '/unit-tank.png', title: isFa ? 'استراتژی نظامی' : 'Strategic Warfare', desc: isFa ? 'پیاده‌نظام، زرهی، توپخانه، جنگنده و نیروی دریایی استخدام کنید و حمله کنید.' : 'Recruit infantry, armor, artillery, fighters & navy and launch attacks.' },
                        { icon: '🤝', img: null, title: isFa ? 'دیپلماسی و اتحادها' : 'Diplomacy & Alliances', desc: isFa ? 'ائتلاف تشکیل دهید، معاملات دیپلماتیک برقرار کنید و روابط بسازید.' : 'Form alliances, conduct diplomacy and build relationships.' },
                        { icon: '🔬', img: null, title: isFa ? 'تحقیق و فناوری' : 'Research & Tech', desc: isFa ? 'در تحقیقات نظامی، اقتصاد، انرژی، پزشکی، ارتباطات و صنعت سرمایه‌گذاری کنید.' : 'Invest in military, economic, energy, medical, communication & industry research.' },
                        { icon: '📈', img: '/resource-icons.jpg', title: isFa ? 'بازار جهانی' : 'Global Market', desc: isFa ? 'منابع را در بازار جهانی معامله کنید. نفت، فولاد و انرژی بخرید و بفروشید.' : 'Trade resources on the global market. Buy and sell oil, steel & energy.' },
                        { icon: '🌍', img: null, title: isFa ? 'مسیرهای پیروزی' : 'Victory Paths', desc: isFa ? 'از طریق برتری نظامی، سلطه اقتصادی، اتحادهای سیاسی یا رهبری فناوری پیروز شوید.' : 'Win through military supremacy, economic dominance, political alliances or tech leadership.' },
                    ].map((f, i) => (
                        <div key={i} className="nc-glass nc-float-card" style={{
                            borderRadius: '20px', padding: '2.2rem 1.8rem', textAlign: 'center',
                            position: 'relative', overflow: 'hidden',
                            animation: `fadeInUp .8s ease-out ${0.3 + i * 0.12}s both`
                        }}>
                            <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,0.3), transparent)' }} />
                            {f.img ? (
                                <div style={{ marginBottom: '1.2rem', display: 'inline-block', animation: `float ${4 + i * 0.5}s ease-in-out infinite` }}>
                                    <img src={f.img} alt={f.title} style={{ height: '80px', objectFit: 'contain', filter: 'drop-shadow(0 0 20px rgba(201,168,76,0.3))' }} />
                                </div>
                            ) : (
                                <div style={{ fontSize: '3.5rem', marginBottom: '1.2rem', display: 'inline-block', animation: `float ${4 + i * 0.5}s ease-in-out infinite`, filter: 'drop-shadow(0 0 15px rgba(201,168,76,.2))' }}>{f.icon}</div>
                            )}
                            <h3 style={{ color: '#c9a84c', fontSize: '1.2rem', fontWeight: 800, marginBottom: '.6rem', letterSpacing: '.04em', fontFamily: "'Cinzel','Vazirmatn',serif" }}>{f.title}</h3>
                            <p style={{ color: '#7878a0', fontSize: '.88rem', lineHeight: 2, fontFamily: "'Inter','Vazirmatn',sans-serif" }}>{f.desc}</p>
                        </div>
                    ))}
                </div>
            </section>

            {/* ═══════════════════════════════════════════════════════════
                MILITARY SHOWCASE - Real Unit Images
                ═══════════════════════════════════════════════════════════ */}
            <section style={{ position: 'relative', zIndex: 1, maxWidth: '1200px', width: '100%', margin: '0 auto', padding: '2rem 2rem 4rem' }}>
                <div className="nc-glass" style={{ borderRadius: '24px', padding: '3rem 2.5rem', position: 'relative', overflow: 'hidden' }}>
                    <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent, rgba(201,168,76,0.4), transparent)' }} />
                    <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
                        <div style={{ fontSize: '0.65rem', letterSpacing: '0.3em', color: '#e85c5c', textTransform: 'uppercase', marginBottom: '0.5rem', fontFamily: "'Press Start 2P','Cinzel',monospace" }}>{isFa ? 'نیروهای نظامی' : 'MILITARY FORCES'}</div>
                        <h2 style={{ fontFamily: "'Cinzel','Orbitron',serif", fontSize: 'clamp(1.4rem, 3vw, 2rem)', fontWeight: 900, color: '#c9a84c', letterSpacing: '.04em' }}>{isFa ? 'ارتش خود را بسازید' : 'Build Your Army'}</h2>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'center', gap: '3rem', flexWrap: 'wrap' }}>
                        {[
                            { img: '/unit-infantry.png', name: isFa ? 'پیاده‌نظام' : 'Infantry', power: '850', color: '#42c9b0' },
                            { img: '/unit-tank.png', name: isFa ? 'زرهی' : 'Armor', power: '1200', color: '#e85c5c' },
                            { img: '/unit-fighter.png', name: isFa ? 'جنگنده' : 'Fighter', power: '950', color: '#5bb8d4' },
                            { img: '/unit-warship.png', name: isFa ? 'دریایی' : 'Naval', power: '1100', color: '#a06cd5' },
                        ].map((u, i) => (
                            <div key={i} style={{
                                textAlign: 'center', width: '160px',
                                animation: `fadeInUp .6s ease-out ${0.2 + i * 0.15}s both`
                            }}>
                                <div style={{
                                    width: '120px', height: '120px', margin: '0 auto 1rem',
                                    borderRadius: '50%',
                                    background: `radial-gradient(circle, ${u.color}15 0%, transparent 70%)`,
                                    border: `1px solid ${u.color}30`,
                                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                                    transition: 'all 0.4s',
                                    cursor: 'pointer'
                                }}
                                onMouseOver={e => { e.currentTarget.style.transform = 'scale(1.1)'; e.currentTarget.style.borderColor = u.color + '60'; e.currentTarget.style.boxShadow = `0 0 40px ${u.color}20`; }}
                                onMouseOut={e => { e.currentTarget.style.transform = 'scale(1)'; e.currentTarget.style.borderColor = u.color + '30'; e.currentTarget.style.boxShadow = 'none'; }}
                                >
                                    <img src={u.img} alt={u.name} style={{ height: '80px', objectFit: 'contain', filter: `drop-shadow(0 0 15px ${u.color}40)` }} />
                                </div>
                                <div style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '0.9rem', fontWeight: 700, color: '#e8e8f0', marginBottom: '0.3rem' }}>{u.name}</div>
                                <div style={{ fontFamily: "'Orbitron',sans-serif", fontSize: '0.7rem', color: u.color, letterSpacing: '0.08em' }}>⚡ {u.power} {isFa ? 'قدرت' : 'POWER'}</div>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* ═══════════════════════════════════════════════════════════
                ERAS SECTION - Floating Transparent Cards with Backgrounds
                ═══════════════════════════════════════════════════════════ */}
            <section id="eras" style={{ position: 'relative', zIndex: 1, padding: '6rem 2rem', maxWidth: '1200px', margin: '0 auto' }}>
                <div style={{ textAlign: 'center', marginBottom: '3.5rem' }}>
                    <div style={{ fontSize: '0.65rem', letterSpacing: '0.3em', color: '#4a4a6a', textTransform: 'uppercase', marginBottom: '0.6rem', fontFamily: "'Press Start 2P','Cinzel',monospace" }}>{isFa ? 'انتخاب دوره' : 'SELECT ERA'}</div>
                    <h2 style={{ fontFamily: "'Cinzel','Orbitron',serif", fontSize: 'clamp(1.6rem, 3.5vw, 2.4rem)', fontWeight: 900, color: '#c9a84c', letterSpacing: '.04em' }}>{isFa ? 'چه دوره‌ای را ترجیح می‌دهید' : 'Which Era Calls You'}</h2>
                </div>
                <div style={{ display: 'flex', gap: '1.2rem', justifyContent: 'center', flexWrap: 'wrap', maxWidth: '1100px', margin: '0 auto' }}>
                    {[
                        { name: isFa ? 'جنگ جهانی اول' : 'World War I', year: '1914–1918', color: '#5bb8d4', img: '/era-ancient.jpg', count: 38 },
                        { name: isFa ? 'جنگ جهانی دوم' : 'World War II', year: '1939–1945', color: '#e85c5c', img: '/era-ww2.jpg', count: 47 },
                        { name: isFa ? 'جنگ سرد' : 'Cold War', year: '1947–1991', color: '#a06cd5', img: '/era-ancient.jpg', count: 92 },
                        { name: isFa ? 'عصر مدرن' : 'Modern Era', year: '2000+', color: '#42c9b0', img: '/era-modern.jpg', count: 148 },
                    ].map((era, i) => (
                        <div key={i} onClick={() => navigate('/register')}
                            className="nc-era-card"
                            onMouseEnter={() => setHoveredEra(i)} onMouseLeave={() => setHoveredEra(null)}
                            style={{
                                width: '240px', height: '280px', borderRadius: '20px',
                                textAlign: 'center', position: 'relative', overflow: 'hidden',
                                border: hoveredEra === i ? `1px solid ${era.color}50` : '1px solid rgba(201,168,76,0.08)',
                                animation: `fadeInUp .8s ease-out ${0.4 + i * 0.15}s both`
                            }}>
                            <div style={{
                                position: 'absolute', inset: 0,
                                backgroundImage: `url(${era.img})`,
                                backgroundSize: 'cover', backgroundPosition: 'center',
                                filter: 'brightness(0.3) saturate(0.8)',
                                transition: 'all 0.5s'
                            }} />
                            <div style={{ position: 'absolute', inset: 0, background: `linear-gradient(180deg, transparent 30%, ${era.color}15 100%)` }} />
                            <div style={{ position: 'relative', zIndex: 1, padding: '2rem 1.2rem', height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end' }}>
                                <div style={{ fontFamily: "'Orbitron','Cinzel',sans-serif", fontSize: '0.65rem', color: era.color, letterSpacing: '0.1em', marginBottom: '0.4rem' }}>{era.year}</div>
                                <div style={{ fontSize: '1.1rem', fontWeight: 800, marginBottom: '0.3rem', color: '#e8e8f0', fontFamily: "'Cinzel','Vazirmatn',serif" }}>{era.name}</div>
                                <div style={{ fontSize: '0.72rem', color: '#8888aa', fontFamily: "'Inter','Vazirmatn',sans-serif" }}>{era.count} {isFa ? 'کشور' : 'nations'}</div>
                            </div>
                        </div>
                    ))}
                </div>
            </section>

            {/* ═══════════════════════════════════════════════════════════
                FAQ SECTION - Glassmorphism Accordion (10 items)
                ═══════════════════════════════════════════════════════════ */}
            <section id="faq" style={{ position: 'relative', zIndex: 1, maxWidth: '780px', margin: '0 auto', padding: '6rem 2rem' }}>
                <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
                    <div style={{ fontSize: '0.65rem', letterSpacing: '0.3em', color: '#4a4a6a', textTransform: 'uppercase', marginBottom: '0.6rem', fontFamily: "'Press Start 2P','Cinzel',monospace" }}>{isFa ? 'پاسخ سوالات' : 'FAQ'}</div>
                    <h2 style={{ fontFamily: "'Cinzel','Orbitron',serif", fontSize: 'clamp(1.6rem, 3.5vw, 2.4rem)', fontWeight: 900, color: '#c9a84c', letterSpacing: '.04em' }}>{isFa ? 'سوالات متداول' : 'Got Questions?'}</h2>
                </div>
                {faqItems.map((item, i) => (
                    <div key={i} className={`nc-faq-item ${openFaq === i ? 'active' : ''}`} style={{ marginBottom: '0.7rem' }}>
                        <div onClick={() => setOpenFaq(openFaq === i ? null : i)} style={{
                            padding: '1.1rem 1.4rem', fontSize: '0.92rem', fontWeight: 600,
                            color: openFaq === i ? '#c9a84c' : '#8888aa',
                            cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                            transition: 'color 0.3s',
                            fontFamily: "'Cinzel','Vazirmatn',serif"
                        }}>
                            <span>{item.q}</span>
                            <span style={{
                                fontSize: '1.2rem', transition: 'all 0.4s',
                                transform: openFaq === i ? 'rotate(45deg)' : 'none',
                                color: '#c9a84c',
                                textShadow: openFaq === i ? '0 0 10px rgba(201,168,76,.5)' : 'none'
                            }}>+</span>
                        </div>
                        {openFaq === i && (
                            <div style={{
                                padding: '0 1.4rem 1.2rem', fontSize: '0.88rem',
                                color: '#7878a0', lineHeight: 2,
                                animation: 'fadeInUp 0.3s ease',
                                fontFamily: "'Inter','Vazirmatn',sans-serif"
                            }}>
                                {item.a}
                            </div>
                        )}
                    </div>
                ))}
            </section>

            {/* ═══════════════════════════════════════════════════════════
                FOOTER - Premium Glassmorphism
                ═══════════════════════════════════════════════════════════ */}
            <footer className="nc-footer" style={{ position: 'relative', zIndex: 1, width: '100%', padding: '4rem 2rem 3rem' }}>
                <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
                    {/* Footer Top */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '3rem', marginBottom: '3rem' }}>
                        {/* Brand */}
                        <div style={{ maxWidth: '320px' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', marginBottom: '1rem' }}>
                                <img src="/logo-nc.svg" alt="NC" style={{
                                    height: '48px', width: '48px', objectFit: 'contain',
                                    filter: 'drop-shadow(0 0 15px rgba(201,168,76,0.4))',
                                }} />
                                <span className="nc-shimmer-text" style={{ fontFamily: "'Cinzel','Orbitron',serif", fontSize: '1.2rem', fontWeight: 800, letterSpacing: '.12em' }}>
                                    {isFa ? 'نیشن کرفت' : 'NATIONCRAFT'}
                                </span>
                            </div>
                            <p style={{ color: '#5a5a80', fontSize: '0.88rem', lineHeight: 2, fontFamily: "'Inter','Vazirmatn',sans-serif" }}>
                                {isFa ? 'نهایت بازی استراتژی ژئوپلیتیک. بسازید، فتح کنید و حکومت کنید.' : 'The ultimate geopolitical strategy game. Build, conquer, and rule.'}
                            </p>
                        </div>
                        {/* Links */}
                        <div style={{ display: 'flex', gap: '4rem', flexWrap: 'wrap' }}>
                            <div>
                                <h4 style={{ color: '#c9a84c', fontSize: '0.75rem', fontWeight: 800, letterSpacing: '0.15em', marginBottom: '1rem', fontFamily: "'Cinzel','Orbitron',serif" }}>{isFa ? 'بازی' : 'GAME'}</h4>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                                    <a href="#features" className="nc-footer-link">{isFa ? 'امکانات' : 'Features'}</a>
                                    <a href="#eras" className="nc-footer-link">{isFa ? 'عصرها' : 'Eras'}</a>
                                    <a href="#faq" className="nc-footer-link">{isFa ? 'سوالات متداول' : 'FAQ'}</a>
                                </div>
                            </div>
                            <div>
                                <h4 style={{ color: '#c9a84c', fontSize: '0.75rem', fontWeight: 800, letterSpacing: '0.15em', marginBottom: '1rem', fontFamily: "'Cinzel','Orbitron',serif" }}>{isFa ? 'بازیکن' : 'PLAYER'}</h4>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                                    <a href="/register" className="nc-footer-link">{isFa ? 'ثبت‌نام' : 'Register'}</a>
                                    <a href="/login" className="nc-footer-link">{isFa ? 'ورود' : 'Login'}</a>
                                </div>
                            </div>
                        </div>
                    </div>
                    {/* Footer Bottom */}
                    <div style={{ borderTop: '1px solid rgba(201,168,76,0.08)', paddingTop: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                        <div style={{ fontSize: '0.72rem', color: '#3a3a5a', letterSpacing: '0.1em', fontFamily: "'Orbitron','Cinzel',sans-serif" }}>
                            © 2026 NationCraft — {isFa ? 'تمامی حقوق محفوظ است' : 'All Rights Reserved'}
                        </div>
                        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                            <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#34d399', boxShadow: '0 0 8px #34d399' }} />
                            <span style={{ fontSize: '0.7rem', color: '#4a4a6a' }}>{isFa ? 'آنلاین' : 'Online'}</span>
                        </div>
                    </div>
                </div>
            </footer>

        </div>
    )
}

/* ═══════════════════════════════════════════════════════════════════
   Main App
   ═══════════════════════════════════════════════════════════════════ */
export default function App() {
    const [user, setUser] = useState(null)
    const [loading, setLoading] = useState(true)
    const [toasts, setToasts] = useState([])
    const navigate = useNavigate()
    const { t, i18n } = useTranslation()
    const location = useLocation()

    const addToast = (message, type = 'info') => {
        const id = Date.now()
        setToasts(prev => [...prev, { id, message, type }])
        setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), 4000)
    }
    const removeToast = (id) => setToasts(prev => prev.filter(t => t.id !== id))

    const [netError, setNetError] = useState(false)
    const bootSession = useCallback((attempt = 1) => {
        const token = localStorage.getItem('eon-token')
        setNetError(false)
        setLoading(true)
        if (token) {
            // getMe() transparently refreshes an expired access token first,
            // so a valid refresh token keeps the session alive across reloads.
            api.getMe()
                .then((u) => { setUser(u); setLoading(false) })
                .catch((err) => {
                    if (err && (err.code === 'SESSION_EXPIRED' || /Session expired/.test(err.message))) {
                        localStorage.removeItem('eon-token')
                        localStorage.removeItem('eon-refresh')
                        setLoading(false)
                    } else if (attempt < 3) {
                        // Transient blip (rate limit, network): back off and
                        // retry automatically before bothering the player.
                        setTimeout(() => bootSession(attempt + 1), attempt * 2500)
                    } else {
                        // Persistent failure: keep stored tokens so a later
                        // retry/reload can still recover the session.
                        setNetError(true)
                        setLoading(false)
                    }
                })
        } else {
            setLoading(false)
        }
    }, [])

    useEffect(() => { bootSession() }, [bootSession])

    useEffect(() => {
        if (user && location.pathname === '/') {
            navigate('/dashboard')
        }
    }, [user])

    const handleLogin = (userData, token, refresh) => {
        localStorage.setItem('eon-token', token)
        if (refresh) localStorage.setItem('eon-refresh', refresh)
        setUser(userData)
        if (userData.language) i18n.changeLanguage(userData.language)
        navigate('/dashboard')
    }

    const handleLogout = () => {
        localStorage.removeItem('eon-token')
        localStorage.removeItem('eon-refresh')
        setUser(null)
        navigate('/')
    }

    // Resuming play. When the player already commands a nation in this
    // world the lobby is entered directly; otherwise the picker opens so
    // a country can be claimed once. There is no path back into the
    // picker for a world they already hold, which is what keeps a claimed
    // country permanent in the UI as well as the API.
    const handleEnterWorld = (worldId, countryId) => {
        if (countryId) navigate(`/country/${countryId}`)
        else navigate(`/worlds/${worldId}`)
    }

    if (loading) {
        return (
            <div className="loading-screen">
                <div className="loading-logo">
                    <img
                        src="/logo-nc.svg"
                        alt="NationCraft"
                        style={{ height: '120px', filter: 'drop-shadow(0 0 40px rgba(201,168,76,0.6))' }}
                    />
                </div>
                <p className="loading-text">NATIONCRAFT</p>
                <div className="spinner" />
            </div>
        )
    }

    if (!user) {
        if (netError && localStorage.getItem('eon-token')) {
            return (
                <div className="app">
                    <div className="loading-screen" style={{ flexDirection: 'column', gap: '1rem', padding: '2rem', textAlign: 'center' }}>
                        <div style={{ fontSize: '2.4rem' }}>📡</div>
                        <h2 className="t-display" style={{ color: 'var(--gold-light)', fontSize: '1.2rem', margin: 0 }}>
                            {i18n.language === 'fa' ? 'ارتباط با سرور برقرار نشد' : 'Connection to command relay failed'}
                        </h2>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', maxWidth: '420px' }}>
                            {i18n.language === 'fa' ? 'نشست شما حفظ شده است. اتصال را بررسی و دوباره تلاش کنید.' : 'Your session is preserved. Check the connection and retry.'}
                        </p>
                        <button className="gbtn" onClick={bootSession}>{i18n.language === 'fa' ? '↻ تلاش مجدد' : '↻ Retry'}</button>
                    </div>
                </div>
            )
        }
        return (
            <ErrorBoundary>
                <div className={`app ${i18n.language === 'fa' ? 'rtl' : 'ltr'}`}>
                    <Toast toasts={toasts} removeToast={removeToast} />
                    <Routes>
                        <Route path="/" element={<LandingPage />} />
                        <Route path="/login" element={<Login onLogin={handleLogin} />} />
                        <Route path="/register" element={<Register onLogin={handleLogin} />} />
                        <Route path="/panel" element={user && user.is_superuser ? <AdminPanel /> : <Navigate to="/dashboard" replace />} />
                        <Route path="*" element={<LandingPage />} />
                    </Routes>
                </div>
            </ErrorBoundary>
        )
    }

    return (
        <ErrorBoundary>
            <div className={`app ${i18n.language === 'fa' ? 'rtl' : 'ltr'}`}>
                <Toast toasts={toasts} removeToast={removeToast} />
                <nav className="app-navbar">
                    <div className="nav-brand">
                        <Link to="/dashboard">
                            <img
                                src="/logo-nc.svg"
                                alt="NC"
                                style={{ height: '40px', filter: 'drop-shadow(0 0 12px rgba(201,168,76,0.5))' }}
                            />
                            <span className="brand-text">NATIONCRAFT</span>
                        </Link>
                    </div>
                    <div className="nav-links game-nav">
                        <Link to="/hq" className={location.pathname === '/hq' ? 'active' : ''} title={t('nav.dashboard')}><span className="nav-ico">🏠</span></Link>
                        <Link to="/worlds" className={location.pathname.startsWith('/worlds') ? 'active' : ''} title={t('nav.worlds')}><span className="nav-ico">🌍</span></Link>
                        <Link to="/market" className={location.pathname === '/market' ? 'active' : ''} title={i18n.language === 'fa' ? 'بازار' : 'Market'}><span className="nav-ico">🛒</span></Link>
                        <Link to="/diplomacy" className={location.pathname === '/diplomacy' ? 'active' : ''} title={i18n.language === 'fa' ? 'دیپلماسی' : 'Diplomacy'}><span className="nav-ico">🤝</span></Link>
                        <Link to="/technology" className={location.pathname === '/technology' ? 'active' : ''} title={i18n.language === 'fa' ? 'فناوری' : 'Technology'}><span className="nav-ico">🔬</span></Link>
                    </div>
                    <WarHud />
                    <div className="nav-actions">
                        <LanguageSwitcher />
                        <div className="user-menu">
                            <Link to="/profile" className="user-avatar" title={user.display_name || user.username}>{(user.display_name || user.username || 'U')[0].toUpperCase()}</Link>
                            <button onClick={handleLogout} className="btn btn-sm btn-outline" title={t('nav.logout')}>⏻</button>
                        </div>
                    </div>
                </nav>
                <main className="main-content">
                    <Routes>
                        {/* Account hub — the landing screen once signed in. */}
                        <Route path="/hq" element={<PlayerHQ user={user} onEnterWorld={handleEnterWorld} />} />
                        <Route path="/" element={<Navigate to="/hq" replace />} />

                        {/* World / country selection. Redirects straight into
                            the lobby when the player already commands here. */}
                        <Route path="/worlds" element={<WorldSelect user={user} onBack={() => navigate('/hq')} />} />
                        <Route path="/worlds/:id" element={<WorldSelect user={user} onBack={() => navigate('/hq')} />} />

                        {/* The country lobby: the map is the game screen. */}
                        <Route path="/country/:id" element={<CountryLobby user={user} />} />
                        {/* The world map (FullMap) — linked from the
                            Countries and Military pages as /map. */}
                        <Route path="/map" element={<FullMap />} />
                        <Route path="/dashboard" element={<Navigate to="/hq" replace />} />

                        {/* Specialized screens, kept out of the map flow. */}
                        <Route path="/battle/:id" element={<BattleScreen />} />
                        <Route path="/diplomacy" element={<Diplomacy user={user} />} />
                        <Route path="/technology" element={<Technology user={user} />} />
                        <Route path="/market" element={<Market />} />
                        <Route path="/profile" element={<Profile user={user} setUser={setUser} />} />
                        <Route path="/panel" element={user && user.is_superuser ? <AdminPanel /> : <Navigate to="/hq" replace />} />

                        <Route path="*" element={<Navigate to="/hq" replace />} />
                    </Routes>
                </main>
                <nav className="mobile-nav">
                    <Link to="/hq" className={location.pathname === '/hq' ? 'on' : ''}><span className="m-ico">🏠</span>{t('nav.dashboard')}</Link>
                    <Link to="/worlds" className={location.pathname.startsWith('/worlds') ? 'on' : ''}><span className="m-ico">🌍</span>{t('nav.worlds')}</Link>
                    <Link to="/market" className={location.pathname === '/market' ? 'on' : ''}><span className="m-ico">🛒</span>{i18n.language === 'fa' ? 'بازار' : 'Market'}</Link>
                    <Link to="/profile" className={location.pathname === '/profile' ? 'on' : ''}><span className="m-ico">👤</span>{i18n.language === 'fa' ? 'من' : 'Me'}</Link>
                </nav>
            </div>
        </ErrorBoundary>
    )
}
