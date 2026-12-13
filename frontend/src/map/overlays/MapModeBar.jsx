// Nationcraft Map Mode Switcher — floating rail
import { useState } from 'react'

const MAP_MODES = [
  { id: 'political', icon: '🌍', label: 'Political' },
  { id: 'military', icon: '⚔️', label: 'Military' },
  { id: 'economy', icon: '📊', label: 'Economy' },
  { id: 'infrastructure', icon: '🏗️', label: 'Infrastructure' },
  { id: 'logistics', icon: '🚛', label: 'Logistics' },
  { id: 'intelligence', icon: '👁️', label: 'Intelligence' },
]

export default function MapModeBar({ activeMode, onModeChange }) {
  const [hovered, setHovered] = useState(null)

  return (
    <div style={{
      position: 'absolute',
      top: 80,
      left: 16,
      zIndex: 100,
      display: 'flex',
      flexDirection: 'column',
      gap: 4,
    }}>
      <div style={{
        fontFamily: "'Cinzel', serif",
        fontSize: 10,
        color: '#718A99',
        letterSpacing: '0.2em',
        textTransform: 'uppercase',
        marginBottom: 4,
        textAlign: 'center',
      }}>VIEW</div>
      {MAP_MODES.map(m => {
        const isActive = activeMode === m.id
        const isHovered = hovered === m.id
        return (
          <button
            key={m.id}
            onClick={() => onModeChange(m.id)}
            onMouseEnter={() => setHovered(m.id)}
            onMouseLeave={() => setHovered(null)}
            style={{
              width: 44,
              height: 44,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              background: isActive
                ? 'rgba(244, 201, 93, 0.15)'
                : isHovered
                  ? 'rgba(31, 88, 112, 0.4)'
                  : 'rgba(5, 10, 18, 0.7)',
              border: isActive
                ? '1px solid rgba(244, 201, 93, 0.4)'
                : '1px solid rgba(42, 90, 112, 0.3)',
              borderRadius: 8,
              cursor: 'pointer',
              transition: 'all 0.2s ease',
              backdropFilter: 'blur(12px)',
              padding: '4px 0',
            }}
          >
            <span style={{ fontSize: 16 }}>{m.icon}</span>
            <span style={{
              fontSize: 7,
              fontFamily: "'Orbitron', sans-serif",
              color: isActive ? '#F4C95D' : '#718A99',
              letterSpacing: '0.05em',
              marginTop: 1,
            }}>{m.label.toUpperCase()}</span>
          </button>
        )
      })}
    </div>
  )
}
