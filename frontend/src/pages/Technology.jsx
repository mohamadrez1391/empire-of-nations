import { useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { useMyCountry } from '../hooks/useMyCountry'
import { api } from '../api/client'
import { fmtCompact } from '../utils/format'

const TECH_CATEGORIES = [
    { id: 'military', icon: '⚔️', label: 'Military Tech', labelFa: 'فناوری نظامی', color: 'var(--nc-danger)' },
    { id: 'economic', icon: '📊', label: 'Economic Tech', labelFa: 'فناوری اقتصادی', color: 'var(--nc-gold)' },
    { id: 'energy', icon: '⚡', label: 'Energy Tech', labelFa: 'فناوری انرژی', color: 'var(--nc-cyan)' },
    { id: 'medical', icon: '💊', label: 'Medical Tech', labelFa: 'فناوری پزشکی', color: 'var(--nc-success)' },
    { id: 'communication', icon: '📡', label: 'Communication', labelFa: 'ارتباطات', color: 'var(--nc-purple)' },
    { id: 'industry', icon: '🏭', label: 'Industry', labelFa: 'صنعت', color: 'var(--nc-blue)' },
]

const TECH_NODES = {
    military: [
        { level: 1, name: 'Basic Tactics', nameFa: 'تactics پایه', desc: 'Fundamental battlefield formations', cost: 5000 },
        { level: 2, name: 'Ballistics', nameFa: 'بالستیک', desc: 'Improved artillery accuracy', cost: 12000 },
        { level: 3, name: 'Combined Arms', nameFa: 'نیروی ترکیبی', desc: 'Coordinate ground and air units', cost: 25000 },
        { level: 4, name: 'Blitzkrieg Doctrine', nameFa: 'دکترین بلیتسکریگ', desc: 'Rapid offensive maneuvers', cost: 50000 },
        { level: 5, name: 'Strategic Superiority', nameFa: 'برتری راهبردی', desc: 'Total battlefield dominance', cost: 100000 },
    ],
    economic: [
        { level: 1, name: 'Basic Trade', nameFa: 'تجارت پایه', desc: 'Establish trade routes', cost: 4000 },
        { level: 2, name: 'Banking', nameFa: 'بانکداری', desc: 'Central banking system', cost: 10000 },
        { level: 3, name: 'Market Economy', nameFa: 'اقتصاد بازار', desc: 'Free market optimizations', cost: 22000 },
        { level: 4, name: 'Global Finance', nameFa: 'مالی جهانی', desc: 'International financial systems', cost: 45000 },
        { level: 5, name: 'Economic Hegemony', nameFa: 'هژمونی اقتصادی', desc: 'Dominant global economy', cost: 90000 },
    ],
    energy: [
        { level: 1, name: 'Steam Power', nameFa: 'نیروی بخار', desc: 'Basic steam engines', cost: 4500 },
        { level: 2, name: 'Electrification', nameFa: 'برق‌رسانی', desc: 'National power grid', cost: 11000 },
        { level: 3, name: 'Nuclear Fission', nameFa: 'شکافت هسته‌ای', desc: 'Nuclear power plants', cost: 28000 },
        { level: 4, name: 'Fusion Research', nameFa: 'تحقیقات ادغام', desc: 'Early fusion reactors', cost: 55000 },
        { level: 5, name: 'Infinite Energy', nameFa: 'انرژی بی‌نهایت', desc: 'Unlimited clean power', cost: 110000 },
    ],
    medical: [
        { level: 1, name: 'Basic Medicine', nameFa: 'پزشکی پایه', desc: 'Field hospitals and triage', cost: 3500 },
        { level: 2, name: 'Vaccines', nameFa: 'واکسن‌ها', desc: 'Disease prevention programs', cost: 9000 },
        { level: 3, name: 'Surgical Advances', nameFa: 'پیشرفت‌های جراحی', desc: 'Advanced surgical procedures', cost: 20000 },
        { level: 4, name: 'Bioengineering', nameFa: 'مهندسی زیستی', desc: 'Genetic enhancements', cost: 42000 },
        { level: 5, name: 'Immortality Research', nameFa: 'تحقیقات جاودانگی', desc: 'Radical life extension', cost: 85000 },
    ],
    communication: [
        { level: 1, name: 'Telegraph', nameFa: 'تلگراف', desc: 'Wired long-distance comms', cost: 3000 },
        { level: 2, name: 'Radio', nameFa: 'رادیو', desc: 'Wireless broadcasts', cost: 8000 },
        { level: 3, name: 'Satellite Network', nameFa: 'شبکه ماهواره‌ای', desc: 'Orbital communication relay', cost: 21000 },
        { level: 4, name: 'Internet', nameFa: 'اینترنت', desc: 'Global information network', cost: 44000 },
        { level: 5, name: 'Neural Link', nameFa: 'ارتباط عصبی', desc: 'Direct brain-computer interface', cost: 88000 },
    ],
    industry: [
        { level: 1, name: 'Assembly Line', nameFa: 'خط مونتاژ', desc: 'Mass production basics', cost: 4000 },
        { level: 2, name: 'Automation', nameFa: 'اتوماسیون', desc: 'Mechanized production', cost: 10000 },
        { level: 3, name: 'Robotics', nameFa: 'رباتیک', desc: 'Industrial robots', cost: 24000 },
        { level: 4, name: 'Nanotech', nameFa: 'نانو تکنولوژی', desc: 'Molecular manufacturing', cost: 52000 },
        { level: 5, name: 'Singularity', nameFa: 'تکینگی', desc: 'Self-replicating factories', cost: 105000 },
    ],
}

const RAIL_TABS = [
    { id: 'overview', icon: '📊', label: 'Overview' },
    { id: 'military', icon: '⚔️', label: 'Military Tech' },
    { id: 'economic', icon: '📊', label: 'Economic Tech' },
    { id: 'energy', icon: '⚡', label: 'Energy Tech' },
    { id: 'medical', icon: '💊', label: 'Medical Tech' },
    { id: 'communication', icon: '📡', label: 'Communication' },
    { id: 'industry', icon: '🏭', label: 'Industry' },
]

function getTechStatus(nodeLevel, currentLevel) {
    if (nodeLevel < currentLevel) return 'researched'
    if (nodeLevel === currentLevel) return 'available'
    return 'locked'
}

function getResearchCost(level) {
    return Math.floor(2000 * Math.pow(level, 1.8))
}

export default function Technology({ user }) {
    const { i18n } = useTranslation()
    const isFa = i18n.language === 'fa'
    const navigate = useNavigate()
    // Specialized screens return to the map, not to a removed /dashboard.
    const { backTo } = useMyCountry()

    const [loading, setLoading] = useState(true)
    const [country, setCountry] = useState(null)
    const [activeTab, setActiveTab] = useState('overview')
    const [researching, setResearching] = useState(false)
    const [toast, setToast] = useState(null)

    useEffect(() => {
        api.getCountries(`owner_id=${user.id}`)
            .then(res => {
                const list = Array.isArray(res) ? res : (res.items || [])
                if (list.length > 0) {
                    const c = list[0]
                    setCountry(c)
                }
            })
            .catch(() => {})
            .finally(() => setLoading(false))
    }, [user.id])

    const handleResearch = async (category) => {
        if (!country || researching) return
        setResearching(true)
        try {
            await api.researchTech?.(country.id, category)
            const c = await api.getCountry(country.id)
            setCountry(c)
            setToast(`🔬 ${category} research complete!`)
            setTimeout(() => setToast(null), 3000)
        } catch (err) {
            setToast(err.message || 'Research failed')
            setTimeout(() => setToast(null), 3000)
        } finally {
            setResearching(false)
        }
    }

    if (loading) return <div className="nc-shell"><div className="nc-empty"><div className="spinner" /></div></div>
    if (!country) return <div className="nc-shell"><div className="nc-empty"><span className="nc-empty-icon">🔬</span><span>{isFa ? 'کشوری ندارید' : 'No nation under command'}</span></div></div>

    const techLevel = country.technology_level || 1
    const treasury = country.treasury || 0
    const totalResearched = TECH_CATEGORIES.reduce((sum, cat) => {
        const nodes = TECH_NODES[cat.id] || []
        return sum + nodes.filter(n => n.level < techLevel).length
    }, 0)
    const totalNodes = TECH_CATEGORIES.length * 5
    const overallProgress = totalNodes > 0 ? (totalResearched / totalNodes) * 100 : 0

    const activeCategory = TECH_CATEGORIES.find(c => c.id === activeTab)

    return (
        <div className="nc-shell" style={{ display: 'flex', flexDirection: 'column', background: 'radial-gradient(1200px 500px at 50% -8%, rgba(34,211,238,0.08) 0%, transparent 60%), linear-gradient(180deg, #18242e 0%, var(--nc-bg) 34%, #141b21 70%, #161817 100%)' }}>
            {toast && (
                <div className="nc-toast" style={{ color: toast.includes('failed') ? 'var(--nc-danger)' : undefined }}>
                    {toast}
                </div>
            )}

            {/* ═══ TOP HUD ═══ */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '0.6rem 1.2rem', background: 'var(--nc-glass)', borderBottom: '1px solid var(--nc-border)', flexShrink: 0 }}>
                <button className="nc-btn nc-btn-ghost" onClick={() => navigate(backTo)} style={{ fontSize: '1.1rem' }}>←</button>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.4rem' }}>🔬</span>
                    <span style={{ fontFamily: 'var(--font-game)', fontSize: '1.1rem', fontWeight: 800, color: 'var(--nc-cyan)', letterSpacing: '0.06em' }}>
                        {isFa ? 'مرکز فرمان فناوری' : 'TECHNOLOGY COMMAND'}
                    </span>
                </div>
                <div style={{ flex: 1 }} />
                <div style={{ display: 'flex', alignItems: 'center', gap: '1.2rem' }}>
                    <div className="nc-res"><span className="nc-res-icon">🔬</span><div className="nc-res-data"><span className="nc-res-val">Lv.{techLevel}</span><span className="nc-res-rate up">TECH LEVEL</span></div></div>
                    <div className="nc-res"><span className="nc-res-icon">📡</span><div className="nc-res-data"><span className="nc-res-val">{totalResearched}/{totalNodes}</span><span className="nc-res-rate up">RESEARCHED</span></div></div>
                    <div className="nc-res"><span className="nc-res-icon">💰</span><div className="nc-res-data"><span className="nc-res-val">{fmtCompact(treasury)}</span><span className="nc-res-rate up">TREASURY</span></div></div>
                </div>
                <div className="nc-badge cyan">{country.name}</div>
            </div>

            {/* ═══ MAIN CONTENT ═══ */}
            <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
                {/* Left Rail */}
                <nav className="nc-rail" style={{ margin: '0.6rem 0 0.6rem 0.6rem', height: 'auto' }}>
                    {RAIL_TABS.map(tab => (
                        <button key={tab.id} className={`nc-rail-btn ${activeTab === tab.id ? 'active' : ''}`} onClick={() => setActiveTab(tab.id)} title={tab.label}>
                            <span className="nc-rail-icon">{tab.icon}</span>
                            <span className="nc-rail-label">{tab.label}</span>
                        </button>
                    ))}
                </nav>

                {/* Center Content */}
                <div style={{ flex: 1, overflow: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }} className="nc-scroll">
                    {activeTab === 'overview' && (
                        <OverviewTab
                            techLevel={techLevel}
                            totalResearched={totalResearched}
                            totalNodes={totalNodes}
                            overallProgress={overallProgress}
                            treasury={treasury}
                            researching={researching}
                            onResearch={handleResearch}
                            isFa={isFa}
                        />
                    )}

                    {activeCategory && (
                        <CategoryTab
                            category={activeCategory}
                            techLevel={techLevel}
                            treasury={treasury}
                            researching={researching}
                            onResearch={handleResearch}
                            isFa={isFa}
                        />
                    )}
                </div>

                {/* Right Inspector */}
                <div style={{ width: '260px', flexShrink: 0, padding: '0.6rem 0.6rem 0.6rem 0', overflow: 'auto' }} className="nc-scroll">
                    <SidePanel country={country} techLevel={techLevel} totalResearched={totalResearched} totalNodes={totalNodes} isFa={isFa} />
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   OVERVIEW TAB
   ═══════════════════════════════════════════════════ */
function OverviewTab({ techLevel, totalResearched, totalNodes, overallProgress, treasury, researching, onResearch, isFa }) {
    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            {/* Overall Progress */}
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)' }}>
                    <span>🔬</span> {isFa ? 'پیشرفت کلی فناوری' : 'TECHNOLOGY PROGRESS'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                        <div style={{ fontSize: '2.5rem', fontWeight: 800, fontFamily: 'var(--font-display)', color: 'var(--nc-cyan)' }}>
                            {Math.floor(overallProgress)}%
                        </div>
                        <div style={{ flex: 1 }}>
                            <div className="nc-progress" style={{ height: '12px' }}>
                                <div className="nc-progress-fill cyan" style={{ width: `${overallProgress}%` }} />
                            </div>
                            <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)', marginTop: '0.3rem' }}>
                                {isFa ? `${totalResearched} از ${totalNodes} فناوری تحقیق شده` : `${totalResearched} of ${totalNodes} technologies researched`}
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Category Grid */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                    <span>📋</span> {isFa ? 'دسته‌بندی فناوری' : 'TECHNOLOGY CATEGORIES'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.8rem' }}>
                        {TECH_CATEGORIES.map(cat => {
                            const nodes = TECH_NODES[cat.id] || []
                            const researched = nodes.filter(n => n.level < techLevel).length
                            const catProgress = nodes.length > 0 ? (researched / nodes.length) * 100 : 0
                            const nextNode = nodes.find(n => n.level >= techLevel)
                            const canAffordNext = nextNode ? treasury >= nextNode.cost : false
                            const isCurrent = nextNode && nextNode.level === techLevel

                            return (
                                <div key={cat.id} className="nc-panel" style={{
                                    borderColor: isCurrent && canAffordNext ? `${cat.color}44` : undefined,
                                    cursor: 'pointer',
                                }}>
                                    <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', alignItems: 'center', textAlign: 'center' }}>
                                        <div style={{ fontSize: '2rem' }}>{cat.icon}</div>
                                        <div style={{ fontWeight: 700, fontSize: '0.85rem', color: cat.color }}>
                                            {isFa ? cat.labelFa : cat.label}
                                        </div>
                                        <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)' }}>
                                            {researched}/{nodes.length}
                                        </div>
                                        <div className="nc-progress" style={{ width: '100%' }}>
                                            <div className="nc-progress-fill gold" style={{ width: `${catProgress}%` }} />
                                        </div>
                                        {nextNode && (
                                            <div style={{ fontSize: '0.65rem', color: canAffordNext ? 'var(--nc-success)' : 'var(--nc-text-muted)' }}>
                                                Next: {fmtCompact(nextNode.cost)} 💰
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            </div>
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   CATEGORY TAB
   ═══════════════════════════════════════════════════ */
function CategoryTab({ category, techLevel, treasury, researching, onResearch, isFa }) {
    const nodes = TECH_NODES[category.id] || []
    const nextNode = nodes.find(n => n.level >= techLevel)
    const canAffordNext = nextNode ? treasury >= nextNode.cost : false

    return (
        <div style={{ animation: 'fadeIn 0.3s ease' }}>
            <div className="nc-panel" style={{ marginBottom: '0.8rem' }}>
                <div className="nc-panel-header" style={{ color: category.color }}>
                    <span>{category.icon}</span> {isFa ? category.labelFa : category.label}
                    <span className="nc-badge cyan" style={{ marginLeft: 'auto' }}>Lv.{techLevel}</span>
                </div>
                <div className="nc-panel-body">
                    {/* Tech Tree Visualization */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                        {nodes.map((node, idx) => {
                            const status = getTechStatus(node.level, techLevel)
                            const isResearched = status === 'researched'
                            const isCurrent = status === 'available'
                            const isLocked = status === 'locked'
                            const progress = isResearched ? 100 : isCurrent ? 33 : 0

                            return (
                                <div key={node.level} style={{ display: 'flex', alignItems: 'stretch', gap: '0.6rem' }}>
                                    {/* Level Connector */}
                                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: '32px', flexShrink: 0 }}>
                                        <div style={{
                                            width: '32px', height: '32px', borderRadius: '50%',
                                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            fontWeight: 800, fontSize: '0.8rem',
                                            background: isResearched ? 'rgba(34,197,94,0.15)' : isCurrent ? 'rgba(244,201,93,0.15)' : 'rgba(255,255,255,0.05)',
                                            color: isResearched ? 'var(--nc-success)' : isCurrent ? 'var(--nc-gold)' : 'var(--nc-text-muted)',
                                            border: `2px solid ${isResearched ? 'var(--nc-success)' : isCurrent ? 'var(--nc-gold)' : 'var(--nc-border)'}`,
                                        }}>
                                            {isResearched ? '✓' : node.level}
                                        </div>
                                        {idx < nodes.length - 1 && (
                                            <div style={{
                                                width: '2px', flex: 1,
                                                background: isResearched ? 'var(--nc-success)' : 'rgba(255,255,255,0.1)',
                                                marginTop: '4px',
                                            }} />
                                        )}
                                    </div>

                                    {/* Tech Node */}
                                    <div className="nc-panel" style={{
                                        flex: 1,
                                        opacity: isLocked ? 0.5 : 1,
                                        borderColor: isResearched ? 'rgba(34,197,94,0.3)' : isCurrent ? 'rgba(244,201,93,0.3)' : undefined,
                                    }}>
                                        <div className="nc-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', padding: '0.8rem' }}>
                                            <div style={{
                                                width: '48px', height: '48px', borderRadius: '10px',
                                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                fontSize: '1.6rem',
                                                background: isResearched ? 'rgba(34,197,94,0.1)' : isCurrent ? 'rgba(244,201,93,0.1)' : 'rgba(255,255,255,0.03)',
                                            }}>
                                                {isResearched ? '✅' : category.icon}
                                            </div>
                                            <div style={{ flex: 1 }}>
                                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                    <span style={{ fontWeight: 700, fontSize: '0.9rem', color: isResearched ? 'var(--nc-success)' : isCurrent ? 'var(--nc-gold)' : 'var(--nc-text)' }}>
                                                        {isFa ? node.nameFa : node.name}
                                                    </span>
                                                    <span className={`nc-badge ${isResearched ? 'green' : isCurrent ? 'gold' : ''}`} style={{
                                                        fontSize: '0.6rem',
                                                        opacity: isLocked ? 0.5 : 1,
                                                    }}>
                                                        {isResearched ? (isFa ? 'تحقیق شده' : 'RESEARCHED') : isCurrent ? (isFa ? 'موجود' : 'AVAILABLE') : (isFa ? 'قفل' : 'LOCKED')}
                                                    </span>
                                                </div>
                                                <div style={{ fontSize: '0.72rem', color: 'var(--nc-text-muted)', marginTop: '0.2rem' }}>
                                                    {node.desc}
                                                </div>
                                                <div style={{ marginTop: '0.4rem' }}>
                                                    <div className="nc-progress" style={{ height: '4px' }}>
                                                        <div className={`nc-progress-fill ${isResearched ? 'green' : 'gold'}`} style={{ width: `${progress}%` }} />
                                                    </div>
                                                </div>
                                            </div>
                                            <div style={{ textAlign: 'right', minWidth: '80px' }}>
                                                <div style={{ fontSize: '0.7rem', color: 'var(--nc-text-muted)' }}>
                                                    {isFa ? 'هزینه' : 'Cost'}
                                                </div>
                                                <div style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '0.85rem', color: 'var(--nc-gold)' }}>
                                                    {fmtCompact(node.cost)}
                                                </div>
                                                {!isResearched && (
                                                    <div style={{ fontSize: '0.6rem', color: treasury >= node.cost ? 'var(--nc-success)' : 'var(--nc-danger)' }}>
                                                        {treasury >= node.cost ? (isFa ? 'موجود' : 'AFFORDABLE') : (isFa ? 'نیاز به بودجه' : 'NEED FUNDS')}
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            </div>

            {/* Research Button */}
            {nextNode && nextNode.level === techLevel && (
                <div className="nc-panel">
                    <div className="nc-panel-header" style={{ color: 'var(--nc-gold)' }}>
                        <span>🔬</span> {isFa ? 'عملیات تحقیق' : 'RESEARCH OPERATION'}
                    </div>
                    <div className="nc-panel-body" style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                        <div style={{ flex: 1 }}>
                            <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>
                                {isFa ? nextNode.nameFa : nextNode.name}
                            </div>
                            <div style={{ fontSize: '0.75rem', color: 'var(--nc-text-muted)' }}>
                                {isFa ? 'هزینه تحقیق:' : 'Research Cost:'} <span style={{ color: 'var(--nc-gold)', fontWeight: 700 }}>{fmtCompact(nextNode.cost)}</span>
                            </div>
                        </div>
                        <button
                            className={`nc-btn ${canAffordNext ? 'nc-btn-primary' : 'nc-btn-ghost'}`}
                            onClick={() => onResearch(category.id)}
                            disabled={researching || !canAffordNext}
                            style={{ minWidth: '140px' }}
                        >
                            {researching ? '⏳' : canAffordNext ? `🔬 ${isFa ? 'تحقیق' : 'RESEARCH'}` : `💰 ${isFa ? 'کمبود بودجه' : 'INSUFFICIENT'}`}
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}

/* ═══════════════════════════════════════════════════
   SIDE PANEL (RIGHT)
   ═══════════════════════════════════════════════════ */
function SidePanel({ country, techLevel, totalResearched, totalNodes, isFa }) {
    const c = country || {}

    return (
        <>
            {/* Country Tech Info */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-cyan)', fontSize: '0.75rem' }}>
                    <span>🏴</span> {c.name || (isFa ? 'کشور' : 'NATION')}
                </div>
                <div className="nc-panel-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>🔬</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'سطح فناوری' : 'Tech Level'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: 'var(--nc-cyan)' }}>Lv.{techLevel}</span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>📡</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'تحقیق شده' : 'Researched'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: 'var(--nc-success)' }}>{totalResearched}/{totalNodes}</span>
                    </div>
                    <div className="nc-row" style={{ padding: '0.4rem 0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>💰</span>
                        <div className="nc-row-body">
                            <div className="nc-row-title" style={{ fontSize: '0.75rem' }}>{isFa ? 'خزانه' : 'Treasury'}</div>
                        </div>
                        <span className="nc-row-value" style={{ color: 'var(--nc-gold)' }}>{fmtCompact(c.treasury || 0)}</span>
                    </div>
                </div>
            </div>

            {/* Tech Progress */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-gold)', fontSize: '0.75rem' }}>
                    <span>📊</span> {isFa ? 'پیشرفت دسته‌ها' : 'CATEGORY PROGRESS'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                        {TECH_CATEGORIES.map(cat => {
                            const nodes = TECH_NODES[cat.id] || []
                            const researched = nodes.filter(n => n.level < techLevel).length
                            const pct = nodes.length > 0 ? (researched / nodes.length) * 100 : 0
                            return (
                                <div key={cat.id}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', marginBottom: '0.2rem' }}>
                                        <span style={{ color: 'var(--nc-text-muted)' }}>{cat.icon} {isFa ? cat.labelFa : cat.label}</span>
                                        <span style={{ color: cat.color }}>{researched}/{nodes.length}</span>
                                    </div>
                                    <div className="nc-progress" style={{ height: '4px' }}>
                                        <div className="nc-progress-fill gold" style={{ width: `${pct}%` }} />
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                </div>
            </div>

            {/* Quick Stats */}
            <div className="nc-panel">
                <div className="nc-panel-header" style={{ color: 'var(--nc-purple)', fontSize: '0.75rem' }}>
                    <span>⭐</span> {isFa ? 'آمار سریع' : 'QUICK STATS'}
                </div>
                <div className="nc-panel-body">
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
                        <div className="nc-stat" style={{ padding: '0.5rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-cyan)', fontSize: '0.85rem' }}>{techLevel}</span>
                            <span className="nc-stat-label">{isFa ? 'سطح' : 'Level'}</span>
                        </div>
                        <div className="nc-stat" style={{ padding: '0.5rem', borderRadius: '8px', background: 'rgba(255,255,255,0.02)' }}>
                            <span className="nc-stat-val" style={{ color: 'var(--nc-success)', fontSize: '0.85rem' }}>{Math.floor((totalResearched / totalNodes) * 100)}%</span>
                            <span className="nc-stat-label">{isFa ? 'کل' : 'Total'}</span>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
