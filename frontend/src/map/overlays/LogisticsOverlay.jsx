// Nationcraft Logistics Overlay — supply routes, resource flow
import { useState, useEffect } from 'react'
import { api } from '../../api/client'
import { fmtCompact } from '../../utils/format'

export default function LogisticsOverlay({ country, isFa }) {
  const [movements, setMovements] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!country?.id) return
    setLoading(true)
    api.getCountryMovements(country.id)
      .then(m => setMovements(Array.isArray(m) ? m : m?.items || []))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [country?.id])

  if (!country) return null

  const provinces = country.provinces || []
  const provinceCount = provinces.length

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
      {/* LOGISTICS STATUS */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(53, 208, 127, 0.2)',
        borderRadius: 12,
        padding: '14px 18px',
        minWidth: 200,
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#35D07F',
          letterSpacing: '0.2em',
          marginBottom: 10,
        }}>LOGISTICS</div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>📍</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#35D07F' }}>
                {provinceCount}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Provinces</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🚛</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#FFB547' }}>
                {movements.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Movements</div>
            </div>
          </div>
        </div>
      </div>

      {/* SUPPLY ROUTES */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(53, 208, 127, 0.15)',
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
        }}>ACTIVE ROUTES</div>

        {loading ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>Loading...</div>
        ) : movements.length === 0 ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>No active movements</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {movements.slice(0, 5).map((m, i) => (
              <div key={m.id || i} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '4px 8px',
                background: 'rgba(53, 208, 127, 0.08)',
                borderRadius: 6,
              }}>
                <span style={{ fontSize: 12 }}>🚛</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 11, color: '#AFC4D0' }}>
                    {m.unit_type || 'Units'} ×{m.quantity || 0}
                  </div>
                  <div style={{ fontSize: 9, color: '#718A99' }}>
                    {m.status || 'In transit'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
