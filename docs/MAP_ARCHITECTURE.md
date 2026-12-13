# Nationcraft Map Architecture Research

## Executive Summary

After researching open-source map technologies and geographic datasets, the recommended architecture for Nationcraft's new map system is:

**MapLibre GL JS + Natural Earth GeoJSON data**

---

## Map Technology Comparison

### 1. MapLibre GL JS ✅ RECOMMENDED

| Aspect | Details |
|--------|---------|
| **License** | 3-Clause BSD (fully open source) |
| **GitHub Stars** | 10,839 |
| **Rendering** | GPU-accelerated WebGL vector tiles |
| **React Integration** | `react-maplibre` (official bindings) |
| **GeoJSON Support** | Native, excellent performance |
| **Custom Styling** | Full MapLibre Style Spec |
| **3D Support** | Terrain, globe mode |
| **Performance** | Optimized for large polygon counts |
| **Self-Hosting** | PMTiles for offline tiles |
| **Community** | Active, well-maintained |

**Proven in similar projects:**
- DomeBreak (real-time strategy missile game)
- Open Historia (AI-powered grand strategy)
- Multiple production mapping applications

### 2. Leaflet (Current Implementation)

| Aspect | Details |
|--------|---------|
| **License** | BSD-2-Clause |
| **Rendering** | Raster tiles, no GPU acceleration |
| **Performance** | Limited for many polygons |
| **Customization** | Limited for game aesthetics |

**Verdict:** Not suitable for grand-strategy game requirements.

### 3. OpenLayers

| Aspect | Details |
|--------|---------|
| **License** | BSD-2-Clause |
| **Focus** | Enterprise/GIS applications |
| **Bundle Size** | Large (300KB+) |
| **Learning Curve** | Steep |

**Verdict:** Too heavy and enterprise-focused for game use.

### 4. deck.gl

| Aspect | Details |
|--------|---------|
| **License** | MIT |
| **Focus** | Data visualization layers |
| **Base Map** | Requires separate map library |

**Verdict:** Can complement MapLibre but not replace it.

---

## Geographic Dataset Comparison

### 1. Natural Earth ✅ RECOMMENDED

| Aspect | Details |
|--------|---------|
| **License** | Public Domain (CC0) |
| **Scales** | 1:10m, 1:50m, 1:110m |
| **Countries** | 258 country polygons |
| **Provinces** | 4,500+ admin-1 divisions |
| **Format** | Shapefile, GeoJSON available |
| **Quality** | High cartographic quality |
| **Used By** | Many open-source projects |

**Data Available:**
- `ne_10m_admin_0_countries` - Country boundaries (4.7MB)
- `ne_10m_admin_1_states_provinces` - Province boundaries (14.2MB)
- `ne_50m_admin_0_countries` - Simplified countries (smaller)
- Disputed areas, boundaries, sovereignty data

### 2. OpenStreetMap

| Aspect | Details |
|--------|---------|
| **License** | ODbL (share-alike) |
| **Detail Level** | Very high |
| **Complexity** | Complex data structure |
| **Best For** | Real-world navigation |

**Verdict:** Too complex and detailed for game use. License requires share-alike.

---

## Architecture Decision

### Selected Stack

```
┌─────────────────────────────────────────────────────────┐
│                    Nationcraft Map                       │
├─────────────────────────────────────────────────────────┤
│  react-maplibre          │  React bindings              │
│  maplibre-gl-js          │  Core map library            │
│  Natural Earth GeoJSON   │  Country/province data       │
│  PMTiles (optional)      │  Self-hosted tiles           │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

```
Natural Earth Shapefiles
        ↓ (ogr2ogr conversion)
    GeoJSON files
        ↓ (stored locally)
    /public/map-data/
        ↓ (loaded by map)
    MapLibre GL JS
        ↓ (rendered)
    WebGL canvas
```

### File Structure

```
public/
  map-data/
    countries-10m.geojson      (4.7MB - country polygons)
    provinces-10m.geojson      (14.2MB - province polygons)
    countries-50m.geojson      (smaller fallback)
    provinces-50m.geojson      (smaller fallback)
```

---

## License Compliance

| Asset | License | Requirements |
|-------|---------|--------------|
| MapLibre GL JS | BSD-3-Clause | Attribution notice |
| Natural Earth | Public Domain (CC0) | None required (attribution appreciated) |
| react-maplibre | BSD-3-Clause | Attribution notice |

**Conclusion:** All assets are permissive. No copyleft requirements.

---

## Implementation Notes

### Performance Considerations

1. **Use 50m scale for overview** - Smaller file size, faster loading
2. **Use 10m scale for zoom** - Higher detail when zoomed in
3. **Simplify geometries** - Reduce vertex count for provinces
4. **Lazy load layers** - Only load visible layers
5. **Use PMTiles** - Efficient tiled access for large datasets

### Styling Capabilities

MapLibre supports:
- Fill color per feature (country ownership)
- Border styling (width, color, dash)
- Text labels (country names, cities)
- Icons/markers (factories, armies, bases)
- Hover effects (highlight on mouseover)
- Click interactions (province selection)
- Custom layers (attack routes, supply lines)
- 3D terrain (mountains, elevation)
- Animation (unit movement, battle effects)

### React Integration

```jsx
import { Map } from 'react-map-gl/maplibre'

function GameMap({ countries, provinces, onProvinceClick }) {
  return (
    <Map
      mapStyle="game-style.json"
      onClick={handleMapClick}
    >
      <Source type="geojson" data={countries}>
        <Layer id="countries" {...countryLayerStyle} />
      </Source>
      <Source type="geojson" data={provinces}>
        <Layer id="provinces" {...provinceLayerStyle} />
      </Source>
    </Map>
  )
}
```

---

## References

- MapLibre GL JS: https://maplibre.org/maplibre-gl-js/docs/
- react-maplibre: https://visgl.github.io/react-maplibre/docs
- Natural Earth: https://www.naturalearthdata.com/
- Natural Earth GeoJSON: https://github.com/martynafford/natural-earth-geojson
- DomeBreak (MapLibre game): https://github.com/bradley-t-t/domebreak
- Open Historia: https://github.com/sarthak-fleet/open-historia

---

*Research completed: Phase 1*
*Recommendation: Proceed with MapLibre GL JS + Natural Earth*
