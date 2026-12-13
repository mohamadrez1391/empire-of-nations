/**
 * Nation identity mark for the chamber.
 *
 * The world has no flag artwork, so a flag is derived deterministically
 * from the country's name: a stable colour from the same muted strategic
 * palette the world map uses, plus the country's initials. The result is
 * consistent for a nation everywhere in the game without inventing data
 * that does not exist in the database.
 */
import React from 'react'

// Mirrors game/worldmap.py::_STRATEGIC_PALETTE so a nation's colour in the
// chamber matches its territory on the map.
const PALETTE = [
  '#4A6FA5', '#4C8C7A', '#8A7B4F', '#9C5F5F', '#6E6396', '#4A8395',
  '#96707F', '#8A8547', '#5B8A5F', '#5F7FA8', '#A8734F', '#4F8A84',
  '#7B6FA8', '#A35F6B', '#9C8A47', '#5F9470', '#6C74A8', '#4F8AB0',
  '#A86A78', '#7E9C4F', '#9A6FA8', '#B09A52', '#5C9C93', '#8E7BA8',
  '#5A7F8C', '#7D8C6A', '#94645C', '#5F7A93', '#8A7296', '#6E8C7A',
]

function hash(text) {
  let h = 0
  const s = String(text || '')
  for (let i = 0; i < s.length; i += 1) {
    h = (h * 31 + s.charCodeAt(i)) | 0
  }
  return Math.abs(h)
}

export function flagColor(country) {
  if (!country) return PALETTE[0]
  return PALETTE[hash(country.name || country.id) % PALETTE.length]
}

function initials(name) {
  const words = String(name || '?')
    .split(/[\s_]+/)
    .filter(Boolean)
  if (!words.length) return '?'
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase()
  return (words[0][0] + words[1][0]).toUpperCase()
}

export default function NationFlag({ country, size = 'md' }) {
  if (!country) return null
  const color = flagColor(country)
  return (
    <div
      className={`dch-flag dch-flag--${size}`}
      style={{
        // A heraldic gradient: the nation's colour falling to a darker
        // fold, which reads as cloth without needing texture maps.
        background: `linear-gradient(135deg, ${color} 0%, ${color} 46%, rgba(0,0,0,0.42) 100%)`,
      }}
      title={country.name}
    >
      <span className="dch-flag-init">{initials(country.name)}</span>
    </div>
  )
}
