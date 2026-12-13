/**
 * Map configuration: colours, terrain source, style, attribution.
 *
 * Self-contained dark "strategic command" basemap. No API key, no tile
 * server required for the 2D view — all geometry arrives as React
 * <Source> components. The 3D globe optionally pulls Mapterhorn terrain
 * tiles (free, no key, terrarium encoding) for real elevation.
 */

// Mapterhorn: free public terrain tiles, terrarium encoding, 512px.
// Attribution link is legally required; see ATTRIBUTION below.
export const TERRAIN_SOURCE = {
  type: 'raster-dem',
  tiles: ['https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'],
  tileSize: 512,
  encoding: 'terrarium',
  maxzoom: 12,
  attribution:
    '<a href="https://mapterhorn.com/attribution" target="_blank" rel="noopener">© Mapterhorn</a>',
}

// Required attribution strings (OSM data used by Mapterhorn + any basemap).
export const ATTRIBUTION = [
  '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>',
  '<a href="https://mapterhorn.com/attribution" target="_blank" rel="noopener">© Mapterhorn</a>',
]

// Strategic country palette — mirrors backend game/worldmap.py
// _STRATEGIC_PALETTE so the client never disagrees with the server.
export const STRATEGIC_PALETTE = [
  '#4A6FA5', '#4C8C7A', '#8A7B4F', '#9C5F5F', '#6E6396', '#4A8395',
  '#96707F', '#8A8547', '#5B8A5F', '#5F7FA8', '#A8734F', '#4F8A84',
  '#7B6FA8', '#A35F6B', '#9C8A47', '#5F9470', '#6C74A8', '#4F8AB0',
  '#A86A78', '#7E9C4F', '#9A6FA8', '#B09A52', '#5C9C93', '#8E7BA8',
  '#5A7F8C', '#7D8C6A', '#94645C', '#5F7A93', '#8A7296', '#6E8C7A',
]

// Same formula as backend country_color(): (country_id - 1) % 30.
export function countryColor(countryId) {
  if (!countryId) return '#2A3F4E'
  return STRATEGIC_PALETTE[(countryId - 1) % STRATEGIC_PALETTE.length]
}

export const MAP_COLORS = {
  deepOcean: '#04121E',
  ocean: '#04121E',
  shelf: '#0A2436',
  land: '#24506B',
  landHover: '#2A5F7D',
  coastGlow: '#3E9AC4',
  playerCountry: '#F4C95D',
  playerBorder: '#FFD978',
  allyCountry: '#22D3EE',
  enemyCountry: '#FF5364',
  neutralCountry: '#24506B',
  selectedCountry: '#FFD978',
  provinceBorder: 'rgba(170, 215, 240, 0.30)',
  provinceBorderHover: 'rgba(255, 217, 120, 0.6)',
  provinceFill: 'rgba(90, 165, 205, 0.13)',
  provinceFillHover: 'rgba(34, 211, 238, 0.18)',
  provinceFillSelected: 'rgba(244, 201, 93, 0.22)',
  playerFill: '#F0B429',
  contestedFill: '#D64550',
  neutralLand: '#2A3F4E',
}

// Glyph endpoint — MapLibre refuses to render ANY symbol layer without
// one. Demotiles is free and keyless.
export const GLYPHS =
  'https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf'

// Self-contained dark strategic style. Every data source is supplied by
// React <Source> components inside StrategyMap; this file only carries
// the static background + glyphs declaration.
export const MAP_STYLE = {
  version: 8,
  name: 'Nationcraft Strategic',
  glyphs: GLYPHS,
  sources: {},
  layers: [
    {
      id: 'ocean',
      type: 'background',
      paint: { 'background-color': MAP_COLORS.deepOcean },
    },
    {
      id: 'ocean-shelf',
      type: 'background',
      paint: {
        'background-color': MAP_COLORS.shelf,
        'background-opacity': [
          'interpolate', ['linear'], ['zoom'],
          0, 0, 3, 0.35, 5, 0.15, 8, 0,
        ],
      },
    },
  ],
}

export const MAP_MODES = {
  POLITICAL: 'political',
  MILITARY: 'military',
  ECONOMY: 'economy',
  INFRASTRUCTURE: 'infrastructure',
  LOGISTICS: 'logistics',
  INTELLIGENCE: 'intelligence',
}

export const ZOOM_LEVELS = {
  WORLD: 2,
  CONTINENT: 3,
  COUNTRY: 5,
  PROVINCE: 7,
  CITY: 10,
}
