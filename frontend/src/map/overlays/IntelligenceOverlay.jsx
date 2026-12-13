// Nationcraft Intelligence Overlay — spy reports, intel status
import { useState, useEffect } from 'react'
import { api } from '../../api/client'

export default function IntelligenceOverlay({ country, isFa }) {
  const [diplomacy, setDiplomacy] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!country?.id) return
    setLoading(true)
    api.getDiplomaticRelations(country.id)
      .then(r => setDiplomacy(Array.isArray(r) ? r : r?.items || []))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [country?.id])

  if (!country) return null

  const allies = diplomacy.filter(d => d.relation_type === 'alliance' && d.status === 'accepted')
  const enemies = diplomacy.filter(d => d.relation_type === 'war' || d.status === 'hostile')
  const pending = diplomacy.filter(d => d.status === 'pending')

  return (
    <div style={{
      position: 'absolute',
      bottom: 100,
      left: 80,
      right: 380,
      zIndex: 90,
      display: 'flex',
      gap: 12,
      alignItems: 'flex-end',
      pointerEvents: 'none',
    }}>
      {/* INTEL STATUS */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(167, 139, 250, 0.2)',
        borderRadius: 12,
        padding: '14px 18px',
        minWidth: 200,
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#A78BFA',
          letterSpacing: '0.2em',
          marginBottom: 10,
        }}>INTELLIGENCE</div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🟢</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#22D3EE' }}>
                {allies.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Allies</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🔴</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#FF5364' }}>
                {enemies.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Hostile</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🟡</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#FFB547' }}>
                {pending.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Pending</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>👁️</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#A78BFA' }}>
                {diplomacy.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Contacts</div>
            </div>
          </div>
        </div>
      </div>

      {/* INTEL REPORTS */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(167, 139, 250, 0.15)',
        borderRadius: 12,
        padding: '14px 18px',
        maxWidth: 260,
        maxHeight: 160,
        overflowY: 'auto',
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#718A99',
          letterSpacing: '0.2em',
          marginBottom: 8,
        }}>DIPLOMATIC CONTACTS</div>

        {loading ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>Loading...</div>
        ) : diplomacy.length === 0 ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>No contacts</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {diplomacy.slice(0, 5).map((d, i) => {
              const colors = {
                alliance: '#22D3EE',
                war: '#FF5364',
                trade: '#FFB547',
                neutral: '#718A99',
              }
              const color = colors[d.relation_type] || colors.neutral
              return (
                <div key={d.id || i} style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8,
                  padding: '4px 8px',
                  background: `${color}08`,
                  borderRadius: 6,
                }}>
                  <div style={{
                    width: 6,
                    height: 6,
                    borderRadius: '50%',
                    background: color,
                  }} />
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 11, color: '#AFC4D0' }}>
                      {d.target_country_name || d.target_name || 'Unknown'}
                    </div>
                    <div style={{ fontSize: 9, color: color }}>
                      {d.relation_type?.toUpperCase() || 'UNKNOWN'}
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
