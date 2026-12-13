// Nationcraft Economy Overlay — floating panel on map
import { useState, useEffect } from 'react'
import { api } from '../../api/client'
import { fmtCompact, fmtMoney } from '../../utils/format'

const BUILDING_ICONS = {
  factory: '🏭', farm: '🌾', mine: '⛏️', oil_rig: '🛢️',
  power_plant: '⚡', university: '🎓', market: '🏪', port: '⚓',
  hospital: '🏥', barracks: '🎖️', airfield: '✈️', silo: '🚀',
}

export default function EconomyOverlay({ country, isFa }) {
  const [buildings, setBuildings] = useState([])
  const [infra, setInfra] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedBuilding, setSelectedBuilding] = useState(null)

  useEffect(() => {
    if (!country?.id) return
    setLoading(true)
    Promise.all([
      api.getCountryBuildings(country.id).catch(() => []),
      api.getCountryInfra(country.id).catch(() => []),
    ]).then(([b, i]) => {
      setBuildings(Array.isArray(b) ? b : b?.items || [])
      setInfra(Array.isArray(i) ? i : i?.items || [])
    }).catch(() => {}).finally(() => setLoading(false))
  }, [country?.id])

  if (!country) return null

  const totalOutput = buildings.reduce((s, b) => s + (b.output || 0), 0)
  const totalCapacity = buildings.reduce((s, b) => s + (b.capacity || 0), 0)
  const totalInfra = infra.reduce((s, i) => s + (i.level || 1), 0)

  // Group buildings by type
  const byType = {}
  buildings.forEach(b => {
    const t = b.building_type || b.kind || 'unknown'
    if (!byType[t]) byType[t] = []
    byType[t].push(b)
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
      {/* ECONOMY STATUS */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(42, 90, 112, 0.3)',
        borderRadius: 12,
        padding: '14px 18px',
        minWidth: 200,
        pointerEvents: 'auto',
      }}>
        <div style={{
          fontFamily: "'Cinzel', serif",
          fontSize: 10,
          color: '#718A99',
          letterSpacing: '0.2em',
          marginBottom: 10,
        }}>ECONOMY</div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>💰</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#F4C95D' }}>
                {fmtMoney(country.treasury || 0)}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Treasury</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🏭</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#22D3EE' }}>
                {buildings.length}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Buildings</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>📊</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#35D07F' }}>
                +{fmtCompact(totalOutput)}/t
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Output</div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 14 }}>🏗️</span>
            <div>
              <div style={{ fontFamily: "'Orbitron', sans-serif", fontSize: 14, color: '#A78BFA' }}>
                {totalInfra}
              </div>
              <div style={{ fontSize: 9, color: '#718A99' }}>Infra Lvl</div>
            </div>
          </div>
        </div>
      </div>

      {/* BUILDING BREAKDOWN */}
      <div style={{
        background: 'rgba(5, 10, 18, 0.88)',
        backdropFilter: 'blur(16px)',
        border: '1px solid rgba(42, 90, 112, 0.3)',
        borderRadius: 12,
        padding: '14px 18px',
        maxWidth: 280,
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
        }}>BUILDINGS</div>

        {loading ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>Loading...</div>
        ) : Object.keys(byType).length === 0 ? (
          <div style={{ color: '#718A99', fontSize: 11 }}>No buildings</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {Object.entries(byType).slice(0, 6).map(([type, list]) => (
              <div key={type} style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '4px 8px',
                background: 'rgba(31, 88, 112, 0.15)',
                borderRadius: 6,
                cursor: 'pointer',
              }}
              onClick={() => setSelectedBuilding(selectedBuilding === type ? null : type)}
              >
                <span style={{ fontSize: 14 }}>{BUILDING_ICONS[type] || '🏗️'}</span>
                <span style={{ fontSize: 11, color: '#AFC4D0', flex: 1 }}>{type.replace(/_/g, ' ')}</span>
                <span style={{
                  fontFamily: "'Orbitron', sans-serif",
                  fontSize: 11,
                  color: '#F4C95D',
                }}>×{list.length}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
