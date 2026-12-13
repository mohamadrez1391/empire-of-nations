/**
 * Strategic overlay geometry.
 *
 * Turns the operational payload from `GET /countries/{id}/strategy/`
 * into MapLibre sources: army markers, movement lines, supply routes,
 * front lines, battle markers, construction. Every feature is derived
 * from a real row the player owns — nothing invents a position.
 *
 * Province coordinates come from the API payload (`lng`/`lat`) or the
 * database grid (x/y, 8 units per degree, y inverted). All features are
 * keyed to real province ids / movement ids; no name-join anywhere.
 */
import { provinceToLngLat } from '../core/gameGeoJSON'

function feature(geometry, properties) {
  return { type: 'Feature', geometry, properties }
}

function point(lngLat, properties) {
  return feature({ type: 'Point', coordinates: lngLat }, properties)
}

function line(coords, properties) {
  const clean = coords.filter(Boolean)
  if (clean.length < 2) return null
  return feature({ type: 'LineString', coordinates: clean }, properties)
}

function collection(features) {
  return { type: 'FeatureCollection', features: features.filter(Boolean) }
}

/**
 * Build every strategic source from the strategy payload plus the map's
 * province index (id -> record), which supplies coordinates for
 * provinces referenced by the payload.
 */
export function buildStrategicSources(strategy, provinceById) {
  const coord = (provinceId) => {
    const p = provinceById.get(provinceId)
    return p ? provinceToLngLat(p) : null
  }
  const coordOf = (record) => provinceToLngLat(record)

  // ── Armies ──────────────────────────────────────────────────────────
  const armies = (strategy?.armies || []).map(a => {
    const ll = coordOf(a) || coord(a.province_id)
    if (!ll) return null
    return point(ll, {
      province_id: a.province_id,
      province_name: a.province_name,
      terrain: a.terrain,
      total: a.total,
      units: a.units,
      top_unit: Object.entries(a.units || {}).sort((x, y) => y[1] - x[1])[0]?.[0] || 'infantry',
    })
  }).filter(Boolean)

  // ── Movements ───────────────────────────────────────────────────────
  const movements = (strategy?.movements || []).map(m =>
    line([
      coordOf({ lng: m.from_lng, lat: m.from_lat }) || coord(m.from_province_id),
      coordOf({ lng: m.to_lng, lat: m.to_lat }) || coord(m.to_province_id),
    ], {
      movement_id: m.id,
      unit_type: m.unit_type,
      quantity: m.quantity,
      eta_turn: m.eta_turn,
    })
  )

  // ── Supply routes ───────────────────────────────────────────────────
  const supply = (strategy?.supply_routes || []).map(r =>
    line([coord(r.counterparty_province_id), coord(r.own_province_id)], {
      route_id: r.id,
      resource_type: r.resource_type,
      quantity_per_turn: r.quantity_per_turn,
      direction: r.direction,
    })
  )

  // ── Battle markers ──────────────────────────────────────────────────
  const battles = (strategy?.battles || []).map(b => {
    const ll = coordOf(b) || coord(b.province_id)
    if (!ll) return null
    return point(ll, {
      battle_id: b.id,
      province_id: b.province_id,
      phase: b.phase,
      status: b.status,
      tick: b.tick,
      max_ticks: b.max_ticks,
      domain: b.domain,
      is_attacker: b.is_attacker,
      enemy_name: b.is_attacker ? b.defender_name : b.attacker_name,
      fronts: b.fronts || [],
    })
  }).filter(Boolean)

  // ── Front lines ─────────────────────────────────────────────────────
  const fronts = []
  for (const b of strategy?.battles || []) {
    const ll = coordOf(b) || coord(b.province_id)
    if (!ll) continue
    for (const f of b.fronts || []) {
      const offset = Math.max(-0.9, Math.min(0.9, (f.progress || 0) * 0.9))
      const [lng, lat] = ll
      const reach = 0.35 + Math.min(1.4, ((f.attacker_strength || 0) + (f.defender_strength || 0)) / 2600)
      fronts.push(line(
        [
          [lng - reach, lat + offset - 0.25],
          [lng + reach, lat + offset + 0.25],
        ],
        {
          battle_id: b.id,
          front_name: f.name,
          front_type: f.type,
          progress: f.progress,
          morale: f.morale,
          supply: f.supply,
          attacker_strength: f.attacker_strength,
          defender_strength: f.defender_strength,
          side: (f.progress || 0) < 0 ? 'defender' : 'attacker',
        }
      ))
    }
  }

  // ── Construction ────────────────────────────────────────────────────
  const capital = (strategy?.armies || [])
    .slice()
    .sort((a, b) => b.total - a.total)[0]
  const capitalLL = capital ? (coordOf(capital) || coord(capital.province_id)) : null
  const construction = []
  if (capitalLL) {
    const c = strategy?.construction?.totals || {}
    construction.push(point(capitalLL, {
      kind: 'industrial',
      power_plants: c.power_plants || 0,
      mines: c.mines || 0,
      factories: c.factories || 0,
      infrastructure: c.infrastructure || 0,
      upkeep_per_turn: c.upkeep_per_turn || 0,
      energy_output: c.energy_output || 0,
    }))
  }

  return {
    armies: collection(armies),
    movements: collection(movements),
    supply: collection(supply),
    battles: collection(battles),
    fronts: collection(fronts),
    construction: collection(construction),
  }
}

export function armyRadiusPaint() {
  return ['interpolate', ['linear'], ['get', 'total'], 0, 3, 500, 5, 2500, 8, 10000, 11]
}

export function armyColorPaint() {
  return ['case', ['>', ['get', 'total'], 0], '#F0B429', '#5C7A8A']
}

export function armyTextPaint() {
  return {
    'text-color': ['case', ['>', ['get', 'total'], 0], '#16202B', '#8FA6B4'],
  }
}

export function movementLinePaint() {
  return {
    'line-color': '#5FC9E8',
    'line-width': ['interpolate', ['linear'], ['zoom'], 3, 1.4, 8, 2.6],
    'line-opacity': 0.85,
    'line-dasharray': [2, 1.6],
  }
}

export function supplyLinePaint() {
  return {
    'line-color': ['case', ['==', ['get', 'direction'], 'inbound'], '#6FBF8A', '#C9A25F'],
    'line-width': ['interpolate', ['linear'], ['zoom'], 3, 1, 8, 2],
    'line-opacity': 0.7,
    'line-dasharray': [3, 2],
  }
}

export function frontLinePaint() {
  return {
    'line-color': ['case', ['==', ['get', 'side'], 'defender'], '#D64550', '#F0B429'],
    'line-width': ['interpolate', ['linear'], ['zoom'], 3, 2, 8, 4.5],
    'line-opacity': 0.95,
  }
}

export function battleColorPaint() {
  return ['case', ['==', ['get', 'status'], 'active'], '#D64550', '#C9A25F']
}

export function layerVisibility(tier) {
  return {
    armies: tier !== 'world',
    movements: true,
    supply: tier !== 'world',
    battles: true,
    fronts: tier !== 'world',
    construction: tier === 'tactical',
  }
}
