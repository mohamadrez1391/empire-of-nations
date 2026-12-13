/**
 * Paint expressions and terrain tables for the strategy map.
 *
 * The interactive province layer is built by core/gameGeoJSON.js, which
 * stamps every game-state field directly onto each feature's properties
 * (`_gid`, `_owner`, `_color`, `_terrain`, …). This module only turns
 * those properties into MapLibre paint expressions and human-readable
 * summaries — it never joins by name and never touches GeoJSON files.
 */

/** Terrain tints, deliberately desaturated so political colour reads
 *  first; terrain is a quiet underlay, not a competitor. */
export const TERRAIN_COLORS = {
  plains: '#6E8A63',
  grassland: '#7C9663',
  forest: '#3F6B4A',
  hills: '#8A7A5C',
  mountain: '#7C7580',
  desert: '#B3A176',
  marsh: '#5A7566',
  urban: '#8E8AA0',
  coastal: '#5E93A6',
  river_valley: '#5FA184',
  tundra: '#A8B4BC',
  jungle: '#35603C',
}

export const TERRAIN_LABELS = {
  plains: 'Plains',
  grassland: 'Grassland',
  forest: 'Forest',
  hills: 'Hills',
  mountain: 'Mountain',
  desert: 'Desert',
  marsh: 'Marshland',
  urban: 'Urban',
  coastal: 'Coastal',
  river_valley: 'River Valley',
  tundra: 'Tundra',
  jungle: 'Jungle',
}

/** Movement cost per terrain, mirroring backend game/worldmap.py so the
 *  UI never disagrees with server pathfinding. */
export const TERRAIN_MOVE_COST = {
  plains: 1, grassland: 1, forest: 2, hills: 2, mountain: 4, desert: 2,
  marsh: 3, urban: 1, coastal: 1, river_valley: 1, tundra: 3, jungle: 3,
}

/** Combat modifiers, mirroring battle_engine's terrain table. */
export const TERRAIN_DEFENSE = {
  plains: 1.0, grassland: 0.95, forest: 1.25, hills: 1.35, mountain: 1.6,
  desert: 0.9, marsh: 0.85, urban: 1.45, coastal: 0.95, river_valley: 1.1,
  tundra: 1.0, jungle: 1.2,
}

// The only fully saturated colours on the map: the player and the fight.
export const PLAYER_FILL = '#F0B429'
export const CONTESTED_FILL = '#D64550'
export const NEUTRAL_LAND = '#2A3F4E'

/** Detail tiers. Each zoom band shows a different amount of information
 *  so the map never turns into confetti at world scale. */
export const DETAIL = {
  world: { max: 2.8 },
  regional: { max: 6.0 },
  tactical: { max: Infinity },
}

export function detailTier(zoom) {
  if (zoom < DETAIL.world.max) return 'world'
  if (zoom < DETAIL.regional.max) return 'regional'
  return 'tactical'
}

/** Country (low-zoom) fill expression. Reads the aggregate country
 *  features built by buildCountryGeoJSON — id-keyed, no name join. */
export function countryFillExpression(opacityExpr) {
  return {
    'fill-color': [
      'case',
      ['==', ['get', '_mine'], 1], PLAYER_FILL,
      ['==', ['get', '_atWar'], 1], '#C2415A',
      ['>', ['get', '_countryId'], 0], ['get', '_color'],
      NEUTRAL_LAND,
    ],
    'fill-opacity': opacityExpr,
  }
}

/** Province fill expression (political default). */
export function provinceFillExpression(opacityExpr) {
  return {
    'fill-color': [
      'case',
      ['==', ['get', '_contested'], 1], CONTESTED_FILL,
      ['==', ['get', '_mine'], 1], PLAYER_FILL,
      ['>', ['get', '_owner'], 0], ['get', '_color'],
      ['get', '_terrainColor'],
    ],
    'fill-opacity': opacityExpr,
  }
}

/** Stamp terrain colour onto each province feature so the fill
 *  expression's final fallback branch has a colour to read. */
export function withTerrainColor(geojson) {
  for (const f of geojson?.features || []) {
    const t = f.properties?._terrain || 'plains'
    f.properties._terrainColor = TERRAIN_COLORS[t] || TERRAIN_COLORS.plains
    f.properties._defend = TERRAIN_DEFENSE[t] ?? 1
    f.properties._move = TERRAIN_MOVE_COST[t] ?? 1
  }
  return geojson
}

/** Force-marker size, scaled by garrison and capped so one huge army
 *  does not cover the map. */
export function forceRadiusExpression() {
  return [
    'interpolate', ['linear'], ['get', '_garrison'],
    0, 0,
    25, 4,
    100, 6.5,
    400, 9,
    1500, 12,
  ]
}

export function forceColorExpression() {
  return [
    'case',
    ['==', ['get', '_mine'], 1], '#FFD978',
    '#FF8A5B',
  ]
}

/** Human-readable summary of a province feature for the info panel. */
export function describeProvince(feature) {
  const props = feature?.properties || {}
  const terrain = props._terrain || 'plains'
  return {
    id: props._gid || null,
    name: props._name || 'Unknown',
    ownerId: props._owner || null,
    ownerName: props._ownerName || '',
    terrain,
    terrainLabel: TERRAIN_LABELS[terrain] || terrain,
    defenseLevel: props._defenseLevel || 1,
    defenseMultiplier: props._defend ?? 1,
    moveCost: props._move ?? 1,
    garrison: props._garrison || 0,
    garrisonKnown: props._garrisonKnown === 1,
    isDefended: props._isDefended === 1,
    isMine: props._mine === 1,
    isContested: props._contested === 1,
    isBorder: props._isBorder === 1,
    resource: props._resource || 0,
    color: props._color,
    lng: props._lng,
    lat: props._lat,
  }
}

/** Strategic value from real inputs only (documented, no fake precision). */
export function strategicValue(province) {
  let v = (province.resource_bonus || 0) + (province.defense_level || 0) * 10
  if (province.capital) v += 50
  if ((province.forces || []).length > 0) v += 20
  return Math.round(v)
}
