// Nationcraft Military Overlay — forces, units, attack zones
import { useState, useEffect } from 'react'
import { api } from '../../api/client'
import { fmtCompact } from '../../utils/format'

const UNIT_ICONS = {
  infantry: '🎖️', armor: '🛡️', artillery: '💣',
  air_force: '✈️', navy: '⚓', special: '🎯',
}

export default function MilitaryOverlay({ country, isFa, onAttackPlan }) {
  const [forces, setForces] = useState([])
  const [units, setUnits] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedUnit, setSelectedUnit] = useState(null)

  useEffect(() => {
    if (!country?.id) return
    setLoading(true)
    Promise.all([
      api.getCountryForces(country.id).catch(() => []),
      api.getCountryUnits(country.id).catch(() => []),
    ]).then(([f, u]) => {
      setForces(Array.isArray(f) ? f : f?.items || [])
      setUnits(Array.isArray(u) ? u : u?.items || [])
    }).catch(() => {}).finally(() => setLoading(false))
  }, [country?.id])

  if (!country) return null

  const totalPower = country.military_power || 0
  const totalUnits = units.reduce((s, u) => s + (u.quantity || 0), 0)

  // Group forces by type
  const byType = {}
  units.forEach(u => {
    const t = u.unit_type || 'unknown'
    if (!byType[t]) byType[t] = { type: t, count: 0, power: 0 }
    byType[t].count += u.quantity || 0
    byType[t].power += (u.power || 0) * (u.quantity || 0)
  })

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
      {/* MILITARY STATUS */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(255, 83, 100, 0.2)',
        borderRadius: 12,
        padding: '14px 18px',
        minWidth: 200,
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#FF5364',
          letterSpacing: '0.2em',
          marginBottom: 10,
        }}>MILITARY</div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>⚔️</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#FF5364' }}>
                {fmtCompact(totalPower)}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Power</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🎖️</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#FFB547' }}>
                {fmtCompact(totalUnits)}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Units</div>
            </div>
          </div>
        </div>

        <button
          onClick={onAttackPlan}
          style={{
            marginTop: 10,
            width: '100%',
            padding: '8px 0',
            background: 'linear-gradient(135deg, #FF5364, #FF2D44)',
            border: 'none',
            borderRadius: 8,
            color: '#fff',
            fontFamily: "'Cinzel', serif",
            fontSize: 10,
            letterSpacing: '0.15em',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 6,
          }}
        >
          <span>🗡️</span> PLAN ATTACK
        </button>
      </div>

      {/* UNIT BREAKDOWN */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(255, 83, 100, 0.15)',
        borderRadius: 12,
        padding: '14px 18px',
        maxWidth: 260,
        maxHeight: 180,
        overflowY: 'auto',
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#718A99',
          letterSpacing: '0.2em',
          marginBottom: 8,
        }}>FORCES</div>

        {loading ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>Loading...</div>
        ) : Object.keys(byType).length === 0 ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>No units</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {Object.values(byType).map((u) => (
              <div key={u.type} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '4px 8px',
                background: selectedUnit === u.type
                  ? 'rgba(255, 83, 100, 0.15)'
                  : 'rgba(31, 88, 112, 0.15)',
                borderRadius: 6,
                cursor: 'pointer',
                border: selectedUnit === u.type
                  ? '1px solid rgba(255, 83, 100, 0.3)'
                  : '1px solid transparent',
              }}
              onClick={() => setSelectedUnit(selectedUnit === u.type ? null : u.type)}
              >
                <span style={{ fontSize: 14 }}>{UNIT_ICONS[u.type] || '🎖️'}</span>
                <span style={{ fontSize: 11, color: '#AFC4D0', flex: 1 }}>{u.type}</span>
                <span style={{
                  fontFamily: "'Orbitron', sans-serif",
                  fontSize: 11,
                  color: '#FF5364',
                }}>{fmtCompact(u.count)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
