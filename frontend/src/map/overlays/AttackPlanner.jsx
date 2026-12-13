// Nationcraft Attack Planning System — map-first attack
import { useState, useEffect, useCallback } from 'react'
import { api } from '../../api/client'
import { fmtCompact, fmtMoney } from '../../utils/format'

export default function AttackPlanner({
  country,
  countriesGeo,
  onClose,
  onConfirmAttack,
  isFa
}) {
  const [step, setStep] = useState('select') // select → preview → executing
  const [targetCountry, setTargetCountry] = useState(null)
  const [attackPlan, setAttackPlan] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [domain, setDomain] = useState('land')

  // Fetch all countries for selection
  const [allCountries, setAllCountries] = useState([])
  useEffect(() => {
    api.getCountries().then(c => {
      setAllCountries(Array.isArray(c) ? c : c?.items || [])
    }).catch(() => {})
  }, [])

  // Filter out own country
  const enemies = allCountries.filter(c => c.id !== country?.id)

  const selectTarget = async (target) => {
    setTargetCountry(target)
    setStep('preview')
    setLoading(true)
    setError(null)
    try {
      const plan = await api.getWarOverview(country.id)
      setAttackPlan(plan)
    } catch (err) {
      setError(err.message || 'Failed to load attack plan')
    } finally {
      setLoading(false)
    }
  }

  const confirmAttack = async () => {
    if (!targetCountry) return
    setStep('executing')
    setLoading(true)
    setError(null)
    try {
      await api.attack(country.id, targetCountry.id, domain)
      if (onConfirmAttack) onConfirmAttack(targetCountry, domain)
      onClose()
    } catch (err) {
      setError(err.message || 'Attack failed')
      setStep('preview')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      position: 'absolute',
      inset: 0,
      zIndex: 200,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'rgba(5, 10, 18, 0.85)',
      backdropFilter: 'blur(8px)',
    }}>
      <style>{`
        .ap-card{background:rgba(10,20,34,0.95);border:1px solid rgba(255,83,100,0.25);border-radius:16px;padding:28px 32px;max-width:520px;width:100%;font-family:'Inter',sans-serif;color:#F4F8FB}
        .ap-title{font-family:'Cinzel',serif;font-size:18px;color:#FF5364;letter-spacing:0.15em;text-transform:uppercase;margin-bottom:4px}
        .ap-sub{font-size:12px;color:#718A99;margin-bottom:20px}
        .ap-target{display:flex;align-items:center;gap:12px;padding:12px;background:rgba(31,88,112,0.15);border-radius:10px;margin-bottom:12px;cursor:pointer;border:1px solid rgba(42,90,112,0.2);transition:all 0.2s}
        .ap-target:hover{border-color:rgba(255,83,100,0.4);background:rgba(255,83,100,0.05)}
        .ap-target.selected{border-color:#FF5364;background:rgba(255,83,100,0.1)}
        .ap-t-name{font-size:14px;font-weight:600;color:#F4F8FB}
        .ap-t-power{font-size:12px;color:#AFC4D0}
        .ap-domain{display:flex;gap:8px;margin-bottom:16px}
        .ap-dom-btn{flex:1;padding:10px;border:1px solid rgba(42,90,112,0.3);border-radius:8px;background:rgba(5,10,18,0.6);color:#AFC4D0;font-size:12px;cursor:pointer;text-align:center;transition:all 0.2s}
        .ap-dom-btn:hover{border-color:rgba(255,83,100,0.3)}
        .ap-dom-btn.active{border-color:#FF5364;background:rgba(255,83,100,0.1);color:#FF5364}
        .ap-stat{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(42,90,112,0.15);font-size:12px}
        .ap-stat-label{color:#718A99}
        .ap-stat-val{color:#F4F8FB;font-family:'Orbitron',sans-serif;font-size:12px}
        .ap-btn{width:100%;padding:12px;border:none;border-radius:10px;font-family:'Cinzel',serif;font-size:13px;letter-spacing:0.1em;cursor:pointer;transition:all 0.2s}
        .ap-btn-primary{background:linear-gradient(135deg,#FF5364,#FF2D44);color:#fff}
        .ap-btn-primary:hover{filter:brightness(1.1)}
        .ap-btn-cancel{background:rgba(31,88,112,0.2);color:#AFC4D0;border:1px solid rgba(42,90,112,0.3)}
      `}</style>

      <div className="ap-card">
        {step === 'select' && (
          <>
            <div className="ap-title">🗡️ {isFa ? 'برنامه حمله' : 'ATTACK PLANNING'}</div>
            <div className="ap-sub">{isFa ? 'هدف حمله را انتخاب کنید' : 'Select your target'}</div>

            <div style={{ maxHeight: 280, overflowY: 'auto', marginBottom: 16 }}>
              {enemies.length === 0 ? (
                <div style={{ textAlign: 'center', color: '#718A99', padding: 20 }}>
                  {isFa ? 'هدفی موجود نیست' : 'No targets available'}
                </div>
              ) : (
                enemies.map(c => (
                  <div
                    key={c.id}
                    className={`ap-target ${targetCountry?.id === c.id ? 'selected' : ''}`}
                    onClick={() => selectTarget(c)}
                  >
                    <span style={{ fontSize: 20 }}>🏴</span>
                    <div style={{ flex: 1 }}>
                      <div className="ap-t-name">{c.name}</div>
                      <div className="ap-t-power">
                        Power: {fmtCompact(c.military_power || 0)} · Pop: {fmtCompact(c.population || 0)}
                      </div>
                    </div>
                    <span style={{ fontSize: 18, color: '#FF5364' }}>→</span>
                  </div>
                ))
              )}
            </div>

            <button className="ap-btn ap-btn-cancel" onClick={onClose}>
              {isFa ? 'لغو' : 'CANCEL'}
            </button>
          </>
        )}

        {step === 'preview' && (
          <>
            <div className="ap-title">⚔️ {isFa ? 'پیش‌نمایش حATTLE' : 'BATTLE PREVIEW'}</div>
            <div className="ap-sub">
              {isFa ? `حمله به ${targetCountry?.name}` : `Attacking ${targetCountry?.name}`}
            </div>

            {loading ? (
              <div style={{ textAlign: 'center', padding: 30, color: '#718A99' }}>
                <div style={{ fontSize: 24, marginBottom: 8, animation: 'ncPulse 2s infinite' }}>⚔️</div>
                Preparing battle plan...
              </div>
            ) : error ? (
              <div style={{ textAlign: 'center', padding: 20, color: '#FF5364' }}>{error}</div>
            ) : (
              <>
                <div className="ap-domain">
                  {['land', 'air', 'naval'].map(d => (
                    <button
                      key={d}
                      className={`ap-dom-btn ${domain === d ? 'active' : ''}`}
                      onClick={() => setDomain(d)}
                    >
                      {d === 'land' ? '🎖️ Land' : d === 'air' ? '✈️ Air' : '⚓ Naval'}
                    </button>
                  ))}
                </div>

                <div style={{ background: 'rgba(31,88,112,0.1)', borderRadius: 10, padding: 14, marginBottom: 16 }}>
                  <div className="ap-stat">
                    <span className="ap-stat-label">Your Power</span>
                    <span className="ap-stat-val" style={{ color: '#22D3EE' }}>
                      {fmtCompact(country?.military_power || 0)}
                    </span>
                  </div>
                  <div className="ap-stat">
                    <span className="ap-stat-label">Enemy Power</span>
                    <span className="ap-stat-val" style={{ color: '#FF5364' }}>
                      {fmtCompact(targetCountry?.military_power || 0)}
                    </span>
                  </div>
                  <div className="ap-stat">
                    <span className="ap-stat-label">Domain</span>
                    <span className="ap-stat-val" style={{ color: '#FFB547' }}>{domain.toUpperCase()}</span>
                  </div>
                  <div className="ap-stat" style={{ borderBottom: 'none' }}>
                    <span className="ap-stat-label">Est. Outcome</span>
                    <span className="ap-stat-val" style={{
                      color: (country?.military_power || 0) > (targetCountry?.military_power || 0) ? '#35D07F' : '#FF5364'
                    }}>
                      {(country?.military_power || 0) > (targetCountry?.military_power || 0) ? 'ADVANTAGE' : 'DISADVANTAGE'}
                    </span>
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 10 }}>
                  <button className="ap-btn ap-btn-cancel" onClick={() => setStep('select')} style={{ flex: 1 }}>
                    ← BACK
                  </button>
                  <button className="ap-btn ap-btn-primary" onClick={confirmAttack} style={{ flex: 2 }}>
                    🗡️ {isFa ? 'حمله!' : 'EXECUTE ATTACK'}
                  </button>
                </div>
              </>
            )}
          </>
        )}

        {step === 'executing' && (
          <div style={{ textAlign: 'center', padding: 30 }}>
            <div style={{ fontSize: 40, marginBottom: 12, animation: 'ncPulse 1s infinite' }}>⚔️</div>
            <div style={{ fontFamily: "'Cinzel', serif", fontSize: 16, color: '#FF5364', letterSpacing: '0.1em' }}>
              ENGAGING...
            </div>
            <div style={{ fontSize: 12, color: '#718A99', marginTop: 8 }}>
              Battle forces are being deployed
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
