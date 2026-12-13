import { useState, useEffect } from 'react'
import { api } from '../api/client'

const FLAG_MAP = {
    'Ottoman Empire': '🏰', 'British Empire': '🇬🇧', 'France': '🇫🇷', 'Germany': '🇩🇪',
    'Russia': '🇷🇺', 'USSR': '☭', 'Austria-Hungary': '🏰', 'Italy': '🇮🇹',
    'USA': '🇺🇸', 'Japan': '🇯🇵', 'Serbia': '🇷🇸', 'Nazi Germany': '🏴',
    'United Kingdom': '🇬🇧', 'China': '🇨🇳', 'Poland': '🇵🇱', 'Turkey': '🇹🇷',
    'West Germany': '🇩🇪', 'India': '🇮🇳', 'Brazil': '🇧🇷', 'UK': '🇬🇧',
    'Iran': '🇮🇷', 'Iraq': '🇮🇶', 'Syria': '🇸🇾', 'Egypt': '🇪🇬',
    'Saudi Arabia': '🇸🇦', 'Israel': '🇮🇱', 'Pakistan': '🇵🇰', 'Afghanistan': '🇦🇫',
    'South Korea': '🇰🇷', 'North Korea': '🇰🇵', 'Vietnam': '🇻🇳', 'Thailand': '🇹🇭',
}

const RELATION_TYPES = {
    peace: { icon: '🕊️', color: '#42c9b0', en: 'Peace', fa: 'صلح' },
    trade: { icon: '💱', color: '#f0d060', en: 'Trade', fa: 'تجارت' },
    alliance: { icon: '🤝', color: '#a06cd5', en: 'Alliance', fa: 'اتحاد' },
    war: { icon: '⚔️', color: '#e85c5c', en: 'War', fa: 'جنگ' },
    neutral: { icon: '🤝', color: '#8888aa', en: 'Neutral', fa: 'خنثی' },
    non_aggression: { icon: '🛡️', color: '#5bb8d4', en: 'Non-Aggression', fa: 'عدم تجاوز' },
}

const LETTER_TYPES = {
    declaration: { icon: '📜', color: '#c9a84c', en: 'Official Declaration', fa: 'بیانیه رسمی' },
    alliance_request: { icon: '🤝', color: '#a06cd5', en: 'Alliance Request', fa: 'درخواست اتحاد' },
    negotiation: { icon: '💬', color: '#5bb8d4', en: 'Negotiation', fa: 'مذاکره' },
    peace_offer: { icon: '🕊️', color: '#42c9b0', en: 'Peace Offer', fa: 'پیشنهاد صلح' },
    ultimatum: { icon: '⚠️', color: '#e85c5c', en: 'Ultimatum', fa: 'اولتیماتوم' },
    message: { icon: '📩', color: '#8888aa', en: 'Message', fa: 'پیام' },
}

export default function DiplomacyPanel({ country, isOwner, allWorldCountries, i18n }) {
    const isFa = i18n.language === 'fa'
    const [relations, setRelations] = useState([])
    const [letters, setLetters] = useState([])
    const [showNewProposal, setShowNewProposal] = useState(false)
    const [showLetterForm, setShowLetterForm] = useState(false)
    const [proposalForm, setProposalForm] = useState({
        target_country_id: '',
        relation_type: 'peace',
        message: '',
    })
    const [letterForm, setLetterForm] = useState({
        letter_type: 'declaration',
        subject: '',
        body: '',
        location: '',
        recipient_id: '',
        is_public: true,
    })
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        loadRelations()
        loadLetters()
    }, [country.id])

    const loadRelations = async () => {
        try {
            const data = await api.getDiplomaticRelations(country.id)
            setRelations(Array.isArray(data) ? data : [])
        } catch {}
        setLoading(false)
    }

    const loadLetters = async () => {
        try {
            if (country.world_id) {
                const data = await api.getLetters(country.world_id)
                setLetters(Array.isArray(data) ? data : [])
            }
        } catch {}
    }

    const handleSendLetter = async () => {
        if (!letterForm.subject || !letterForm.body) {
            alert(isFa ? 'موضوع و متن الزامی است' : 'Subject and body are required')
            return
        }
        try {
            await api.sendLetter(country.id, {
                ...letterForm,
                recipient_id: letterForm.recipient_id || null,
            })
            setLetterForm({ letter_type: 'declaration', subject: '', body: '', location: '', recipient_id: '', is_public: true })
            setShowLetterForm(false)
            loadLetters()
        } catch (err) { alert(err.message) }
    }

    const handlePropose = async () => {
        if (!proposalForm.target_country_id) return
        try {
            await api.proposeRelation(country.id, proposalForm.target_country_id, proposalForm.relation_type)
            setShowNewProposal(false)
            setProposalForm({ target_country_id: '', relation_type: 'peace', message: '' })
            loadRelations()
        } catch (err) { alert(err.message) }
    }

    const handleRespond = async (relationId, accept) => {
        const action = accept ? (isFa ? 'قبول' : 'Accept') : (isFa ? 'رد' : 'Reject')
        if (!confirm(isFa ? `آیا مطمئن هستید؟` : `Are you sure you want to ${action}?`)) return
        try {
            await api.respondRelation(country.id, relationId, accept)
            loadRelations()
        } catch (err) { alert(err.message) }
    }

    const handleRemove = async (relationId) => {
        if (!confirm(isFa ? 'آیا مطمئن هستید؟' : 'Are you sure?')) return
        try {
            await api.removeRelation(country.id, relationId)
            loadRelations()
        } catch (err) { alert(err.message) }
    }

    const pendingRelations = relations.filter(r => r.status === 'pending')
    const activeRelations = relations.filter(r => r.status === 'active')
    const otherCountries = allWorldCountries.filter(c => c.id !== country.id)

    return (
        <div>
            <style>{`
                @keyframes dipFadeIn { from{opacity:0;transform:translateY(20px)} to{opacity:1;transform:translateY(0)} }
                @keyframes dipShimmer { 0%{background-position:-200% center} 100%{background-position:200% center} }
                .dip-shimmer {
                    background: linear-gradient(90deg, #c9a84c 0%, #f5e6a3 25%, #c9a84c 50%, #f5e6a3 75%, #c9a84c 100%);
                    background-size: 200% auto;
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                    background-clip: text; animation: dipShimmer 4s linear infinite;
                }
                .dip-card {
                    background: rgba(8,8,20,0.45);
                    backdrop-filter: blur(15px);
                    -webkit-backdrop-filter: blur(15px);
                    border: 1px solid rgba(201,168,76,0.06);
                    border-radius: 14px;
                    padding: 1.2rem;
                    transition: all 0.4s;
                    position: relative;
                    overflow: hidden;
                }
                .dip-card::before {
                    content: '';
                    position: absolute;
                    top: 0; left: 0; right: 0; height: 2px;
                    background: linear-gradient(90deg, transparent, rgba(201,168,76,0.2), transparent);
                    opacity: 0; transition: opacity 0.4s;
                }
                .dip-card:hover::before { opacity: 1; }
                .dip-card:hover { transform: translateY(-3px); border-color: rgba(201,168,76,0.15); }
                .dip-btn-accept {
                    padding: 0.4rem 1rem; border-radius: 8px; border: 1px solid rgba(66,201,176,0.3);
                    background: rgba(66,201,176,0.1); color: #42c9b0; cursor: pointer;
                    font-size: 0.75rem; font-weight: 700; transition: all 0.3s;
                }
                .dip-btn-accept:hover { background: rgba(66,201,176,0.2); border-color: #42c9b0; }
                .dip-btn-reject {
                    padding: 0.4rem 1rem; border-radius: 8px; border: 1px solid rgba(232,92,92,0.3);
                    background: rgba(232,92,92,0.1); color: #e85c5c; cursor: pointer;
                    font-size: 0.75rem; font-weight: 700; transition: all 0.3s;
                }
                .dip-btn-reject:hover { background: rgba(232,92,92,0.2); border-color: #e85c5c; }
                .dip-btn-remove {
                    padding: 0.4rem 1rem; border-radius: 8px; border: 1px solid rgba(100,100,120,0.3);
                    background: rgba(100,100,120,0.1); color: #6a6a90; cursor: pointer;
                    font-size: 0.75rem; font-weight: 700; transition: all 0.3s;
                }
                .dip-btn-remove:hover { background: rgba(100,100,120,0.2); border-color: #6a6a90; }
                .dip-country-select {
                    padding: 0.7rem 1rem; background: rgba(8,8,20,0.5); border: 1px solid rgba(201,168,76,0.1);
                    border-radius: 10px; color: #e8e8f0; font-size: 0.9rem; width: 100%;
                    transition: all 0.3s;
                }
                .dip-country-select:focus { outline: none; border-color: rgba(201,168,76,0.4); }
                .dip-country-select option { background: #0a0c14; color: #e8e8f0; }
            `}</style>

            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h2 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1.3rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.4rem' }}>📜</span>
                    <span className="dip-shimmer">{isFa ? 'دیپلماسی' : 'Diplomacy'}</span>
                </h2>
                {isOwner && (
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <button onClick={() => { setShowNewProposal(false); setShowLetterForm(!showLetterForm) }} style={{
                            padding: '0.5rem 1.2rem', borderRadius: '10px', border: '1px solid rgba(160,108,213,0.3)',
                            background: showLetterForm ? 'rgba(232,92,92,0.1)' : 'rgba(160,108,213,0.1)',
                            color: showLetterForm ? '#e85c5c' : '#a06cd5', cursor: 'pointer',
                            fontSize: '0.8rem', fontWeight: 700, transition: 'all 0.3s',
                        }}>
                            {showLetterForm ? (isFa ? 'لغو' : 'Cancel') : (isFa ? '📜 صدور بیانیه' : '📜 Issue Declaration')}
                        </button>
                        <button onClick={() => { setShowLetterForm(false); setShowNewProposal(!showNewProposal) }} style={{
                            padding: '0.5rem 1.2rem', borderRadius: '10px', border: '1px solid rgba(201,168,76,0.3)',
                            background: showNewProposal ? 'rgba(232,92,92,0.1)' : 'rgba(201,168,76,0.1)',
                            color: showNewProposal ? '#e85c5c' : '#c9a84c', cursor: 'pointer',
                            fontSize: '0.8rem', fontWeight: 700, transition: 'all 0.3s',
                        }}>
                            {showNewProposal ? (isFa ? 'لغو' : 'Cancel') : (isFa ? '+ پیشنهاد جدید' : '+ New Proposal')}
                        </button>
                    </div>
                )}
            </div>

            {/* Letter/Declaration Form */}
            {showLetterForm && isOwner && (
                <div style={{
                    padding: '1.5rem', marginBottom: '1.5rem',
                    background: 'rgba(8,8,20,0.5)', backdropFilter: 'blur(15px)',
                    border: '1px solid rgba(160,108,213,0.2)', borderRadius: '16px',
                    animation: 'dipFadeIn 0.3s ease',
                }}>
                    <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1rem', fontWeight: 800, marginBottom: '1rem', color: '#a06cd5' }}>
                        {isFa ? '📜 صدور بیانیه رسمی' : '📜 Issue Official Declaration'}
                    </h3>

                    {/* Letter Type */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'نوع بیانیه' : 'Declaration Type'}
                        </label>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem' }}>
                            {Object.entries(LETTER_TYPES).map(([key, info]) => (
                                <button key={key} onClick={() => setLetterForm({ ...letterForm, letter_type: key })} style={{
                                    padding: '0.6rem', borderRadius: '8px', border: `1px solid ${letterForm.letter_type === key ? info.color + '50' : 'rgba(201,168,76,0.06)'}`,
                                    background: letterForm.letter_type === key ? info.color + '15' : 'rgba(8,8,20,0.3)',
                                    color: letterForm.letter_type === key ? info.color : '#6a6a90',
                                    cursor: 'pointer', transition: 'all 0.3s',
                                    display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.2rem',
                                }}>
                                    <span style={{ fontSize: '1rem' }}>{info.icon}</span>
                                    <span style={{ fontSize: '0.6rem', fontWeight: 600 }}>{isFa ? info.fa : info.en}</span>
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Subject */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'موضوع' : 'Subject'}
                        </label>
                        <input type="text" value={letterForm.subject} onChange={e => setLetterForm({ ...letterForm, subject: e.target.value })}
                            placeholder={isFa ? 'موضوع بیانیه...' : 'Declaration subject...'}
                            style={{
                                width: '100%', padding: '0.7rem 1rem', background: 'rgba(8,8,20,0.5)',
                                border: '1px solid rgba(201,168,76,0.1)', borderRadius: '10px',
                                color: '#e8e8f0', fontSize: '0.85rem',
                            }} />
                    </div>

                    {/* Recipient */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'خطاب به (اختیاری)' : 'Recipient (optional)'}
                        </label>
                        <select className="dip-country-select" value={letterForm.recipient_id}
                            onChange={e => setLetterForm({ ...letterForm, recipient_id: e.target.value })}>
                            <option value="">{isFa ? '— همه کشورها (عمومی) —' : '— All Countries (Public) —'}</option>
                            {otherCountries.map(c => (
                                <option key={c.id} value={c.id}>{FLAG_MAP[c.name] || '🏴'} {c.name}</option>
                            ))}
                        </select>
                    </div>

                    {/* Location */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'مکان انتشار' : 'Publication Location'}
                        </label>
                        <input type="text" value={letterForm.location} onChange={e => setLetterForm({ ...letterForm, location: e.target.value })}
                            placeholder={isFa ? 'نام شهر یا مقر...' : 'City or headquarters name...'}
                            style={{
                                width: '100%', padding: '0.7rem 1rem', background: 'rgba(8,8,20,0.5)',
                                border: '1px solid rgba(201,168,76,0.1)', borderRadius: '10px',
                                color: '#e8e8f0', fontSize: '0.85rem',
                            }} />
                    </div>

                    {/* Body */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'متن بیانیه' : 'Declaration Text'}
                        </label>
                        <textarea value={letterForm.body} onChange={e => setLetterForm({ ...letterForm, body: e.target.value })}
                            placeholder={isFa ? 'متن بیانیه رسمی خود را بنویسید...' : 'Write your official declaration...'}
                            style={{
                                width: '100%', minHeight: '100px', padding: '0.75rem',
                                background: 'rgba(8,8,20,0.5)', border: '1px solid rgba(201,168,76,0.1)',
                                borderRadius: '10px', color: '#e8e8f0', fontSize: '0.85rem',
                                resize: 'vertical', fontFamily: 'inherit',
                            }} rows={4} />
                    </div>

                    <button onClick={handleSendLetter} style={{
                        padding: '0.6rem 1.5rem', borderRadius: '10px', border: 'none',
                        background: 'linear-gradient(135deg, #8b6914, #c9a84c, #f0d060)',
                        color: '#000', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 700,
                    }}>
                        📜 {isFa ? 'صدور بیانیه' : 'Issue Declaration'}
                    </button>
                </div>
            )}

            {/* New Proposal Form */}
            {showNewProposal && isOwner && (
                <div style={{
                    padding: '1.5rem', marginBottom: '1.5rem',
                    background: 'rgba(8,8,20,0.5)', backdropFilter: 'blur(15px)',
                    border: '1px solid rgba(201,168,76,0.2)', borderRadius: '16px',
                    animation: 'dipFadeIn 0.3s ease',
                }}>
                    <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1rem', fontWeight: 800, marginBottom: '1rem', color: '#c9a84c' }}>
                        {isFa ? '🤝 پیشنهاد دیپلماتیک جدید' : '🤝 New Diplomatic Proposal'}
                    </h3>

                    {/* Target Country */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'کشور هدف' : 'Target Country'}
                        </label>
                        <select
                            className="dip-country-select"
                            value={proposalForm.target_country_id}
                            onChange={e => setProposalForm({ ...proposalForm, target_country_id: e.target.value })}
                        >
                            <option value="">{isFa ? '— انتخاب کشور —' : '— Select Country —'}</option>
                            {otherCountries.map(c => (
                                <option key={c.id} value={c.id}>{FLAG_MAP[c.name] || '🏴'} {c.name}</option>
                            ))}
                        </select>
                    </div>

                    {/* Relation Type */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'نوع رابطه' : 'Relation Type'}
                        </label>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem' }}>
                            {Object.entries(RELATION_TYPES).map(([key, info]) => (
                                <button key={key} onClick={() => setProposalForm({ ...proposalForm, relation_type: key })} style={{
                                    padding: '0.7rem', borderRadius: '10px', border: `1px solid ${proposalForm.relation_type === key ? info.color + '50' : 'rgba(201,168,76,0.06)'}`,
                                    background: proposalForm.relation_type === key ? info.color + '15' : 'rgba(8,8,20,0.3)',
                                    color: proposalForm.relation_type === key ? info.color : '#6a6a90',
                                    cursor: 'pointer', transition: 'all 0.3s',
                                    display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.3rem',
                                }}>
                                    <span style={{ fontSize: '1.2rem' }}>{info.icon}</span>
                                    <span style={{ fontSize: '0.65rem', fontWeight: 600 }}>{isFa ? info.fa : info.en}</span>
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Message */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', fontSize: '0.75rem', color: '#6a6a90', marginBottom: '0.4rem', fontWeight: 600 }}>
                            {isFa ? 'پیام' : 'Message'}
                        </label>
                        <textarea
                            value={proposalForm.message}
                            onChange={e => setProposalForm({ ...proposalForm, message: e.target.value })}
                            placeholder={isFa ? 'پیام دیپلماتیک خود را بنویسید...' : 'Write your diplomatic message...'}
                            style={{
                                width: '100%', minHeight: '80px', padding: '0.75rem',
                                background: 'rgba(8,8,20,0.5)', border: '1px solid rgba(201,168,76,0.1)',
                                borderRadius: '10px', color: '#e8e8f0', fontSize: '0.85rem',
                                resize: 'vertical', fontFamily: 'inherit',
                            }}
                        />
                    </div>

                    {/* Send Button */}
                    <button onClick={handlePropose} disabled={!proposalForm.target_country_id} style={{
                        padding: '0.6rem 1.5rem', borderRadius: '10px', border: 'none',
                        background: proposalForm.target_country_id ? 'linear-gradient(135deg, #8b6914, #c9a84c, #f0d060)' : 'rgba(100,100,120,0.2)',
                        color: proposalForm.target_country_id ? '#000' : '#666',
                        cursor: proposalForm.target_country_id ? 'pointer' : 'not-allowed',
                        fontSize: '0.85rem', fontWeight: 700, transition: 'all 0.3s',
                    }}>
                        {isFa ? 'ارسال پیشنهاد' : 'Send Proposal'}
                    </button>
                </div>
            )}

            {/* Pending Requests */}
            {pendingRelations.length > 0 && (
                <div style={{ marginBottom: '2rem' }}>
                    <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1rem', fontWeight: 800, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span style={{ fontSize: '1.1rem' }}>📬</span>
                        <span className="dip-shimmer">{isFa ? 'درخواست‌های دریافتی' : 'Incoming Requests'} ({pendingRelations.length})</span>
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                        {pendingRelations.map((r, i) => {
                            const isTarget = r.target_id === country.id
                            const otherCountry = isTarget
                                ? allWorldCountries.find(c => c.id === r.source_id)
                                : allWorldCountries.find(c => c.id === r.target_id)
                            const relType = RELATION_TYPES[r.relation_type] || RELATION_TYPES.neutral

                            return (
                                <div key={r.id} className="dip-card" style={{ animation: `dipFadeIn 0.3s ease ${i * 0.1}s both` }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.8rem' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                                            <div style={{
                                                width: '44px', height: '44px', borderRadius: '12px',
                                                background: `${relType.color}15`, border: `1px solid ${relType.color}30`,
                                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                fontSize: '1.3rem',
                                            }}>{relType.icon}</div>
                                            <div>
                                                <div style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '0.9rem', fontWeight: 700, color: '#e8e8f0' }}>
                                                    {isTarget
                                                        ? (isFa ? `${otherCountry?.name || 'ناشناخته'} پیشنهاد داد` : `${otherCountry?.name || 'Unknown'} proposed`)
                                                        : (isFa ? `پیشنهاد به ${otherCountry?.name || 'ناشناخته'}` : `Proposal to ${otherCountry?.name || 'Unknown'}`)
                                                    }
                                                </div>
                                                <div style={{ fontSize: '0.7rem', color: relType.color, fontWeight: 600 }}>
                                                    {isFa ? relType.fa : relType.en}
                                                </div>
                                            </div>
                                        </div>
                                        <div style={{ display: 'flex', gap: '0.4rem' }}>
                                            {isTarget && (
                                                <>
                                                    <button className="dip-btn-accept" onClick={() => handleRespond(r.id, true)}>
                                                        {isFa ? '✓ قبول' : '✓ Accept'}
                                                    </button>
                                                    <button className="dip-btn-reject" onClick={() => handleRespond(r.id, false)}>
                                                        {isFa ? '✗ رد' : '✗ Reject'}
                                                    </button>
                                                </>
                                            )}
                                            {!isTarget && (
                                                <button className="dip-btn-remove" onClick={() => handleRemove(r.id)}>
                                                    {isFa ? 'لغو' : 'Cancel'}
                                                </button>
                                            )}
                                        </div>
                                    </div>
                                    {r.message && (
                                        <div style={{ padding: '0.7rem', background: 'rgba(0,0,0,0.2)', borderRadius: '8px', fontSize: '0.8rem', color: '#7878a0' }}>
                                            💬 {r.message}
                                        </div>
                                    )}
                                </div>
                            )
                        })}
                    </div>
                </div>
            )}

            {/* Active Relations */}
            <div>
                <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1rem', fontWeight: 800, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.1rem' }}>🌐</span>
                    <span className="dip-shimmer">{isFa ? 'روابط فعال' : 'Active Relations'} ({activeRelations.length})</span>
                </h3>
                {activeRelations.length === 0 ? (
                    <div style={{ padding: '3rem', textAlign: 'center', color: '#4a4a6a', fontSize: '0.85rem', background: 'rgba(8,8,20,0.3)', borderRadius: '16px', border: '1px dashed rgba(201,168,76,0.1)' }}>
                        {isFa ? 'هنوز رابطه‌ای برقرار نشده' : 'No active relations yet'}
                    </div>
                ) : (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '0.8rem' }}>
                        {activeRelations.map((r, i) => {
                            const isTarget = r.target_id === country.id
                            const otherCountry = isTarget
                                ? allWorldCountries.find(c => c.id === r.source_id)
                                : allWorldCountries.find(c => c.id === r.target_id)
                            const relType = RELATION_TYPES[r.relation_type] || RELATION_TYPES.neutral

                            return (
                                <div key={r.id} className="dip-card" style={{ animation: `dipFadeIn 0.3s ease ${i * 0.1}s both` }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem' }}>
                                            <div style={{
                                                width: '48px', height: '48px', borderRadius: '14px',
                                                background: `${relType.color}10`, border: `1px solid ${relType.color}25`,
                                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                fontSize: '1.5rem',
                                            }}>{relType.icon}</div>
                                            <div>
                                                <div style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '0.95rem', fontWeight: 700, color: '#e8e8f0' }}>
                                                    {otherCountry?.name || 'ناشناخته'}
                                                </div>
                                                <div style={{ fontSize: '0.7rem', color: relType.color, fontWeight: 600 }}>
                                                    {isFa ? relType.fa : relType.en}
                                                </div>
                                            </div>
                                        </div>
                                        {isOwner && (
                                            <button className="dip-btn-remove" onClick={() => handleRemove(r.id)}>
                                                {isFa ? 'قطع رابطه' : 'Sever'}
                                            </button>
                                        )}
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                )}
            </div>

            {/* Letters/Declarations List */}
            <div style={{ marginTop: '2rem' }}>
                <h3 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1rem', fontWeight: 800, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.1rem' }}>📜</span>
                    <span className="dip-shimmer">{isFa ? 'بیانیه‌ها و نامه‌ها' : 'Declarations & Letters'} ({letters.length})</span>
                </h3>
                {letters.length === 0 ? (
                    <div style={{ padding: '3rem', textAlign: 'center', color: '#4a4a6a', fontSize: '0.85rem', background: 'rgba(8,8,20,0.3)', borderRadius: '16px', border: '1px dashed rgba(160,108,213,0.1)' }}>
                        {isFa ? 'هنوز بیانیه‌ای صادر نشده' : 'No declarations issued yet'}
                    </div>
                ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                        {letters.slice(0, 20).map((l, i) => {
                            const letterType = LETTER_TYPES[l.letter_type] || LETTER_TYPES.message
                            return (
                                <div key={l.id} className="dip-card" style={{ animation: `dipFadeIn 0.3s ease ${i * 0.05}s both` }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.8rem' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                                            <div style={{
                                                width: '36px', height: '36px', borderRadius: '10px',
                                                background: `${letterType.color}15`, border: `1px solid ${letterType.color}25`,
                                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                fontSize: '1.1rem',
                                            }}>{letterType.icon}</div>
                                            <div>
                                                <div style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '0.9rem', fontWeight: 700, color: '#e8e8f0' }}>
                                                    {l.subject}
                                                </div>
                                                <div style={{ fontSize: '0.65rem', color: letterType.color, fontWeight: 600 }}>
                                                    {isFa ? letterType.fa : letterType.en}
                                                </div>
                                            </div>
                                        </div>
                                        <span style={{ fontSize: '0.65rem', color: '#4a4a6a' }}>
                                            {new Date(l.created_at).toLocaleDateString(isFa ? 'fa-IR' : 'en-US')}
                                        </span>
                                    </div>
                                    <div style={{ padding: '0.7rem', background: 'rgba(0,0,0,0.2)', borderRadius: '8px', fontSize: '0.8rem', color: '#7878a0', lineHeight: 1.7, marginBottom: '0.6rem' }}>
                                        {l.body?.substring(0, 200)}{l.body?.length > 200 ? '...' : ''}
                                    </div>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.7rem', color: '#5a5a80' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                                            <span>{FLAG_MAP[l.sender_name] || '🏴'}</span>
                                            <span style={{ fontWeight: 600, color: '#c9a84c' }}>{l.sender_name}</span>
                                        </div>
                                        <div>
                                            {l.location && <span>📍 {l.location} | </span>}
                                            {l.recipient_name ? `→ ${l.recipient_name}` : (isFa ? '→ همه' : '→ Public')}
                                        </div>
                                    </div>
                                </div>
                            )
                        })}
                    </div>
                )}
            </div>
        </div>
    )
}
