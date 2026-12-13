# Nationcraft Map Architecture

## 1. Map Library

| Component | Version | License |
|-----------|---------|---------|
| maplibre-gl | 5.x | BSD-3-Clause |
| react-map-gl | 8.x | MIT |
| @maplibre/maplibre-gl-geocoder | latest | BSD-3-Clause |

## 2. Geographic Data

### Countries

| Property | Value |
|----------|-------|
| **Source** | Natural Earth 50m Admin-0 Countries |
| **File** | `public/map-data/countries-50m.geojson` |
| **Features** | 242 country polygons |
| **Resolution** | 1:50,000,000 |
| **Identifier** | `id` = ISO A3 code (e.g., "USA", "GBR") |
| **Properties** | `name`, `name_en`, `iso_a2`, `iso_a3`, `admin` |
| **License** | Public Domain (CC0) |

### Provinces

| Property | Value |
|----------|-------|
| **Source** | Natural Earth 10m Admin-1 States/Provinces |
| **File** | `public/map-data/provinces-10m.geojson` |
| **Features** | 4,596 province polygons |
| **Unique Countries** | 253 |
| **Resolution** | 1:10,000,000 |
| **Identifier** | `iso_a3` (country) + `name` (province) |
| **Properties** | `name`, `admin`, `iso_a3`, `type`, `region`, `latitude`, `longitude` |
| **License** | Public Domain (CC0) |

## 3. Map Style Architecture

```
/testbed/map-styles/
  nationcraft-base.json    — Base style (ocean, land, borders)
  layers/
    political.js           — Country fills by ownership
    provinces.js           — Province boundaries
    military.js            — Army formations, fronts, units
    economy.js             — Factories, resources, infrastructure
    intelligence.js        — Fog of war, intel overlay
    logistics.js           — Supply routes, depots
```

## 4. Layer Architecture

```
Z-Order (bottom to top):
  0. Ocean/sea base
  1. Land base (terrain)
  2. Province fills (political mode)
  3. Province borders
  4. Country fills (political mode)
  5. Country borders
  6. Infrastructure layer (economy mode)
  7. Military layer (military mode)
  8. Markers/icons
  9. Labels
  10. Selection highlights
```

## 5. PMTiles Strategy

Not required for initial implementation. GeoJSON files are self-hosted and loaded directly.

Future optimization: Convert to PMTiles for:
- Faster initial load
- Tile-based streaming
- Reduced memory usage

## 6. Licensing/Attribution

All data is Public Domain (CC0). No attribution legally required.

Optional attribution:
```
Map data: Natural Earth (naturalearthdata.com)
Map rendering: MapLibre GL JS (maplibre.org)
```

## 7. Performance Strategy

- Use 50m scale for countries (smaller file)
- Use 10m scale for provinces (detail when zoomed)
- Memoize React components
- Keep high-frequency interactions in MapLibre
- Avoid React state for hover/mouseover
- Use layer visibility toggling

## 8. Fallback Strategy

If map fails to load:
- Show static country list
- Provide text-based navigation
- Log error for debugging

## 9. Why This Architecture

1. **MapLibre GL JS** — Proven in game projects (DomeBreak, Open Historia), GPU-accelerated, full styling control
2. **Natural Earth** — Public domain, clean polygons, both country and province data
3. **Self-hosted GeoJSON** — No API keys, no paid services, full offline capability
4. **react-map-gl** — Official React bindings with state management
