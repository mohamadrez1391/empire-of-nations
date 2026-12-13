"""Seed provinces from the Natural Earth map data into the database.

The game map is province-based, but the database shipped with countries
only, so nothing could be attacked, moved between or captured. This
script imports the 10m province polygons, attaches them to the right
country, derives terrain and resources, and builds the adjacency graph
that multi-hop movement and the attack planner rely on.

Adjacency is derived from real geometry: every polygon vertex is
rounded to a fixed grid and provinces that share a grid cell are linked.
That approximates shared borders without needing a topology library.

Usage:
    python seed_provinces.py [--world 1] [--rebuild] [--dry-run]
"""
import argparse
import json
import math
import os
import sys
from collections import defaultdict

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from django.db import transaction  # noqa: E402
from game.models import Country, Province, World  # noqa: E402

GEO_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "public", "map-data",
)

# Database country name -> Natural Earth 50m/10m name.
ALIASES = {
    "Britain": "United Kingdom",
    "Central African Republic": "Central African Rep.",
    "Czech Republic": "Czechia",
    "Dominican Republic": "Dominican Rep.",
    "Equatorial Guinea": "Eq. Guinea",
    "Eswatini": "eSwatini",
    "Ivory Coast": "C\u00f4te d'Ivoire",
    "Marshall Islands": "Marshall Is.",
    "Solomon Islands": "Solomon Is.",
    "South Sudan": "S. Sudan",
    "UAE": "United Arab Emirates",
    "USA": "United States of America",
    "French Guiana": "France",
}

# Major mountain ranges and high plateaus. Upland ground is defensible
# and slow to traverse, so getting this right matters for gameplay.
MOUNTAIN_BOXES = [
    (27, 34, 76, 95),      # Himalaya arc
    (30, 36, 80, 100),     # Tibetan plateau
    (-18, 5, -78, -66),    # Andes (tropical)
    (-40, -20, -72, -67),  # Andes (southern)
    (43, 49, 5, 16),       # Alps
    (42, 50, 65, 90),      # Tien Shan / Pamir
    (30, 50, 100, 122),    # Altai / Sayan highlands
    (42, 60, 130, 145),    # Sikhote-Alin / Kamchatka
    (30, 38, 40, 50),      # Zagros / Elburz
    (30, 37, 35, 40),      # Anatolian highlands
    (-10, 5, 28, 42),      # East African highlands
    (35, 45, 138, 146),    # Japanese Alps
    (-30, -22, 135, 145),  # Australian ranges
    (55, 70, 95, 125),     # Siberian highlands
    (60, 70, 5, 25),       # Scandinavian mountains
]

# Seas, gulfs and ocean basins are NOT guessed from boxes any more: a box
# covering the Mediterranean also covers all of Spain, France and Italy.
# Coastline is measured against the rasterised land mask instead, via
# fronts_water() below.

# Real arid regions, as (lat_min, lat_max, lon_min, lon_max) boxes. These
# are the major non-polar deserts; a province falling inside one is
# classified desert before the latitude band is consulted.
ARID_BOXES = [
    (15, 30, -17, 35),     # Sahara
    (15, 32, 34, 60),      # Arabian desert
    (35, 45, 75, 115),     # Gobi / Taklamakan
    (36, 42, 40, 63),      # Iranian plateau / Dasht-e Kavir
    (-26, -15, 14, 26),    # Kalahari
    (-24, -17, -70, -64),  # Atacama
    (-32, -19, 114, 146),  # Australian interior
    (-30, -15, 10, 25),    # Namib
    (5, 15, 45, 52),       # Horn of Africa
    (38, 48, 55, 75),      # Central Asia dry steppe
]

# Major river basins. Provinces inside these read as river valleys, which
# is where the population and the farms actually are.
RIVER_BOXES = [
    (20, 32, 30, 35),      # Nile
    (-4, 4, -74, -50),     # Amazon
    (22, 30, 80, 90),      # Ganges-Brahmaputra
    (28, 33, 108, 122),    # Yangtze
    (30, 40, -95, -85),    # Mississippi
    (44, 49, 13, 27),      # Danube
    (48, 56, 30, 50),      # Volga / Ob
    (23, 30, 90, 95),      # Bengal delta
    (-34, -24, 18, 32),    # Orange / Limpopo
    (31, 37, 35, 52),      # Tigris-Euphrates
]

# Terrain by climate band, keyed on |latitude|. Each band lists the
# candidates the deterministic hash chooses between.
TERRAIN_BY_LATITUDE = [
    (66, ["tundra", "tundra", "tundra"]),
    (58, ["forest", "forest", "grassland"]),
    (50, ["forest", "grassland", "plains"]),
    (45, ["grassland", "plains", "forest", "hills"]),
    (35, ["plains", "plains", "grassland", "hills", "forest"]),
    (25, ["grassland", "plains", "desert", "forest"]),
    (12, ["jungle", "jungle", "forest", "grassland"]),
    (0, ["jungle", "jungle", "forest"]),
]


def stable_unit(seed_text):
    """Deterministic value in [0, 1) derived from a string.

    Keeps terrain and resources stable across reseeds without storing a
    random seed anywhere.
    """
    h = 2166136261
    for ch in seed_text:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return (h % 100000) / 100000.0


def in_boxes(lat, lng, boxes):
    return any(
        lat_min <= lat <= lat_max and lon_min <= lng <= lon_max
        for lat_min, lat_max, lon_min, lon_max in boxes
    )


# ── Land mask ───────────────────────────────────────────────────────────────
# The rasterised land/ocean bitmap produced by build_land_mask.py, loaded
# lazily so --dry-run still works without it.

_MASK = {"data": None, "w": 0, "h": 0, "res": 0.25}
_MASK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "land_mask.bin")


def load_mask():
    if _MASK["data"] is not None:
        return _MASK
    if not os.path.exists(_MASK_PATH):
        return _MASK
    import struct

    with open(_MASK_PATH, "rb") as fh:
        width, height, _ = struct.unpack("<III", fh.read(12))
        _MASK["data"] = fh.read()
    _MASK["w"] = width
    _MASK["h"] = height
    return _MASK


def fronts_water(geometry, min_ocean=0.06, min_land=0.10):
    """True when a province's bounding box straddles a shoreline.

    Sampling the bbox is enough: a purely inland province has an almost
    entirely land bbox, while a coastal one contains a meaningful slice of
    ocean. Small provinces get their bbox padded by one cell so islands
    and peninsulas are not missed.
    """
    mask = load_mask()
    if not mask["data"]:
        return False

    box = bbox(geometry)
    if not box:
        return False

    res = mask["res"]
    pad = res
    minx, miny = box[0] - pad, box[1] - pad
    maxx, maxy = box[2] + pad, box[3] + pad

    col0 = max(0, int((minx + 180.0) / res))
    col1 = min(mask["w"] - 1, int((maxx + 180.0) / res))
    row0 = max(0, int((miny + 90.0) / res))
    row1 = min(mask["h"] - 1, int((maxy + 90.0) / res))
    if col1 < col0 or row1 < row0:
        return False

    data = mask["data"]
    width = mask["w"]
    land = ocean = 0
    for row in range(row0, row1 + 1):
        base = row * width
        for col in range(col0, col1 + 1):
            if data[base + col]:
                land += 1
            else:
                ocean += 1

    total = land + ocean
    if total == 0:
        return False
    return (ocean / total) >= min_ocean and (land / total) >= min_land


def pick_terrain(name, latitude, longitude, area, geometry=None):
    """Classify a province's terrain from its real position on Earth."""
    r = stable_unit(name or f"{latitude:.3f},{longitude:.3f}")
    abs_lat = abs(latitude)

    # Explicit relief first: a mountain range stays mountainous whatever
    # the climate band says.
    if in_boxes(latitude, longitude, MOUNTAIN_BOXES):
        return "mountain" if r > 0.3 else "hills"

    # Arid belts win over the climate band, then river valleys, so a
    # province in the Sahara reads as desert even at a temperate latitude.
    if in_boxes(latitude, longitude, ARID_BOXES):
        return "desert" if r > 0.22 else "plains"
    if in_boxes(latitude, longitude, RIVER_BOXES):
        return "river_valley"

    band = ["plains"]
    for limit, choices in TERRAIN_BY_LATITUDE:
        if abs_lat >= limit:
            band = choices
            break

    terrain = band[int(r * len(band)) % len(band)]

    # Relief: a slice of the temperate band is upland rather than flat.
    # The hills -> mountain step is deliberately rare; at 0.55 it turned
    # roughly half of all hills into peaks, which put mountain defence
    # bonuses on provinces as flat as Inner Mongolia.
    if terrain == "plains" and r > 0.82:
        terrain = "hills"
    elif terrain == "hills" and r > 0.86:
        terrain = "mountain"
    elif terrain == "grassland" and r > 0.93:
        terrain = "hills"

    # Wet lowlands near the equator and temperate coasts.
    if terrain == "jungle" and r > 0.82:
        terrain = "marsh"

    # Small polygons in the temperate band are administrative centres.
    if area < 0.35 and 20 < abs_lat < 55 and r > 0.87:
        return "urban"

    # Coastline is measured from the land mask, never guessed. Only flat
    # ground becomes coastal so mountains and cities keep their identity.
    if terrain in ("plains", "grassland") and geometry is not None:
        if fronts_water(geometry):
            return "coastal"

    return terrain


# Resource yield per terrain, used for Province.resource_bonus.
TERRAIN_RESOURCE = {
    "plains": 12.0,
    "grassland": 15.0,
    "forest": 10.0,
    "hills": 7.0,
    "mountain": 4.0,
    "desert": 3.0,
    "marsh": 5.0,
    "urban": 22.0,
    "coastal": 18.0,
    "river_valley": 20.0,
    "tundra": 2.0,
    "jungle": 9.0,
}


def rings_of(geometry):
    """Yield every linear ring in a Polygon / MultiPolygon."""
    gtype = geometry.get("type")
    coords = geometry.get("coordinates") or []
    if gtype == "Polygon":
        for ring in coords:
            yield ring
    elif gtype == "MultiPolygon":
        for polygon in coords:
            for ring in polygon:
                yield ring


def iter_points(geometry):
    for ring in rings_of(geometry):
        for point in ring:
            yield point


def bbox(geometry):
    xs, ys = [], []
    for x, y in iter_points(geometry):
        xs.append(x)
        ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def centroid(geometry):
    """Midpoint of the bounding box, returned as (longitude, latitude)."""
    box = bbox(geometry)
    if not box:
        return 0.0, 0.0
    minx, miny, maxx, maxy = box
    return (minx + maxx) / 2, (miny + maxy) / 2


def approximate_area(geometry):
    """Planar area in square degrees, good enough to rank province sizes."""
    total = 0.0
    for ring in rings_of(geometry):
        if len(ring) < 3:
            continue
        acc = 0.0
        for i in range(len(ring) - 1):
            x1, y1 = ring[i][0], ring[i][1]
            x2, y2 = ring[i + 1][0], ring[i + 1][1]
            acc += x1 * y2 - x2 * y1
        total += abs(acc) / 2.0
    return total


def load_provinces():
    path = os.path.join(GEO_DIR, "provinces-10m.geojson")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["features"]


def admin_of(props):
    for key in ("admin", "adm0_a3", "sovereignt", "country", "NAME"):
        value = props.get(key)
        if value:
            return str(value).strip()
    return ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", type=int, default=1)
    parser.add_argument("--rebuild", action="store_true",
                        help="delete existing provinces for the world first")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    world = World.objects.filter(pk=args.world).first()
    if world is None:
        print(f"world {args.world} not found")
        return 1

    print(f"world: {world.name!r} (id={world.id})")

    # Map every Natural Earth admin name onto a database country.
    countries = list(Country.objects.filter(world=world))
    by_name = {}
    for c in countries:
        by_name.setdefault(c.name, c)
        geo_name = ALIASES.get(c.name)
        if geo_name:
            by_name.setdefault(geo_name, c)
    print(f"countries: {len(countries)} (addressable by {len(by_name)} map names)")

    features = load_provinces()
    print(f"province polygons in map data: {len(features)}")

    if args.rebuild and not args.dry_run:
        Province.objects.filter(world=world).delete()
        print("existing provinces deleted")

    # ── Build province rows ───────────────────────────────────────────────
    created = 0
    skipped_no_country = 0
    per_country = defaultdict(int)

    # Grid index for adjacency: rounded vertex -> province ids touching it.
    GRID = 0.25  # degrees
    cell_owner = defaultdict(set)
    province_cells = {}

    for index, feature in enumerate(features):
        props = feature.get("properties") or {}
        admin = admin_of(props)
        country = by_name.get(admin)
        if country is None:
            skipped_no_country += 1
            continue

        geometry = feature.get("geometry") or {}
        if not geometry.get("coordinates"):
            continue

        name = (props.get("name") or "").strip() or f"Territory {index + 1}"
        lng, lat = centroid(geometry)
        # Keep latitudes inside the valid range; a polygon that wraps the
        # antimeridian can otherwise produce a midpoint far outside it.
        lat = max(-85.0, min(85.0, lat))
        lng = max(-180.0, min(180.0, lng))
        area = approximate_area(geometry)
        terrain = pick_terrain(name, lat, lng, area, geometry)

        box = bbox(geometry)
        width = int(round((box[2] - box[0]) * 8)) or 8
        height = int(round((box[3] - box[1]) * 8)) or 8

        if args.dry_run:
            created += 1
            per_country[country.name] += 1
            continue

        province = Province.objects.create(
            world=world,
            owner=country,
            name=name,
            x=int(round(lng * 8)),
            y=int(round(-lat * 8)),
            width=width,
            height=height,
            terrain=terrain,
            iso_code=(props.get("adm0_a3") or props.get("iso_a3") or "")[:10],
            resource_bonus=TERRAIN_RESOURCE.get(terrain, 8.0),
            defense_level=1 + int(area > 12) + int(area > 60),
        )
        created += 1
        per_country[country.name] += 1

        # Record the grid cells this province's vertices land in.
        cells = set()
        for x, y in iter_points(geometry):
            cells.add((int(math.floor(x / GRID)), int(math.floor(y / GRID))))
        # Guard against pathologically large provinces flooding the index.
        if len(cells) > 4000:
            cells = set(list(cells)[:4000])
        province_cells[province.id] = cells
        for cell in cells:
            cell_owner[cell].add(province.id)

    print(f"provinces created : {created}")
    print(f"skipped (no country match): {skipped_no_country}")
    print(f"countries with provinces   : {len(per_country)}")

    if args.dry_run:
        top = sorted(per_country.items(), key=lambda kv: -kv[1])[:8]
        print("largest:", top)
        return 0

    # ── Adjacency ─────────────────────────────────────────────────────────
    # Two provinces are neighbours when they touch the same grid cell.
    province_ids = list(province_cells)
    id_to_prov = {p.id: p for p in Province.objects.filter(id__in=province_ids)}
    links = set()

    for cell, owners in cell_owner.items():
        if len(owners) < 2 or len(owners) > 40:
            # A cell shared by dozens of provinces is a single point
            # (an island chain or a border corner), not a real frontier.
            continue
        ordered = sorted(owners)
        for i, a in enumerate(ordered):
            for b in ordered[i + 1:]:
                if a == b:
                    continue
                links.add((a, b))

    link_count = 0
    for a, b in links:
        pa, pb = id_to_prov.get(a), id_to_prov.get(b)
        if not pa or not pb:
            continue
        pa.neighbors.add(pb)
        link_count += 1

    print(f"adjacency links   : {link_count}")

    isolated = [
        p.name for p in Province.objects.filter(world=world, neighbors__isnull=True)
    ]
    print(f"isolated provinces: {len(isolated)}")

    terrain_counts = defaultdict(int)
    for p in Province.objects.filter(world=world).values_list("terrain", flat=True):
        terrain_counts[p] += 1
    print("terrain mix:", dict(sorted(terrain_counts.items(), key=lambda kv: -kv[1])))

    return 0


if __name__ == "__main__":
    sys.exit(main())
