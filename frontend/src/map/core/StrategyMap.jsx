/**
 * StrategyMap — the unified NationCraft map.
 *
 * One MapLibre GL JS instance renders both the 2D grand-strategy view
 * and the interactive 3D globe. The projection switch is a single
 * `map.setProjection()` call on the same canvas — no remount, no second
 * component, no forked game state. Real terrain relief on the globe
 * comes from Mapterhorn (free, keyless, terrarium DEM).
 *
 * Geometry is built entirely from the API payload in core/gameGeoJSON,
 * keyed by database province / country ids. There is no name-join and
 * no dependency on Natural Earth files for the interactive layer.
 *
 * Props are a superset of the old NationMap, so host pages migrate by
 * renaming the import; `countriesGeo` / `provincesGeo` are accepted but
 * unused (kept only so existing call sites do not crash during the
 * transition — they can be dropped once every host is migrated).
 */
import { useState, useEffect, useCallback, useMemo, useRef } from 'react'
import { Map, Source, Layer, NavigationControl, ScaleControl } from 'react-map-gl/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import { MAP_STYLE, MAP_COLORS, ATTRIBUTION } from './mapConfig'
import {
  buildProvinceGeoJSON, buildCountryGeoJSON, buildProvinceIndex,
} from './gameGeoJSON'
import {
  countryFillExpression, provinceFillExpression, withTerrainColor,
  forceRadiusExpression, forceColorExpression, describeProvince,
  detailTier, PLAYER_FILL,
} from '../layers/gameState'
import {
  buildStrategicSources, armyRadiusPaint, armyColorPaint, armyTextPaint,
  movementLinePaint, supplyLinePaint, frontLinePaint, battleColorPaint,
  layerVisibility,
} from '../layers/strategicLayers'
import { setProjection, PROJECTION } from './projectionController'
import Attribution from './Attribution'
import MapModeBar from '../overlays/MapModeBar'
import EconomyOverlay from '../overlays/EconomyOverlay'
import MilitaryOverlay from '../overlays/MilitaryOverlay'
import LogisticsOverlay from '../overlays/LogisticsOverlay'
import IntelligenceOverlay from '../overlays/IntelligenceOverlay'
import AttackPlanner from '../overlays/AttackPlanner'

function StrategyMap({
  user,
  worldId,
  mapData,
  strategy,
  playerCountry,
  selectedCountry: externalSelectedCountry,
  onSelectCountry,
  onSelectProvince,
  onHoverCountry,
  onProvinceHover,
  mapMode: externalMode,
  onModeChange,
  hideModeBar,
  autoFit,
  // Diplomatic relations for the diplomacy map mode (FullMap parity).
  // Array of { source_id, target_id, relation_type }.
  diplomacyRelations,
  // Accepted for backward compatibility with old call sites; unused.
  countriesGeo,
  provincesGeo,
  children,
}) {
  const mapRef = useRef(null)
  const [viewState, setViewState] = useState({ longitude: 12, latitude: 18, zoom: 1.75 })
  const [hoveredFeature, setHoveredFeature] = useState(null)
  const [hoveredProvinceState, setHoveredProvinceState] = useState(null)
  const [cursorPos, setCursorPos] = useState({ x: 0, y: 0 })
  const [flyTarget, setFlyTarget] = useState(null)
  const [mapMode, setMapMode] = useState(externalMode || 'political')
  const [showAttackPlanner, setShowAttackPlanner] = useState(false)
  const [hoveredCountry, setHoveredCountry] = useState(null)
  const [mapReady, setMapReady] = useState(false)
  const [projection, setProjectionState] = useState(PROJECTION.MERCATOR)
  const [terrainOk, setTerrainOk] = useState(true)

  // ── Geometry from game state (id-keyed, no name join) ──────────────
  const provinceIndex = useMemo(
    () => buildProvinceIndex(mapData?.provinces),
    [mapData?.provinces]
  )
  const provinceGeo = useMemo(
    () => withTerrainColor(buildProvinceGeoJSON(mapData?.provinces)),
    [mapData?.provinces]
  )
  const countryGeo = useMemo(
    () => buildCountryGeoJSON(mapData?.provinces, mapData?.countries),
    [mapData?.provinces, mapData?.countries]
  )

  // Diplomacy mode: stamp each country's relation colour onto its
  // aggregate feature so the fill expression can read it directly.
  const countryGeoWithRelations = useMemo(() => {
    if (mapMode !== 'diplomacy') return countryGeo
    const REL_FILL = {
      war: '#e0573c', alliance: '#34d399', trade: '#3c86e0',
      peace: '#4fd0c0', non_aggression: '#8a8ab0', neutral: '#4a4a6a',
    }
    const m = new Map()
    for (const r of diplomacyRelations || []) {
      if (r.source_id && !m.has(r.source_id)) m.set(r.source_id, r.relation_type)
      if (r.target_id && !m.has(r.target_id)) m.set(r.target_id, r.relation_type)
    }
    for (const f of countryGeo?.features || []) {
      const cid = f.properties._countryId
      const rel = m.get(cid)
      if (rel && REL_FILL[rel]) {
        f.properties._rel = rel
        f.properties._relColor = REL_FILL[rel]
      } else {
        delete f.properties._rel
        delete f.properties._relColor
      }
    }
    return countryGeo
  }, [countryGeo, diplomacyRelations, mapMode])

  const strategySources = useMemo(
    () => buildStrategicSources(strategy, provinceIndex),
    [strategy, provinceIndex]
  )

  const tier = detailTier(viewState.zoom)
  const visible = useMemo(() => layerVisibility(tier), [tier])

  // ── Mode sync ───────────────────────────────────────────────────────
  useEffect(() => {
    if (externalMode && externalMode !== mapMode) setMapMode(externalMode)
  }, [externalMode])

  const handleModeChange = useCallback((mode) => {
    setMapMode(mode)
    if (onModeChange) onModeChange(mode)
  }, [onModeChange])

  // ── Camera framing ──────────────────────────────────────────────────
  const didInitialFit = useRef(false)

  useEffect(() => {
    if (!mapReady || !mapData) return
    if (!externalSelectedCountry) return
    if (!didInitialFit.current) {
      if (!autoFit) {
        didInitialFit.current = true
        return
      }
      didInitialFit.current = true
    }
    const mine = (mapData.provinces || []).filter(p => p.is_mine)
    if (mine.length) {
      const lngs = mine.map(p => p.lng).filter(Number.isFinite)
      const lats = mine.map(p => p.lat).filter(Number.isFinite)
      if (lngs.length && lats.length) {
        setFlyTarget({
          bounds: [
            [Math.min(...lngs), Math.min(...lats)],
            [Math.max(...lngs), Math.max(...lats)],
          ],
          padding: { top: 90, bottom: 160, left: 90, right: 340 },
        })
        return
      }
    }
  }, [externalSelectedCountry, mapData, mapReady, autoFit])

  useEffect(() => {
    if (!flyTarget || !mapReady) return
    const map = mapRef.current?.getMap?.()
    if (!map || typeof map.flyTo !== 'function') return
    if (flyTarget.bounds) {
      map.fitBounds(flyTarget.bounds, {
        padding: flyTarget.padding || 80,
        duration: 1600,
        maxZoom: 7,
      })
      return
    }
    map.flyTo({
      center: flyTarget.center,
      zoom: flyTarget.zoom,
      duration: 1600,
      essential: true,
    })
  }, [flyTarget, mapReady])

  const handleLoad = useCallback(() => {
    setMapReady(true)
    if (import.meta.env.DEV) {
      const instance = mapRef.current?.getMap?.()
      if (instance) {
        window.__strategyMap = instance
        // Compat aliases: the e2e check scripts (check-flow.mjs,
        // check-map.mjs, check-attack-flow.mjs, inspect-map-layers.mjs)
        // probe the live map through this handle.
        window.__nationMap = instance
      }
    }
  }, [])

  useEffect(() => {
    if (!import.meta.env.DEV) return
    window.__strategyMapState = { mapData, provinceGeo, countryGeo, tier, projection }
    // Compat alias for the e2e check scripts.
    window.__nationMapState = { mapData, decoratedProvinces: provinceGeo, countryGeo, tier, projection }
  }, [mapData, provinceGeo, countryGeo, tier, projection])

  // ── 2D / 3D toggle ──────────────────────────────────────────────────
  const toggleProjection = useCallback(async () => {
    const map = mapRef.current?.getMap?.()
    if (!map) return
    const next = projection === PROJECTION.GLOBE ? PROJECTION.MERCATOR : PROJECTION.GLOBE
    const result = await setProjection(map, next)
    setProjectionState(result.projection)
    setTerrainOk(result.terrain)
    // Ease the camera for the new mode so the transition feels deliberate.
    const fallback = { center: [viewState.longitude, viewState.latitude], zoom: viewState.zoom }
    if (next === PROJECTION.GLOBE) {
      map.easeTo({ center: [12, 18], zoom: 1.4, pitch: 0, bearing: 0, duration: 1200 })
    } else {
      map.easeTo({ center: fallback.center, zoom: Math.max(fallback.zoom, 1.75), pitch: 0, bearing: 0, duration: 1200 })
    }
  }, [projection, viewState])

  // ── Hover / click (feature.id = province id, country id) ────────────
  const handleMouseMove = useCallback((e) => {
    if (!mapRef.current) return
    const map = mapRef.current.getMap()
    const features = map.queryRenderedFeatures(e.point, {
      layers: ['province-fills', 'country-fills'],
    })
    if (features.length > 0) {
      const f = features[0]
      const isProvince = f.layer?.id?.startsWith('province')
      const props = f.properties || {}
      setHoveredFeature({
        name: props._name || props.name || '',
        admin: props._ownerName || props._name || '',
        isProvince,
      })
      setCursorPos({ x: e.point.x, y: e.point.y })
      map.getCanvas().style.cursor = 'pointer'
      if (onHoverCountry) onHoverCountry({ name: props._ownerName || props._name, province: isProvince ? props._name : null })
      if (onProvinceHover && isProvince) onProvinceHover(describeProvince(f))
      if (isProvince) setHoveredProvinceState(describeProvince(f))
      else setHoveredProvinceState(null)
      if (!isProvince) setHoveredCountry(props._name || null)
      else setHoveredCountry(null)
    } else {
      setHoveredFeature(null)
      setHoveredCountry(null)
      setHoveredProvinceState(null)
      map.getCanvas().style.cursor = ''
      if (onHoverCountry) onHoverCountry(null)
      if (onProvinceHover) onProvinceHover(null)
    }
  }, [onHoverCountry, onProvinceHover])

  const handleClick = useCallback((e) => {
    if (!mapRef.current) return
    const map = mapRef.current.getMap()
    const features = map.queryRenderedFeatures(e.point, {
      layers: ['province-fills', 'country-fills'],
    })
    if (features.length > 0) {
      const f = features[0]
      const isProvince = f.layer?.id?.startsWith('province')
      const props = f.properties || {}
      if (isProvince && onSelectProvince) {
        onSelectProvince({
          name: props._name,
          country: props._ownerName,
          properties: f.properties,
          state: describeProvince(f),
          id: f.id ?? props._gid,
        })
      } else if (!isProvince && onSelectCountry) {
        onSelectCountry({
          name: props._name,
          properties: f.properties,
          id: f.id ?? props._countryId,
        })
      }
    }
  }, [onSelectCountry, onSelectProvince])

  // ── Paint expressions (per map mode) ────────────────────────────────
  const countryFillPaint = useMemo(() => {
    if (mapMode === 'military') {
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_atWar'], 1], '#FF5364',
          ['==', ['get', '_mine'], 1], PLAYER_FILL,
          ['>', ['get', '_military'], 0], '#FF8A5B',
          ['get', '_color'],
        ],
        'fill-opacity': 0.78,
      }
    }
    if (mapMode === 'economy') {
      return {
        'fill-color': [
          'interpolate', ['linear'], ['get', '_gdp'],
          0, '#243B4A',
          20000, '#2F7A63',
          80000, '#4FBF87',
          200000, '#FFD978',
        ],
        'fill-opacity': 0.8,
      }
    }
    if (mapMode === 'intelligence') {
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_ai'], 1], '#A78BFA',
          ['==', ['get', '_mine'], 1], PLAYER_FILL,
          ['get', '_color'],
        ],
        'fill-opacity': 0.78,
      }
    }
    if (mapMode === 'fog') {
      // Fog-of-war: foreign owned land is dark; own territory and
      // unclaimed land stay legible. Mirrors FullMap's intel mode.
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_mine'], 1], PLAYER_FILL,
          ['==', ['get', '_countryId'], 0], '#1a2430',
          '#0a0d15',
        ],
        'fill-opacity': 0.85,
      }
    }
    if (mapMode === 'terrain') {
      // Terrain mode: country fills stay quiet so the province terrain
      // tints carry the read.
      return {
        'fill-color': '#1b2740',
        'fill-opacity': 0.35,
      }
    }
    if (mapMode === 'diplomacy') {
      // Relation colour per country; self is gold; unknown is neutral.
      // Built as a nested case over the relation map's known keys would
      // be huge, so we stamp the relation onto each feature's properties
      // once and read it here.
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_mine'], 1], PLAYER_FILL,
          ['has', '_rel'], ['get', '_relColor'],
          ['get', '_color'],
        ],
        'fill-opacity': 0.75,
      }
    }
    return countryFillExpression(0.82)
  }, [mapMode])

  const countryLinePaint = useMemo(() => ({
    'line-color': [
      'case',
      ['==', ['get', '_mine'], 1], '#FFE9A8',
      ['==', ['get', '_atWar'], 1], '#FF8A9B',
      'rgba(12, 32, 46, 0.85)',
    ],
    'line-width': ['interpolate', ['linear'], ['zoom'], 0, 0.7, 3, 1.2, 6, 2, 10, 3],
    'line-opacity': 0.9,
  }), [])

  const countryGlowPaint = useMemo(() => ({
    'line-color': MAP_COLORS.coastGlow,
    'line-width': ['interpolate', ['linear'], ['zoom'], 0, 2.5, 4, 5, 8, 9],
    'line-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.45, 6, 0.2, 10, 0.08],
    'line-blur': 3,
  }), [])

  const provinceFillPaint = useMemo(() => {
    const zoomFade = ['interpolate', ['linear'], ['zoom'], 1.6, 0, 2.6, 0.3, 4, 0.72, 6, 0.85]
    if (mapMode === 'terrain') {
      // Terrain mode: the terrain tint carries the read at full strength,
      // ownership recedes to the border line only.
      return {
        'fill-color': ['get', '_terrainColor'],
        'fill-opacity': zoomFade,
      }
    }
    if (mapMode === 'military') {
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_contested'], 1], '#FF5364',
          ['==', ['get', '_mine'], 1], '#F4C95D',
          ['>', ['get', '_garrison'], 0], '#FF8A5B',
          ['get', '_terrainColor'],
        ],
        'fill-opacity': zoomFade,
      }
    }
    if (mapMode === 'economy') {
      return {
        'fill-color': [
          'interpolate', ['linear'], ['get', '_resource'],
          0, '#243B4A', 8, '#2F7A63', 14, '#4FBF87', 20, '#FFD978',
        ],
        'fill-opacity': zoomFade,
      }
    }
    if (mapMode === 'logistics' || mapMode === 'infrastructure') {
      return {
        'fill-color': [
          'interpolate', ['linear'], ['get', '_resource'],
          0, '#1D3A4A', 10, '#2C6E8C', 18, '#22D3EE',
        ],
        'fill-opacity': zoomFade,
      }
    }
    if (mapMode === 'intelligence') {
      return {
        'fill-color': [
          'case',
          ['==', ['get', '_contested'], 1], '#FF5364',
          ['==', ['get', '_mine'], 1], '#F4C95D',
          ['==', ['get', '_owner'], 0], '#A78BFA',
          ['get', '_color'],
        ],
        'fill-opacity': zoomFade,
      }
    }
    return provinceFillExpression(zoomFade)
  }, [mapMode])

  const provinceGarrisonPaint = useMemo(() => ({
    'line-color': ['case', ['==', ['get', '_mine'], 1], '#FFD978', '#FF8A5B'],
    // Zero-width below z4: at world scale thousands of garrisoned cells
    // would otherwise stack into an orange haze over the whole map.
    'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0, 5, 1.6, 9, 2.6],
    'line-opacity': ['interpolate', ['linear'], ['zoom'], 4, 0, 5, 0.8, 9, 0.95],
    'line-dasharray': [2, 1.5],
  }), [])

  const provinceLinePaint = useMemo(() => ({
    'line-color': [
      'case',
      ['==', ['get', '_contested'], 1], '#FF5364',
      ['==', ['get', '_mine'], 1], '#FFD978',
      'rgba(190, 225, 245, 0.35)',
    ],
    'line-width': ['interpolate', ['linear'], ['zoom'], 0, 0, 4, 0, 6, 0.4, 8, 0.8, 11, 1.2],
    'line-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0, 4, 0, 6, 0.55, 8, 0.85, 11, 1],
  }), [])

  const countryLabelPaint = useMemo(() => ({
    'text-color': '#DCEBF5',
    'text-halo-color': 'rgba(4,18,30,0.95)',
    'text-halo-width': 1.5,
    'text-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0, 1.2, 0.75, 2, 1],
  }), [])

  const provinceLabelPaint = useMemo(() => ({
    'text-color': '#CFE3F0',
    'text-halo-color': 'rgba(4,18,30,0.95)',
    'text-halo-width': 1.1,
    'text-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0, 6, 0.5, 8, 1],
  }), [])

  const forceMarkerLayout = useMemo(() => ({
    'text-field': ['format', ['get', '_garrison'], { 'font-scale': 0.85 }],
    'text-font': ['Noto Sans Regular'],
    'text-size': ['interpolate', ['linear'], ['zoom'], 4, 9, 7, 11, 10, 13],
    'text-allow-overlap': false,
    'text-ignore-placement': true,
    'text-padding': 2,
  }), [])

  const forceMarkerPaint = useMemo(() => ({
    'text-color': ['case', ['==', ['get', '_mine'], 1], '#12182A', '#2A1005'],
    'text-halo-color': forceColorExpression(),
    'text-halo-width': 3.4,
    'text-halo-blur': 0.3,
    'text-opacity': [
      'interpolate', ['linear'], ['zoom'],
      3, ['case', ['==', ['get', '_mine'], 1], 1, 0],
      3.2, ['case', ['==', ['get', '_mine'], 1], 1, 0],
      4.2, 1,
    ],
  }), [])

  // ── Loading gate ────────────────────────────────────────────────────
  if (!mapData) {
    return (
      <div style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#071E2E' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 36, marginBottom: 12, animation: 'ncPulse 2s infinite' }}>🗺️</div>
          <div style={{ color: '#AFC4D0', fontFamily: "'Cinzel',serif", letterSpacing: '0.15em' }}>LOADING MAP...</div>
        </div>
      </div>
    )
  }

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      <style>{`
        .nc-map-tip{position:absolute;pointer-events:none;z-index:1000;background:rgba(5,10,18,0.92);backdrop-filter:blur(12px);border:1px solid rgba(244,201,93,0.2);border-radius:8px;padding:8px 12px;font-family:'Inter',sans-serif;font-size:12px;color:#F4F8FB;max-width:220px;transform:translate(-50%,-120%);margin-top:-8px;white-space:nowrap}
        .nc-map-tip .tt-name{font-weight:600;color:#F4C95D;margin-bottom:2px}
        .nc-map-tip .tt-admin{color:#718A99;font-size:10px;margin-top:2px}
        .nc-map-tip .tt-row{display:flex;align-items:center;gap:5px;margin-top:5px;font-size:10px;color:#C7D8E4;font-family:'Orbitron',sans-serif}
        .nc-map-tip .tt-swatch{width:9px;height:9px;border-radius:2px;display:inline-block;box-shadow:0 0 0 1px rgba(255,255,255,.25)}
        .nc-map-tip .tt-sep{color:#41586B}
        .nc-map-hud{position:absolute;bottom:20px;left:50%;transform:translateX(-50%);z-index:90;display:flex;gap:8px;align-items:center;background:rgba(5,10,18,0.85);backdrop-filter:blur(12px);border:1px solid rgba(42,90,112,0.3);border-radius:12px;padding:8px 16px}
        .nc-map-hud-item{display:flex;align-items:center;gap:6px;padding:4px 10px;border-radius:6px;font-size:12px;color:#AFC4D0}
        .nc-map-hud-val{font-family:'Orbitron',sans-serif;color:#F4C95D}
        .nc-proj-btn{display:flex;align-items:center;gap:5px;padding:6px 12px;border-radius:8px;border:1px solid rgba(42,90,112,0.4);background:rgba(5,10,18,0.85);backdrop-filter:blur(12px);color:#AFC4D0;font-family:'Cinzel',serif;font-size:10px;letter-spacing:0.1em;cursor:pointer;transition:all 0.2s}
        .nc-proj-btn:hover{border-color:rgba(244,201,93,0.5);color:#F4C95D}
        .nc-terrain-note{position:absolute;top:80px;right:16px;z-index:95;font-size:10px;color:#718A99;background:rgba(5,10,18,0.8);padding:4px 10px;border-radius:6px;font-style:italic}
      `}</style>

      <Map
        ref={mapRef}
        initialViewState={{ longitude: 12, latitude: 18, zoom: 1.75 }}
        onMove={evt => setViewState(evt.viewState)}
        onLoad={handleLoad}
        mapStyle={MAP_STYLE}
        onClick={handleClick}
        onMouseMove={handleMouseMove}
        attributionControl={false}
        minZoom={0.4}
        maxZoom={15}
        renderWorldCopies={false}
      >
        <NavigationControl position="top-right" showCompass={false} />
        <ScaleControl position="bottom-left" style={{ marginBottom: 96 }} />

        {/* ── Country aggregate layer (id-keyed from game state) ── */}
        <Source id="countries" type="geojson" data={countryGeoWithRelations} promoteId="id">
          <Layer id="country-glow" type="line" paint={countryGlowPaint} />
          <Layer id="player-halo" type="line"
            paint={{
              'line-color': PLAYER_FILL,
              'line-width': ['interpolate', ['linear'], ['zoom'], 0, 4, 4, 8, 8, 14],
              'line-opacity': ['case', ['==', ['get', '_mine'], 1], 0.6, 0],
              'line-blur': 6,
            }} />
          <Layer id="country-fills" type="fill" paint={countryFillPaint} />
          <Layer id="country-borders" type="line" paint={countryLinePaint} />
          <Layer id="country-labels" type="symbol"
            layout={{
              'text-field': '{_name}',
              'text-font': ['Noto Sans Regular'],
              'text-size': ['interpolate', ['linear'], ['zoom'], 0, 10, 3, 12, 5, 14, 8, 16],
              'text-transform': 'uppercase',
              'text-letter-spacing': 0.08,
              'text-max-width': 8,
            }}
            paint={countryLabelPaint}
          />
        </Source>

        {/* ── Province layer (id-keyed from game state) ── */}
        <Source id="provinces" type="geojson" data={provinceGeo} promoteId="_gid">
          <Layer id="province-fills" type="fill" paint={provinceFillPaint} />
          <Layer id="province-borders" type="line" paint={provinceLinePaint} />
          <Layer id="province-garrisons" type="line" paint={provinceGarrisonPaint} />
          <Layer id="province-labels" type="symbol"
            layout={{
              'text-field': '{_name}',
              'text-font': ['Noto Sans Regular'],
              'text-size': ['interpolate', ['linear'], ['zoom'], 5, 7, 7, 9, 10, 12],
              'text-max-width': 12,
            }}
            paint={provinceLabelPaint}
          />
          <Layer id="province-forces" type="symbol"
            layout={forceMarkerLayout}
            paint={forceMarkerPaint}
            filter={['>', ['get', '_garrison'], 0]}
          />
        </Source>

        {/* ── Operational overlay (player-scoped strategy payload) ── */}
        {visible.movements && (
          <Source id="movements" type="geojson" data={strategySources.movements}>
            <Layer id="movement-lines" type="line" paint={movementLinePaint()}
              layout={{ 'line-cap': 'round', 'line-join': 'round' }} />
          </Source>
        )}

        {visible.supply && (
          <Source id="supply" type="geojson" data={strategySources.supply}>
            <Layer id="supply-lines" type="line" paint={supplyLinePaint()}
              layout={{ 'line-cap': 'round' }} />
          </Source>
        )}

        {visible.fronts && (
          <Source id="fronts" type="geojson" data={strategySources.fronts}>
            <Layer id="front-lines" type="line" paint={frontLinePaint()}
              layout={{ 'line-cap': 'butt' }} />
          </Source>
        )}

        {visible.armies && (
          <Source id="armies" type="geojson" data={strategySources.armies}>
            <Layer id="army-dots" type="circle"
              paint={{
                'circle-radius': armyRadiusPaint(),
                'circle-color': armyColorPaint(),
                'circle-opacity': 0.9,
                'circle-stroke-color': '#0A1E30',
                'circle-stroke-width': 1.5,
              }} />
            <Layer id="army-counts" type="symbol"
              layout={{
                'text-field': ['to-string', ['get', 'total']],
                'text-font': ['Noto Sans Regular'],
                'text-size': ['interpolate', ['linear'], ['zoom'], 3, 9, 7, 11],
                'text-allow-overlap': true,
              }}
              paint={armyTextPaint()} />
          </Source>
        )}

        {visible.battles && (
          <Source id="battles" type="geojson" data={strategySources.battles}>
            <Layer id="battle-markers" type="circle"
              paint={{
                'circle-radius': ['interpolate', ['linear'], ['zoom'], 2, 4, 6, 7],
                'circle-color': battleColorPaint(),
                'circle-opacity': 0.35,
                'circle-stroke-color': battleColorPaint(),
                'circle-stroke-width': 2,
              }} />
            <Layer id="battle-ticks" type="symbol"
              layout={{
                'text-field': ['concat', '⚔ ', ['to-string', ['get', 'tick']]],
                'text-font': ['Noto Sans Regular'],
                'text-size': 10,
                'text-allow-overlap': true,
              }}
              paint={{ 'text-color': '#F3D9A0' }} />
          </Source>
        )}

        {visible.construction && (
          <Source id="construction" type="geojson" data={strategySources.construction}>
            <Layer id="construction-markers" type="circle"
              paint={{
                'circle-radius': 6,
                'circle-color': '#C9A25F',
                'circle-opacity': 0.85,
                'circle-stroke-color': '#0A1E30',
                'circle-stroke-width': 1.5,
              }} />
          </Source>
        )}

        {children}
      </Map>

      {/* ── 2D / 3D toggle ── */}
      <button className="nc-proj-btn" onClick={toggleProjection} style={{ position: 'absolute', top: 80, right: 64, zIndex: 100 }}>
        {projection === PROJECTION.GLOBE ? '🌐 GLOBE' : '🗺️ 2D'}
      </button>

      {/* Terrain fallback note when Mapterhorn is unreachable. */}
      {projection === PROJECTION.GLOBE && !terrainOk && (
        <div className="nc-terrain-note">terrain tiles unavailable — globe without relief</div>
      )}

      {/* ── Mode switcher ── */}
      {!hideModeBar && (
        <MapModeBar activeMode={mapMode} onModeChange={handleModeChange} />
      )}

      {/* ── Mode-specific overlays ── */}
      {mapMode === 'economy' && <EconomyOverlay country={playerCountry} isFa={false} />}
      {mapMode === 'military' && (
        <MilitaryOverlay country={playerCountry} isFa={false} onAttackPlan={() => setShowAttackPlanner(true)} />
      )}
      {mapMode === 'logistics' && <LogisticsOverlay country={playerCountry} isFa={false} />}
      {mapMode === 'intelligence' && <IntelligenceOverlay country={playerCountry} isFa={false} />}

      {/* ── Hover tooltip ── */}
      {hoveredFeature && (
        <div className="nc-map-tip" style={{ left: cursorPos.x, top: cursorPos.y }}>
          <div className="tt-name">{hoveredFeature.name}</div>
          {hoveredFeature.isProvince && hoveredProvinceState ? (
            <>
              {hoveredProvinceState.ownerId ? (
                <div className="tt-admin">{hoveredFeature.admin || 'Province'}</div>
              ) : (
                <div className="tt-admin" style={{ color: '#A78BFA' }}>Unclaimed</div>
              )}
              <div className="tt-row">
                <span className="tt-swatch" style={{ background: hoveredProvinceState.color }} />
                {hoveredProvinceState.terrainLabel}
                <span className="tt-sep">·</span>
                DEF ×{hoveredProvinceState.defenseMultiplier}
                {hoveredProvinceState.garrison > 0 && (
                  <>
                    <span className="tt-sep">·</span>
                    <span style={{ color: '#FF8A5B' }}>{hoveredProvinceState.garrison} troops</span>
                  </>
                )}
              </div>
            </>
          ) : (
            hoveredFeature.isProvince && hoveredFeature.admin && (
              <div className="tt-admin">{hoveredFeature.admin}</div>
            )
          )}
        </div>
      )}

      {/* ── Bottom HUD ── */}
      <div className="nc-map-hud">
        <div className="nc-map-hud-item">
          <span>{projection === PROJECTION.GLOBE ? '🌐' : '🌍'}</span>
          <span className="nc-map-hud-val" style={{ fontSize: 10 }}>
            ZOOM {Math.round(viewState.zoom)}
          </span>
        </div>
        <div className="nc-map-hud-item" style={{ borderLeft: '1px solid rgba(42,90,112,0.3)', paddingLeft: 12 }}>
          <span>📍</span>
          <span style={{ fontSize: 10, color: '#718A99' }}>
            {Math.abs(viewState.latitude).toFixed(1)}° {viewState.latitude >= 0 ? 'N' : 'S'},{' '}
            {Math.abs(viewState.longitude).toFixed(1)}° {viewState.longitude >= 0 ? 'E' : 'W'}
          </span>
        </div>
        {hoveredCountry && (
          <div className="nc-map-hud-item" style={{ borderLeft: '1px solid rgba(42,90,112,0.3)', paddingLeft: 12 }}>
            <span>🏴</span>
            <span style={{ fontSize: 10, color: '#F4C95D' }}>{hoveredCountry}</span>
          </div>
        )}
      </div>

      {/* ── Attribution (legally required) ── */}
      <Attribution items={ATTRIBUTION} />

      {/* ── Attack planner ── */}
      {showAttackPlanner && (
        <AttackPlanner
          country={playerCountry}
          countriesGeo={countryGeo}
          onClose={() => setShowAttackPlanner(false)}
          onConfirmAttack={(target, domain) => {
            console.log('Attack confirmed:', target, domain)
          }}
          isFa={false}
        />
      )}
    </div>
  )
}

export default StrategyMap
