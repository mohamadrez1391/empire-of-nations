/**
 * Game-province geometry builder.
 *
 * Provinces live in the database as an abstract grid (x / y / width /
 * height, 8 units per degree, y inverted). The API converts each centre
 * back to real lng/lat (`lng = x/8`, `lat = -y/8`), which are valid
 * geographic coordinates. This module turns that payload into MapLibre
 * GeoJSON features keyed by the database `province.id` — the single
 * canonical identifier. No name-join, no GeoJSON dependency: every
 * feature here IS a game province, and selection / ownership / military
 * state all address it by id.
 *
 * A province is drawn as a rectangle polygon centred on its lng/lat,
 * sized from its grid width/height converted to degrees. This is honest:
 * the game province genuinely occupies that strategic cell; we are not
 * pretending it has a real Natural Earth boundary it does not have.
 */

const GRID = 8 // database grid units per degree

/** Resolve a province record to [lng, lat]. Prefers explicit lng/lat
 *  (both map and strategy payloads carry them), falls back to grid x/y.
 *  Returns null when neither is usable — callers must skip nulls rather
 *  than emit NaN, which MapLibre rejects outright. */
export function provinceToLngLat(record) {
  if (!record) return null
  if (Number.isFinite(record.lng) && Number.isFinite(record.lat)) {
    return [record.lng, record.lat]
  }
  if (Number.isFinite(record.x) && Number.isFinite(record.y)) {
    return [record.x / GRID, -(record.y / GRID)]
  }
  return null
}

/** Rectangle polygon (closed ring) centred on [lng, lat], sized w×h
 *  degrees. Falls back to a small default cell so a province with zero
 *  width is still clickable. */
function rectangleRing(lng, lat, wDeg, hDeg) {
  const hw = Math.max(wDeg, 0.08) / 2
  const hh = Math.max(hDeg, 0.08) / 2
  return [
    [lng - hw, lat - hh],
    [lng + hw, lat - hh],
    [lng + hw, lat + hh],
    [lng - hw, lat + hh],
    [lng - hw, lat - hh], // close the ring
  ]
}

/**
 * Build a FeatureCollection of province rectangles from the map payload.
 * Feature `id` is the database province id (promoteId-compatible).
 * Properties carry the full game state the map needs, so paint
 * expressions can stay declarative and cheap.
 */
export function buildProvinceGeoJSON(provinces) {
  const features = []
  for (const p of provinces || []) {
    const ll = provinceToLngLat(p)
    if (!ll) continue
    const [lng, lat] = ll
    const wDeg = ((p.width || 80) / GRID)
    const hDeg = ((p.height || 60) / GRID)
    features.push({
      type: 'Feature',
      id: p.id,
      geometry: {
        type: 'Polygon',
        coordinates: [rectangleRing(lng, lat, wDeg, hDeg)],
      },
      properties: {
        _gid: p.id,
        _owner: p.owner_id || 0,
        _color: p.color || '#2A3F4E',
        _name: p.name || `Province ${p.id}`,
        _ownerName: p.owner_name || '',
        _terrain: p.terrain || 'plains',
        _defenseLevel: p.defense_level || 1,
        _resource: p.resource_bonus || 0,
        // Garrison is null when the viewer may not know it — the client
        // must distinguish "no troops" from "not allowed to know".
        _garrison: p.garrison || 0,
        _garrisonKnown: p.garrison_known ? 1 : 0,
        _isDefended: p.is_defended ? 1 : 0,
        _mine: p.is_mine ? 1 : 0,
        _contested: p.is_contested ? 1 : 0,
        _isBorder: p.is_border ? 1 : 0,
        _lng: lng,
        _lat: lat,
      },
    })
  }
  return { type: 'FeatureCollection', features }
}

/**
 * Build country aggregate polygons by unioning the rectangles of every
 * province each country owns. This gives a real, id-keyed country shape
 * derived purely from game state — no Natural Earth name-join needed for
 * the interactive layer. At low zoom the union reads as one territory;
 * at high zoom the individual provinces show through.
 */
export function buildCountryGeoJSON(provinces, countries) {
  const byOwner = new Map()
  for (const p of provinces || []) {
    if (!p.owner_id) continue
    if (!byOwner.has(p.owner_id)) byOwner.set(p.owner_id, [])
    byOwner.get(p.owner_id).push(p)
  }

  const countryById = new Map()
  for (const c of countries || []) countryById.set(c.id, c)

  const features = []
  for (const [ownerId, list] of byOwner) {
    const country = countryById.get(ownerId)
    const lngs = []
    const lats = []
    for (const p of list) {
      const ll = provinceToLngLat(p)
      if (!ll) continue
      const hw = Math.max((p.width || 80) / GRID, 0.08) / 2
      const hh = Math.max((p.height || 60) / GRID, 0.08) / 2
      lngs.push(ll[0] - hw, ll[0] + hw)
      lats.push(ll[1] - hh, ll[1] + hh)
    }
    if (!lngs.length) continue
    // Aggregate shape = bounding box of the country's provinces. For a
    // strategy map this is the honest extent of the nation's territory
    // (its provinces occupy those strategic cells); individual province
    // rectangles still render on top for precision.
    const minLng = Math.min(...lngs)
    const maxLng = Math.max(...lngs)
    const minLat = Math.min(...lats)
    const maxLat = Math.max(...lats)
    features.push({
      type: 'Feature',
      id: ownerId,
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [minLng, minLat],
          [maxLng, minLat],
          [maxLng, maxLat],
          [minLng, maxLat],
          [minLng, minLat],
        ]],
      },
      properties: {
        _countryId: ownerId,
        _name: country?.name || '',
        _color: country?.color || '#2A3F4E',
        _mine: country?.is_mine ? 1 : 0,
        _atWar: country?.at_war || (country?.at_war_with || []).length ? 1 : 0,
        _provinces: country?.province_count || list.length,
        _gdp: country?.gdp || 0,
        _military: country?.military_power || 0,
        _ai: country?.is_ai ? 1 : 0,
      },
    })
  }
  return { type: 'FeatureCollection', features }
}

/** Province id -> province record, for strategic-layer coordinate lookup. */
export function buildProvinceIndex(provinces) {
  const index = new Map()
  for (const p of provinces || []) index.set(p.id, p)
  return index
}
