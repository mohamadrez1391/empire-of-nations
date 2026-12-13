/**
 * Projection controller: seamless 2D mercator <-> 3D globe switching.
 *
 * MapLibre GL JS 5.24 exposes `map.setProjection({type})` and
 * `map.setTerrain({source, exaggeration})` on the same WebGL canvas, so
 * the mode switch never remounts the component or forks game state —
 * one Map instance, one source of truth, one set of event handlers.
 *
 * 3D globe pulls real elevation from Mapterhorn (terrarium DEM, free,
 * no key). When the terrain fetch fails (offline), the globe still
 * renders — it simply has no relief, which we surface via the returned
 * status so the UI can tell the user.
 */

import { TERRAIN_SOURCE } from './mapConfig'

export const PROJECTION = { MERCATOR: 'mercator', GLOBE: 'globe' }

/**
 * Switch the map between flat 2D and the 3D globe.
 *
 * @param {import('maplibre-gl').Map} map  live MapLibre instance
 * @param {'mercator'|'globe'} type       target projection
 * @returns {Promise<{projection, terrain: boolean}>} resolved state
 */
export async function setProjection(map, type) {
  if (!map) return { projection: null, terrain: false }

  const target = type === PROJECTION.GLOBE ? PROJECTION.GLOBE : PROJECTION.MERCATOR
  map.setProjection({ type: target })

  if (target === PROJECTION.GLOBE) {
    // Attach Mapterhorn DEM so the globe carries real relief. If the
    // source cannot be reached the globe still works; we report terrain
    // false so the caller can show a quiet fallback note.
    try {
      if (!map.getSource('mapterhorn-dem')) {
        map.addSource('mapterhorn-dem', { ...TERRAIN_SOURCE })
      }
      map.setTerrain({ source: 'mapterhorn-dem', exaggeration: 1.2 })
      return { projection: target, terrain: true }
    } catch {
      map.setTerrain(null)
      return { projection: target, terrain: false }
    }
  }

  // Mercator: drop terrain so the flat map is not displaced by relief.
  map.setTerrain(null)
  return { projection: target, terrain: false }
}

/** Read the map's current projection (defaults to mercator). */
export function getProjection(map) {
  try {
    return map?.getProjection?.()?.type || PROJECTION.MERCATOR
  } catch {
    return PROJECTION.MERCATOR
  }
}

/**
 * Camera framing for a mode switch, so the transition feels intentional
 * rather than a hard snap. Globe opens pulled back so the whole planet
 * is legible; mercator returns to the strategy-table framing.
 */
export function cameraForProjection(map, type, fallbackView) {
  if (!map) return null
  if (type === PROJECTION.GLOBE) {
    return { center: [12, 18], zoom: 1.4, pitch: 0, bearing: 0, duration: 1200 }
  }
  return {
    center: fallbackView?.center || [12, 18],
    zoom: fallbackView?.zoom ?? 1.75,
    pitch: 0,
    bearing: 0,
    duration: 1200,
  }
}
