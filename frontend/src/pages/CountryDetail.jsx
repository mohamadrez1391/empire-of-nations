import { useState, useEffect, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { fmtCompact, fmtMoney } from '../utils/format'

const FLAG_MAP = {
    'Ottoman Empire': '🏰', 'British Empire': '🇬🇧', 'France': '🇫🇷', 'Germany': '🇩🇪',
    'Russia': '🇷🇺', 'USSR': '☭', 'Austria-Hungary': '🏰', 'Italy': '🇮🇹',
    'USA': '🇺🇸', 'Japan': '🇯🇵', 'Serbia': '🇷🇸', 'Nazi Germany': '🏴',
    'United Kingdom': '🇬🇧', 'China': '🇨🇳', 'Poland': '🇵🇱', 'Turkey': '🇹🇷',
    'UK': '🇬🇧', 'Iran': '🇮🇷', 'Iraq': '🇮🇶', 'Syria': '🇸🇾', 'Egypt': '🇪🇬',
    'Saudi Arabia': '🇸🇦', 'Israel': '🇮🇱', 'Pakistan': '🇵🇰', 'South Korea': '🇰🇷',
    'North Korea': '🇰🇵', 'Vietnam': '🇻🇳', 'Thailand': '🇹🇭', 'Indonesia': '🇮🇩',
    'Australia': '🇦🇺', 'Canada': '🇨🇦', 'Mexico': '🇲🇽', 'Brazil': '🇧🇷',
    'Argentina': '🇦🇷', 'Spain': '🇪🇸', 'Portugal': '🇵🇹', 'Netherlands': '🇳🇱',
    'Belgium': '🇧🇪', 'Sweden': '🇸🇪', 'Norway': '🇳🇴', 'Denmark': '🇩🇰',
    'Finland': '🇫🇮', 'Switzerland': '🇨🇭', 'Austria': '🇦🇹', 'Greece': '🇬🇷',
    'Romania': '🇷🇴', 'Ukraine': '🇺🇦', 'India': '🇮🇳',
    'Nigeria': '🇳🇬',
    'South Africa': '🇿🇦', 'Kenya': '🇰🇪', 'Ethiopia': '🇪🇹', 'Morocco': '🇲🇦',
    'Algeria': '🇩🇿', 'Libya': '🇱🇾', 'Tunisia': '🇹🇳', 'Ireland': '🇮🇪',
    'Czech Republic': '🇨🇿', 'Hungary': '🇭🇺', 'Bulgaria': '🇧🇬', 'Croatia': '🇭🇷',
    'Slovenia': '🇸🇮', 'Lithuania': '🇱🇹', 'Latvia': '🇱🇻', 'Estonia': '🇪🇪',
    'Georgia': '🇬🇪', 'Armenia': '🇦🇲', 'Azerbaijan': '🇦🇿', 'Kazakhstan': '🇰🇿',
    'Mongolia': '🇲🇳', 'Nepal': '🇳🇵', 'Bangladesh': '🇧🇩', 'Sri Lanka': '🇱🇰',
    'Myanmar': '🇲🇲', 'Cambodia': '🇰🇭', 'Laos': '🇱🇦', 'Malaysia': '🇲🇾',
    'Philippines': '🇵🇭', 'Singapore': '🇸🇬', 'Taiwan': '🇹🇼', 'New Zealand': '🇳🇿',
    'Fiji': '🇫🇯', 'Cuba': '🇨🇺', 'Jamaica': '🇯🇲', 'Panama': '🇵🇦',
    'Venezuela': '🇻🇪', 'Ecuador': '🇪🇨', 'Bolivia': '🇧🇴', 'Peru': '🇵🇪',
    'Chile': '🇨🇱', 'Colombia': '🇨🇴', 'Paraguay': '🇵🇾', 'Uruguay': '🇺🇾',
    'Guatemala': '🇬🇹', 'Honduras': '🇭🇳', 'El Salvador': '🇸🇻', 'Nicaragua': '🇳🇮',
    'Costa Rica': '🇨🇷', 'Dominican Republic': '🇩🇴', 'Haiti': '🇭🇹', 'Iceland': '🇮🇸',
    'Luxembourg': '🇱🇺', 'Malta': '🇲🇹', 'Cyprus': '🇨🇾', 'Somalia': '🇸🇴',
    'Sudan': '🇸🇩', 'Chad': '🇹🇩', 'Niger': '🇳🇪', 'Mali': '🇲🇱',
    'Senegal': '🇸🇳', 'Guinea': '🇬🇳', 'Cameroon': '🇨🇲', 'Ghana': '🇬🇭',
    'Tanzania': '🇹🇿', 'Uganda': '🇺🇬', 'Congo': '🇨🇩', 'Angola': '🇦🇴',
    'Mozambique': '🇲🇿', 'Zimbabwe': '🇿🇼', 'Zambia': '🇿🇲', 'Madagascar': '🇲🇬',
    'Papua New Guinea': '🇵🇬', 'Uzbekistan': '🇺🇿', 'Turkmenistan': '🇹🇲',
    'Kyrgyzstan': '🇰🇬', 'Tajikistan': '🇹🇯', 'Afghanistan': '🇦🇫',
    'Slovakia': '🇸🇰', 'Belarus': '🇧🇾', 'Suriname': '🇸🇷', 'Guyana': '🇬🇾',
}

const GOVT_LABELS = {
    republic: { en: 'Republic', fa: 'جمهوری' },
    monarchy: { en: 'Monarchy', fa: 'پادشاهی' },
    dictatorship: { en: 'Dictatorship', fa: 'دیکتاتوری' },
    theocracy: { en: 'Theocracy', fa: 'تئوکراسی' },
}

const UNIT_INFO = {
    infantry: { icon: '🪖', cost: 100, upkeep: 10, en: 'Infantry', fa: 'پیاده‌نظام' },
    armor: { icon: '🛡️', cost: 300, upkeep: 30, en: 'Armor', fa: 'زرهی' },
    artillery: { icon: '💥', cost: 250, upkeep: 25, en: 'Artillery', fa: 'توپخانه' },
    fighter: { icon: '✈️', cost: 500, upkeep: 50, en: 'Fighters', fa: 'جنگنده' },
    naval: { icon: '🚢', cost: 400, upkeep: 40, en: 'Naval', fa: 'دریایی' },
    drones: { icon: '🤖', cost: 350, upkeep: 20, en: 'Drones', fa: 'پهپاد' },
    missiles: { icon: '🚀', cost: 600, upkeep: 40, en: 'Missiles', fa: 'موشک' },
    cyber: { icon: '💻', cost: 200, upkeep: 15, en: 'Cyber', fa: 'سایبری' },
}

const BUILDING_INFO = {
    factory: { icon: '🏭', en: 'Factory', fa: 'کارخانه', cost: 500 },
    barracks: { icon: '🏛️', en: 'Barracks', fa: 'پادگان', cost: 300 },
    research_center: { icon: '🔬', en: 'Research', fa: 'تحقیقات', cost: 700 },
    port: { icon: '⚓', en: 'Port', fa: 'بندر', cost: 800 },
    airport: { icon: '✈️', en: 'Airport', fa: 'فرودگاه', cost: 900 },
    power_plant: { icon: '⚡', en: 'Power Plant', fa: 'نیروگاه', cost: 600 },
    refinery: { icon: '🛢️', en: 'Refinery', fa: 'پالایشگاه', cost: 750 },
    military_base: { icon: '🏰', en: 'Military Base', fa: 'پایگاه نظامی', cost: 1000 },
}

const INFRA_INFO = {
    road: { icon: '🛣️', en: 'Road Network', fa: 'شبکه جاده', cost: 200 },
    railway: { icon: '🚂', en: 'Railway', fa: 'خط آهن', cost: 400 },
    airport: { icon: '✈️', en: 'Airport', fa: 'فرودگاه', cost: 800 },
    port: { icon: '⚓', en: 'Port', fa: 'بندر', cost: 600 },
    hospital: { icon: '🏥', en: 'Hospital', fa: 'بیمارستان', cost: 500 },
    school: { icon: '🏫', en: 'School', fa: 'مدرسه', cost: 300 },
    university: { icon: '🎓', en: 'University', fa: 'دانشگاه', cost: 700 },
    power_grid: { icon: '⚡', en: 'Power Grid', fa: 'شبکه برق', cost: 500 },
    water_supply: { icon: '💧', en: 'Water Supply', fa: 'تأمین آب', cost: 350 },
    internet: { icon: '🌐', en: 'Internet', fa: 'اینترنت', cost: 450 },
}

function Flag({ name, size = 48 }) {
    const emoji = FLAG_MAP[name]
    const code = name?.substring(0, 2)?.toUpperCase() || '??'
    if (emoji) return <div style={{ width: size, height: size, borderRadius: size * 0.22, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: size * 0.55, background: 'rgba(244,201,93,0.06)', border: '1px solid rgba(244,201,93,0.15)' }}>{emoji}</div>
    return <div style={{ width: size, height: size, borderRadius: size * 0.22, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: size * 0.38, fontFamily: "'Cinzel',serif", fontWeight: 900, color: '#F4C95D', background: 'rgba(244,201,93,0.06)', border: '1px solid rgba(244,201,93,0.15)' }}>{code}</div>
}

export default function CountryDetail({ user }) {
    const { i18n } = useTranslation()
    const { id } = useParams()
    const navigate = useNavigate()
    const isFa = i18n.language === 'fa'
    const [country, setCountry] = useState(null)
    const [buildings, setBuildings] = useState([])
    const [units, setUnits] = useState([])
    const [provinces, setProvinces] = useState([])
    const [infra, setInfra] = useState([])
    const [infraCatalog, setInfraCatalog] = useState([])
    const [forces, setForces] = useState([])
    const [movements, setMovements] = useState([])
    const [unrest, setUnrest] = useState([])
    const [diplomacy, setDiplomacy] = useState([])
    const [inventory, setInventory] = useState([])
    const [equipCatalog, setEquipCatalog] = useState([])
    const [loading, setLoading] = useState(true)
    const [tab, setTab] = useState('overview')
    const [taxRate, setTaxRate] = useState(10)
    const [recruitType, setRecruitType] = useState('infantry')
    const [recruitQty, setRecruitQty] = useState(1)
    const [buildType, setBuildType] = useState('factory')
    const [buildInfraKind, setBuildInfraKind] = useState('road')
    const [attackTarget, setAttackTarget] = useState('')
    const [attackDomain, setAttackDomain] = useState('land')
    const [suppressing, setSuppressing] = useState(null)
    const [buying, setBuying] = useState(null)
    const [creatingAlliance, setCreatingAlliance] = useState(false)
    const [allianceName, setAllianceName] = useState('')

    const t = (en, fa) => isFa ? (fa || en) : en

    const refresh = async () => {
        if (!id) return
        try {
            setLoading(true)
            const [c, b, u, p, f, mv, ur, d, inv, ec, ic] = await Promise.allSettled([
                api.getCountry(id),
                api.getCountryBuildings(id),
                api.getCountryUnits(id),
                api.getCountryProvinces(id),
                api.getCountryForces(id),
                api.getCountryMovements(id),
                api.getUnrest(id),
                api.getDiplomaticRelations(id),
                api.getCountryInventory(id),
                api.getEquipmentCatalog(),
                api.getInfraCatalog(),
            ])
            if (c.status === 'fulfilled') setCountry(c.value)
            if (b.status === 'fulfilled') setBuildings(b.value?.results || b.value || [])
            if (u.status === 'fulfilled') setUnits(u.value?.results || u.value || [])
            if (p.status === 'fulfilled') setProvinces(p.value?.results || p.value || [])
            if (f.status === 'fulfilled') setForces(f.value?.results || f.value || [])
            if (mv.status === 'fulfilled') setMovements(mv.value?.results || mv.value || [])
            if (ur.status === 'fulfilled') setUnrest(ur.value?.results || ur.value || [])
            if (d.status === 'fulfilled') setDiplomacy(d.value?.results || d.value || [])
            if (inv.status === 'fulfilled') setInventory(inv.value?.results || inv.value || [])
            if (ec.status === 'fulfilled') setEquipCatalog(ec.value?.results || ec.value || [])
            if (ic.status === 'fulfilled') {
                const cat = ic.value?.results || ic.value || []
                setInfraCatalog(cat.length ? cat : Object.keys(INFRA_INFO).map(k => ({ id: k, kind: k, ...INFRA_INFO[k] })))
            }
            const cData = c.status === 'fulfilled' ? c.value : null
            if (cData?.tax_rate != null) setTaxRate(cData.tax_rate)
        } catch (e) { console.error(e) } finally { setLoading(false) }
    }

    useEffect(() => { refresh() }, [id])

    const handleRecruit = async () => {
        try { await api.recruit(id, recruitType, recruitQty); refresh() } catch (e) { alert(e.message) }
    }
    const handleBuild = async () => {
        try { await api.build(id, buildType); refresh() } catch (e) { alert(e.message) }
    }
    const handleBuildInfra = async () => {
        try { await api.buildInfra(id, buildInfraKind); refresh() } catch (e) { alert(e.message) }
    }
    const handleSetTax = async () => {
        try { await api.setTax(id, taxRate); refresh() } catch (e) { alert(e.message) }
    }
    const handleSuppress = async (unrestId) => {
        setSuppressing(unrestId)
        try { await api.suppressUnrest(id, unrestId); refresh() } catch (e) { alert(e.message) }
        setSuppressing(null)
    }
    const handleAttack = async () => {
        if (!attackTarget) return
        try { await api.attack(id, attackTarget, attackDomain); refresh() } catch (e) { alert(e.message) }
    }
    const handleBuyEquipment = async (eqId) => {
        setBuying(eqId)
        try { await api.buyEquipment(id, eqId); refresh() } catch (e) { alert(e.message) }
        setBuying(null)
    }
    const handleCreateAlliance = async () => {
        if (!allianceName.trim()) return
        try { await api.createAlliance(id, allianceName.trim(), ''); setCreatingAlliance(false); setAllianceName(''); refresh() } catch (e) { alert(e.message) }
    }
    const handleJoinAlliance = async (aId) => {
        try { await api.joinAlliance(id, aId); refresh() } catch (e) { alert(e.message) }
    }
    const handleLeaveAlliance = async (aId) => {
        try { await api.leaveAlliance(id, aId); refresh() } catch (e) { alert(e.message) }
    }

    const isOwner = user && (country?.owner_id === user.id || user.is_superuser)
    const totalUnits = useMemo(() => units.reduce((s, u) => s + (u.quantity || 0), 0), [units])
    const totalBuildings = useMemo(() => buildings.reduce((s, b) => s + (b.quantity || 0), 0), [buildings])
    const militaryPower = useMemo(() => units.reduce((s, u) => s + (u.quantity || 0) * (u.power || 10), 0), [units])

    const RAIL_ITEMS = [
        { id: 'overview', icon: '📊', label: t('Overview', 'نمای کلی') },
        { id: 'buildings', icon: '🏗️', label: t('Buildings', 'ساختمان‌ها') },
        { id: 'military', icon: '⚔️', label: t('Military', 'نظامی') },
        { id: 'infra', icon: '🛤️', label: t('Infrastructure', 'زیرساخت') },
        { id: 'diplomacy', icon: '🤝', label: t('Diplomacy', 'دیپلماسی') },
        { id: 'equipment', icon: '🎯', label: t('Equipment', 'تجهیزات') },
        { id: 'unrest', icon: '🔥', label: t('Unrest', 'ناآرامی') },
    ]

    if (loading) return (
        <div className="nc-shell" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 40, marginBottom: 12 }}>⏳</div>
                <div style={{ color: '#AFC4D0' }}>{t('Loading...', 'در حال بارگذاری...')}</div>
            </div>
        </div>
    )
    if (!country) return (
        <div className="nc-shell" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div className="nc-empty"><div className="nc-empty-icon">🏳️</div>{t('Country not found', 'کشور یافت نشد')}</div>
        </div>
    )

    return (
        <div className="nc-shell">
            <style>{`
                .cd-top{display:flex;align-items:center;gap:12px;padding:12px 20px;background:rgba(5,10,18,0.88);backdrop-filter:blur(20px);border-bottom:1px solid rgba(244,201,93,0.12);flex-shrink:0}
                .cd-top .cd-back{background:none;border:none;color:#F4C95D;font-size:20px;cursor:pointer;padding:4px 8px;border-radius:6px;transition:all 0.2s}
                .cd-top .cd-back:hover{background:rgba(244,201,93,0.1)}
                .cd-top .cd-title{font-family:'Cinzel',serif;font-size:1.15rem;font-weight:700;color:#F4C95D;letter-spacing:0.05em}
                .cd-top .cd-cname{font-size:1rem;color:#F4F8FB;font-weight:500;margin-left:8px}
                .cd-top .cd-stats{display:flex;gap:16px;margin-left:auto}
                .cd-top .cd-stat{text-align:center}
                .cd-top .cd-stat-val{font-family:'Orbitron',monospace;font-size:0.95rem;color:#F4C95D;font-weight:600}
                .cd-top .cd-stat-lbl{font-size:0.65rem;color:#718A99;text-transform:uppercase;letter-spacing:0.08em}
                .cd-body{display:flex;flex:1;min-height:0}
                .cd-rail{width:64px;background:rgba(5,10,18,0.92);border-right:1px solid rgba(244,201,93,0.08);display:flex;flex-direction:column;align-items:center;padding:8px 0;gap:4px;overflow-y:auto;flex-shrink:0}
                .cd-rail-btn{width:52px;height:52px;background:none;border:none;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;cursor:pointer;transition:all 0.2s;color:#718A99;font-size:11px}
                .cd-rail-btn:hover{background:rgba(244,201,93,0.08);color:#AFC4D0}
                .cd-rail-btn.active{background:rgba(244,201,93,0.15);color:#F4C95D;box-shadow:inset 0 0 0 1px rgba(244,201,93,0.25)}
                .cd-rail-btn span:first-child{font-size:20px}
                .cd-content{flex:1;min-width:0;overflow-y:auto;padding:16px 20px}
                .cd-side{width:280px;background:rgba(5,10,18,0.7);border-left:1px solid rgba(244,201,93,0.08);padding:16px;overflow-y:auto;flex-shrink:0}
                .cd-section{margin-bottom:20px}
                .cd-section-title{font-family:'Cinzel',serif;font-size:0.85rem;color:#F4C95D;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:10px;padding-bottom:6px;border-bottom:1px solid rgba(244,201,93,0.12)}
                .cd-grid-2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
                .cd-grid-3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
                .cd-card{background:rgba(15,25,35,0.6);border:1px solid rgba(244,201,93,0.1);border-radius:10px;padding:12px}
                .cd-card-icon{font-size:24px;margin-bottom:6px}
                .cd-card-title{font-size:0.75rem;color:#AFC4D0;margin-bottom:2px}
                .cd-card-val{font-family:'Orbitron',monospace;font-size:1.1rem;color:#F4F8FB;font-weight:600}
                .cd-row{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;background:rgba(15,25,35,0.4);border:1px solid rgba(244,201,93,0.06);margin-bottom:6px;transition:all 0.2s}
                .cd-row:hover{border-color:rgba(244,201,93,0.15);background:rgba(15,25,35,0.6)}
                .cd-row-icon{font-size:22px;width:36px;text-align:center;flex-shrink:0}
                .cd-row-body{flex:1;min-width:0}
                .cd-row-title{font-size:0.8rem;color:#F4F8FB;font-weight:500}
                .cd-row-desc{font-size:0.68rem;color:#718A99;margin-top:1px}
                .cd-row-value{font-family:'Orbitron',monospace;font-size:0.8rem;color:#F4C95D;text-align:right;flex-shrink:0}
                .cd-row-actions{display:flex;gap:4px;flex-shrink:0}
                .cd-btn{padding:6px 14px;border-radius:8px;font-size:0.75rem;font-weight:600;cursor:pointer;border:1px solid rgba(244,201,93,0.2);background:rgba(244,201,93,0.08);color:#F4C95D;transition:all 0.2s}
                .cd-btn:hover{background:rgba(244,201,93,0.18);border-color:rgba(244,201,93,0.35)}
                .cd-btn-primary{background:rgba(53,208,127,0.15);border-color:rgba(53,208,127,0.3);color:#35D07F}
                .cd-btn-primary:hover{background:rgba(53,208,127,0.25)}
                .cd-btn-danger{background:rgba(255,83,100,0.12);border-color:rgba(255,83,100,0.25);color:#FF5364}
                .cd-btn-danger:hover{background:rgba(255,83,100,0.22)}
                .cd-btn-blue{background:rgba(59,130,246,0.12);border-color:rgba(59,130,246,0.25);color:#3B82F6}
                .cd-btn-blue:hover{background:rgba(59,130,246,0.22)}
                .cd-input{background:rgba(15,25,35,0.8);border:1px solid rgba(244,201,93,0.15);border-radius:8px;padding:8px 12px;color:#F4F8FB;font-size:0.8rem;width:100%}
                .cd-input:focus{outline:none;border-color:rgba(244,201,93,0.4)}
                .cd-input::placeholder{color:#5A7080}
                .cd-select{background:rgba(15,25,35,0.8);border:1px solid rgba(244,201,93,0.15);border-radius:8px;padding:8px 12px;color:#F4F8FB;font-size:0.8rem;width:100%;appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23F4C95D' d='M2 4l4 4 4-4'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 10px center}
                .cd-select option{background:#0A1520;color:#F4F8FB}
                .cd-badge{display:inline-flex;align-items:center;gap:4px;padding:3px 8px;border-radius:6px;font-size:0.65rem;font-weight:600}
                .cd-badge-gold{background:rgba(244,201,93,0.12);color:#F4C95D;border:1px solid rgba(244,201,93,0.2)}
                .cd-badge-cyan{background:rgba(34,211,238,0.1);color:#22D3EE;border:1px solid rgba(34,211,238,0.2)}
                .cd-badge-green{background:rgba(53,208,127,0.1);color:#35D07F;border:1px solid rgba(53,208,127,0.2)}
                .cd-badge-red{background:rgba(255,83,100,0.1);color:#FF5364;border:1px solid rgba(255,83,100,0.2)}
                .cd-badge-blue{background:rgba(59,130,246,0.1);color:#3B82F6;border:1px solid rgba(59,130,246,0.2)}
                .cd-badge-orange{background:rgba(255,181,71,0.1);color:#FFB547;border:1px solid rgba(255,181,71,0.2)}
                .cd-progress{height:6px;background:rgba(255,255,255,0.06);border-radius:3px;overflow:hidden;margin-top:4px}
                .cd-progress-fill{height:100%;border-radius:3px;transition:width 0.6s}
                .cd-empty{text-align:center;padding:40px 20px;color:#5A7080}
                .cd-empty-icon{font-size:32px;margin-bottom:8px;opacity:0.5}
                @media(max-width:900px){.cd-side{display:none}}
                @media(max-width:700px){.cd-rail{flex-direction:row;width:100%;overflow-x:auto;justify-content:center;padding:4px 8px;gap:2px}.cd-rail-btn{width:44px;height:44px;font-size:9px}.cd-rail-btn span:first-child{font-size:18px}.cd-content{padding:10px}}
            `}</style>
            {/* Top HUD */}
            <div className="cd-top">
                <button className="cd-back" onClick={() => navigate(-1)}>←</button>
                <span className="cd-title">NATION COMMAND</span>
                <span className="cd-cname"><Flag name={country.name} size={24} /> {country.name}</span>
                <div className="cd-stats">
                    <div className="cd-stat"><div className="cd-stat-val">{fmtMoney(country.treasury || 0)}</div><div className="cd-stat-lbl">{t('Treasury', 'خزانه')}</div></div>
                    <div className="cd-stat"><div className="cd-stat-val">{fmtCompact(militaryPower)}</div><div className="cd-stat-lbl">{t('Military Power', 'قدرت نظامی')}</div></div>
                    <div className="cd-stat"><div className="cd-stat-val">{fmtCompact(country.population || 0)}</div><div className="cd-stat-lbl">{t('Population', 'جمعیت')}</div></div>
                </div>
            </div>
            {/* Body */}
            <div className="cd-body">
                {/* Rail */}
                <div className="cd-rail">
                    {RAIL_ITEMS.map(r => (
                        <button key={r.id} className={`cd-rail-btn${tab === r.id ? ' active' : ''}`} onClick={() => setTab(r.id)} title={r.label}>
                            <span>{r.icon}</span><span>{r.label}</span>
                        </button>
                    ))}
                </div>
                {/* Content */}
                <div className="cd-content">
                    {tab === 'overview' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Economic Overview', 'نمای اقتصادی')}</div>
                                <div className="cd-grid-2">
                                    {[
                                        { icon: '💰', label: t('Treasury', 'خزانه'), val: fmtMoney(country.treasury || 0), color: '#F4C95D' },
                                        { icon: '📈', label: t('GDP', 'تولید ناخالص'), val: fmtMoney(country.gdp || 0), color: '#35D07F' },
                                        { icon: '🏦', label: t('Tax Rate', 'نرخ مالیات'), val: `${country.tax_rate || 0}%`, color: '#3B82F6' },
                                        { icon: '⚙️', label: t('Buildings', 'ساختمان‌ها'), val: totalBuildings, color: '#22D3EE' },
                                    ].map((s, i) => (
                                        <div key={i} className="cd-card">
                                            <div className="cd-card-icon">{s.icon}</div>
                                            <div className="cd-card-title">{s.label}</div>
                                            <div className="cd-card-val" style={{ color: s.color }}>{s.val}</div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Military Overview', 'نمای نظامی')}</div>
                                <div className="cd-grid-2">
                                    {[
                                        { icon: '⚔️', label: t('Military Power', 'قدرت نظامی'), val: fmtCompact(militaryPower), color: '#FF5364' },
                                        { icon: '🎖️', label: t('Total Units', 'کل واحدها'), val: totalUnits, color: '#F4C95D' },
                                        { icon: '🛡️', label: t('Forces', 'نیروها'), val: forces.length, color: '#22D3EE' },
                                        { icon: '🔥', label: t('Unrest Events', 'ناآرامی‌ها'), val: unrest.length, color: '#FFB547' },
                                    ].map((s, i) => (
                                        <div key={i} className="cd-card">
                                            <div className="cd-card-icon">{s.icon}</div>
                                            <div className="cd-card-title">{s.label}</div>
                                            <div className="cd-card-val" style={{ color: s.color }}>{s.val}</div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Nation Info', 'اطلاعات ملت')}</div>
                                <div className="cd-grid-3">
                                    <div className="cd-card"><div className="cd-card-title">{t('Capital', 'پایتخت')}</div><div className="cd-card-val" style={{ fontSize: '0.85rem', color: '#22D3EE' }}>{country.capital || '—'}</div></div>
                                    <div className="cd-card"><div className="cd-card-title">{t('Government', 'حکومت')}</div><div className="cd-card-val" style={{ fontSize: '0.85rem', color: '#35D07F' }}>{GOVT_LABELS[country.government]?.[isFa ? 'fa' : 'en'] || country.government || '—'}</div></div>
                                    <div className="cd-card"><div className="cd-card-title">{t('Ideology', 'ایدئولوژی')}</div><div className="cd-card-val" style={{ fontSize: '0.85rem', color: '#A78BFA' }}>{country.ideology || '—'}</div></div>
                                </div>
                            </div>
                            {movements.length > 0 && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Active Movements', 'جنبش‌های فعال')}</div>
                                    {movements.map((m, i) => (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">🚩</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{m.name || m.movement_type || t('Movement', 'جنبش')}</div>
                                                <div className="cd-row-desc">{m.description || m.movement_type}</div>
                                            </div>
                                            <div className="cd-badge cd-badge-orange">{m.strength || 1}</div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'buildings' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Buildings', 'ساختمان‌ها')}</div>
                                {buildings.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🏗️</div>{t('No buildings yet', 'هنوز ساختمانی نیست')}</div>
                                ) : buildings.map((b, i) => {
                                    const info = BUILDING_INFO[b.kind] || { icon: '🏗️', en: b.kind, fa: b.kind }
                                    return (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">{info.icon}</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{isFa ? info.fa : info.en}</div>
                                                <div className="cd-row-desc">{t('Level', 'سطح')} {b.level || 1}</div>
                                            </div>
                                            <div className="cd-row-value">×{b.quantity || 1}</div>
                                        </div>
                                    )
                                })}
                            </div>
                            {isOwner && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Construct New', 'ساخت جدید')}</div>
                                    <div style={{ display: 'flex', gap: 8 }}>
                                        <select className="cd-select" style={{ flex: 1 }} value={buildType} onChange={e => setBuildType(e.target.value)}>
                                            {Object.entries(BUILDING_INFO).map(([k, v]) => (
                                                <option key={k} value={k}>{v.icon} {isFa ? v.fa : v.en} — {fmtMoney(v.cost)}</option>
                                            ))}
                                        </select>
                                        <button className="cd-btn cd-btn-primary" onClick={handleBuild}>{t('Build', 'ساخت')}</button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'military' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Military Units', 'واحدهای نظامی')}</div>
                                {units.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🎖️</div>{t('No units yet', 'هنوز واحدی نیست')}</div>
                                ) : units.map((u, i) => {
                                    const info = UNIT_INFO[u.unit_type] || { icon: '🎖️', en: u.unit_type, fa: u.unit_type }
                                    return (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">{info.icon}</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{isFa ? info.fa : info.en}</div>
                                                <div className="cd-row-desc">{t('Power', 'قدرت')} {u.power || 10} · {t('Upkeep', 'نگهداری')} {u.upkeep || 10}/t</div>
                                            </div>
                                            <div className="cd-row-value">×{u.quantity}</div>
                                        </div>
                                    )
                                })}
                            </div>
                            {isOwner && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Recruit Units', 'سربازگیری')}</div>
                                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                                        <select className="cd-select" style={{ flex: 1, minWidth: 140 }} value={recruitType} onChange={e => setRecruitType(e.target.value)}>
                                            {Object.entries(UNIT_INFO).map(([k, v]) => (
                                                <option key={k} value={k}>{v.icon} {isFa ? v.fa : v.en} — ${v.cost}</option>
                                            ))}
                                        </select>
                                        <input className="cd-input" style={{ width: 80 }} type="number" min={1} max={999} value={recruitQty} onChange={e => setRecruitQty(parseInt(e.target.value) || 1)} />
                                        <button className="cd-btn cd-btn-primary" onClick={handleRecruit}>{t('Recruit', 'سربازگیری')}</button>
                                    </div>
                                    <div style={{ marginTop: 6, fontSize: '0.7rem', color: '#718A99' }}>
                                        {t('Cost', 'هزینه')}: {fmtMoney((UNIT_INFO[recruitType]?.cost || 0) * recruitQty)}
                                    </div>
                                </div>
                            )}
                            {forces.length > 0 && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Deployed Forces', 'نیروهای مستقر')}</div>
                                    {forces.map((f, i) => (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">🎖️</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{f.name || f.force_type || t('Force', 'نیرو')}</div>
                                                <div className="cd-row-desc">{t('Strength', 'قدرت')}: {f.strength || 0}</div>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                            {isOwner && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Attack', 'حمله')}</div>
                                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                                        <input className="cd-input" style={{ flex: 1, minWidth: 120 }} placeholder={t('Target country ID', 'شناسه کشور هدف')} value={attackTarget} onChange={e => setAttackTarget(e.target.value)} />
                                        <select className="cd-select" style={{ width: 100 }} value={attackDomain} onChange={e => setAttackDomain(e.target.value)}>
                                            <option value="land">{t('Land', 'زمینی')}</option>
                                            <option value="sea">{t('Sea', 'دریایی')}</option>
                                            <option value="air">{t('Air', 'هوایی')}</option>
                                        </select>
                                        <button className="cd-btn cd-btn-danger" onClick={handleAttack}>{t('Attack', 'حمله')}</button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'infra' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Infrastructure', 'زیرساخت‌ها')}</div>
                                {infra.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🛤️</div>{t('No infrastructure yet', 'هنوز زیرساختی نیست')}</div>
                                ) : infra.map((inf, i) => {
                                    const info = INFRA_INFO[inf.kind] || { icon: '🛤️', en: inf.kind, fa: inf.kind }
                                    return (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">{info.icon}</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{isFa ? info.fa : info.en}</div>
                                                <div className="cd-row-desc">{t('Level', 'سطح')} {inf.level || 1}</div>
                                            </div>
                                            {isOwner && <button className="cd-btn" onClick={async () => { try { await api.upgradeInfra(id, inf.id); refresh() } catch (e) { alert(e.message) } }}>{t('Upgrade', 'ارتقاء')}</button>}
                                        </div>
                                    )
                                })}
                            </div>
                            {isOwner && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Build Infrastructure', 'ساخت زیرساخت')}</div>
                                    <div style={{ display: 'flex', gap: 8 }}>
                                        <select className="cd-select" style={{ flex: 1 }} value={buildInfraKind} onChange={e => setBuildInfraKind(e.target.value)}>
                                            {Object.entries(INFRA_INFO).map(([k, v]) => (
                                                <option key={k} value={k}>{v.icon} {isFa ? v.fa : v.en} — {fmtMoney(v.cost)}</option>
                                            ))}
                                        </select>
                                        <button className="cd-btn cd-btn-primary" onClick={handleBuildInfra}>{t('Build', 'ساخت')}</button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'diplomacy' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Diplomatic Relations', 'روابط دیپلماتیک')}</div>
                                {diplomacy.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🤝</div>{t('No relations yet', 'هنوز رابطه‌ای نیست')}</div>
                                ) : diplomacy.map((d, i) => {
                                    const targetId = d.target_country || d.source_country
                                    const targetName = d.target_name || d.source_name || `#${targetId}`
                                    const relationColors = { alliance: '#35D07F', trade: '#F4C95D', peace: '#22D3EE', neutral: '#718A99', rivalry: '#FF5364' }
                                    const color = relationColors[d.relation_type] || '#718A99'
                                    return (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">{d.relation_type === 'alliance' ? '🤝' : d.relation_type === 'rivalry' ? '⚔️' : d.relation_type === 'trade' ? '💰' : d.relation_type === 'peace' ? '🕊️' : '⚖️'}</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title" style={{ cursor: 'pointer', color }} onClick={() => navigate(`/countries/${targetId}`)}>{targetName}</div>
                                                <div className="cd-row-desc">{d.relation_type}</div>
                                            </div>
                                            <div className="cd-badge" style={{ background: `${color}18`, color, border: `1px solid ${color}35` }}>{d.status || 'active'}</div>
                                        </div>
                                    )
                                })}
                            </div>
                            {isOwner && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Alliances', 'اتحادها')}</div>
                                    <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                                        <input className="cd-input" style={{ flex: 1 }} placeholder={t('Alliance name', 'نام اتحاد')} value={allianceName} onChange={e => setAllianceName(e.target.value)} />
                                        <button className="cd-btn cd-btn-primary" onClick={handleCreateAlliance}>{t('Create', 'ایجاد')}</button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'equipment' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Inventory', 'انبار تجهیزات')}</div>
                                {inventory.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🎯</div>{t('No equipment in inventory', 'تجهیزاتی در انبار نیست')}</div>
                                ) : inventory.map((eq, i) => (
                                    <div key={i} className="cd-row">
                                        <div className="cd-row-icon">{eq.icon || '🎯'}</div>
                                        <div className="cd-row-body">
                                            <div className="cd-row-title">{eq.name}</div>
                                            <div className="cd-row-desc">{eq.category} · {t('Power', 'قدرت')}: {eq.power || 0}</div>
                                        </div>
                                        <div className="cd-row-value">×{eq.quantity || 0}</div>
                                    </div>
                                ))}
                            </div>
                            {isOwner && equipCatalog.length > 0 && (
                                <div className="cd-section">
                                    <div className="cd-section-title">{t('Marketplace', 'بازار تجهیزات')}</div>
                                    {equipCatalog.map((eq, i) => (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">{eq.icon || '🎯'}</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{eq.name}</div>
                                                <div className="cd-row-desc">{eq.category} · {t('Power', 'قدرت')}: {eq.power || 0}</div>
                                            </div>
                                            <div className="cd-row-value">{fmtMoney(eq.price || 0)}</div>
                                            <button className="cd-btn cd-btn-blue" disabled={buying === eq.id} onClick={() => handleBuyEquipment(eq.id)}>{buying === eq.id ? '...' : t('Buy', 'خرید')}</button>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                    {tab === 'unrest' && (
                        <div>
                            <div className="cd-section">
                                <div className="cd-section-title">{t('Unrest Events', 'رویدادهای ناآرامی')}</div>
                                {unrest.length === 0 ? (
                                    <div className="cd-empty"><div className="cd-empty-icon">🔥</div>{t('No unrest — peaceful nation', 'بدون ناآرامی — ملت صلح‌آمیز')}</div>
                                ) : unrest.map((u, i) => {
                                    const severity = (u.severity || 1)
                                    const sevColor = severity >= 3 ? '#FF5364' : severity >= 2 ? '#FFB547' : '#F4C95D'
                                    return (
                                        <div key={i} className="cd-row">
                                            <div className="cd-row-icon">🔥</div>
                                            <div className="cd-row-body">
                                                <div className="cd-row-title">{u.name || u.type || t('Unrest', 'ناآرامی')}</div>
                                                <div className="cd-row-desc">{u.description || u.province || ''}</div>
                                            </div>
                                            <div className="cd-badge" style={{ background: `${sevColor}18`, color: sevColor, border: `1px solid ${sevColor}35` }}>{severity}</div>
                                            {isOwner && <button className="cd-btn cd-btn-danger" disabled={suppressing === u.id} onClick={() => handleSuppress(u.id)}>{suppressing === u.id ? '...' : t('Suppress', 'سرکوب')}</button>}
                                        </div>
                                    )
                                })}
                            </div>
                        </div>
                    )}
                </div>
                {/* Right Side */}
                <div className="cd-side">
                    <div style={{ textAlign: 'center', marginBottom: 16 }}>
                        <Flag name={country.name} size={64} />
                        <div style={{ fontFamily: "'Cinzel',serif", fontSize: '1.1rem', color: '#F4C95D', marginTop: 10, fontWeight: 700 }}>{country.name}</div>
                        <div style={{ fontSize: '0.7rem', color: '#718A99', marginTop: 4 }}>{GOVT_LABELS[country.government]?.[isFa ? 'fa' : 'en'] || country.government} · {country.ideology}</div>
                    </div>
                    <div style={{ marginBottom: 16 }}>
                        <div style={{ fontSize: '0.75rem', color: '#F4C95D', fontWeight: 600, marginBottom: 8 }}>{t('Nation Stats', 'آمار ملت')}</div>
                        {[
                            { label: t('Treasury', 'خزانه'), val: fmtMoney(country.treasury || 0), color: '#F4C95D' },
                            { label: t('GDP', 'تولید ناخالص'), val: fmtMoney(country.gdp || 0), color: '#35D07F' },
                            { label: t('Population', 'جمعیت'), val: fmtCompact(country.population || 0), color: '#3B82F6' },
                            { label: t('Military Power', 'قدرت نظامی'), val: fmtCompact(militaryPower), color: '#FF5364' },
                            { label: t('Tax Rate', 'نرخ مالیات'), val: `${country.tax_rate || 0}%`, color: '#22D3EE' },
                        ].map((s, i) => (
                            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid rgba(244,201,93,0.06)' }}>
                                <span style={{ fontSize: '0.72rem', color: '#718A99' }}>{s.label}</span>
                                <span style={{ fontFamily: "'Orbitron',monospace", fontSize: '0.75rem', color: s.color, fontWeight: 600 }}>{s.val}</span>
                            </div>
                        ))}
                    </div>
                    {isOwner && (
                        <div>
                            <div style={{ fontSize: '0.75rem', color: '#F4C95D', fontWeight: 600, marginBottom: 8 }}>{t('Tax Control', 'کنترل مالیات')}</div>
                            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                                <input className="cd-input" type="range" min={0} max={50} value={taxRate} onChange={e => setTaxRate(parseInt(e.target.value))} style={{ flex: 1 }} />
                                <span style={{ fontFamily: "'Orbitron',monospace", fontSize: '0.8rem', color: '#F4C95D', minWidth: 36, textAlign: 'right' }}>{taxRate}%</span>
                                <button className="cd-btn" onClick={handleSetTax}>{t('Set', 'اعمال')}</button>
                            </div>
                        </div>
                    )}
                    <div style={{ marginTop: 20 }}>
                        <div style={{ fontSize: '0.75rem', color: '#F4C95D', fontWeight: 600, marginBottom: 8 }}>{t('Quick Actions', 'عملیات سریع')}</div>
                        {isOwner && (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                                <button className="cd-btn cd-btn-primary" onClick={() => navigate('/military')}>{t('Military Command', 'فرماندهی نظامی')}</button>
                                <button className="cd-btn cd-btn-blue" onClick={() => navigate('/economy')}>{t('Economy', 'اقتصاد')}</button>
                                <button className="cd-btn" onClick={() => navigate('/diplomacy')}>{t('Diplomacy', 'دیپلماسی')}</button>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}
