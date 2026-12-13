"""Clean the Natural Earth GeoJSON files used by the map.

Two real defects in the current files:

1.  String properties are null-padded to the shapefile DBF field width,
    e.g. "Zimbabwe\\u0000\\u0000\\u0000\\u0000\\u0000". This corrupts every
    map label and breaks name-based lookups between the map and the
    database.

2.  Feature ids and a few numeric fields are missing or zeroed, so the
    client cannot join a polygon back to a game country.

This script rewrites both files with trimmed strings, stable ids and
normalised numeric values, keeping the original geometry untouched.

Usage:  python fix_map_data.py [--check]
"""
import json
import os
import sys

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "public", "map-data",
)

FILES = ("countries-50m.geojson", "provinces-10m.geojson")

# Natural Earth's field width padding uses NUL; some conversions also leave
# trailing spaces. Trim both, plus any stray control characters.
_STRIP = "\u0000"


def repair_mojibake(value):
    """Undo UTF-8 bytes that were decoded as Latin-1 or cp1252 upstream.

    The shapefile conversion double-encoded non-ASCII text, so
    "Côte d'Ivoire" arrived as "CÃ´te d'Ivoire", "Almería" as
    "AlmerÃ­a" and the Azerbaijani province "Şəki" as "ÅžÉ™ki".
    Re-encoding through a single-byte codec and decoding as UTF-8
    restores the original characters.

    Both latin-1 and cp1252 are tried because cp1252 owns the
    printable code points in 0x80-0x9F (ž, ™, …) that latin-1 maps to
    C1 controls, and a latin-1 encode raises on those.

    A genuine single-byte string fails the UTF-8 decode and is returned
    unchanged, so the repair can never corrupt valid text.
    """
    for codec in ("latin-1", "cp1252"):
        try:
            repaired = value.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if repaired != value:
            return repaired
    return value


def clean_value(value):
    if isinstance(value, str):
        cleaned = value.replace(_STRIP, "").strip()
        # Collapse any other control characters that survived conversion.
        cleaned = "".join(ch for ch in cleaned if ch >= " " or ch == "\n")
        return repair_mojibake(cleaned)
    return value


def clean_properties(props):
    if not isinstance(props, dict):
        return {}
    return {k: clean_value(v) for k, v in props.items()}


def fix_countries(doc):
    """Country polygons: one feature per sovereign state."""
    changed = 0
    features = []
    for index, feature in enumerate(doc.get("features", [])):
        props = clean_properties(feature.get("properties"))

        # A usable id is what lets the client match a clicked polygon to a
        # country row. Prefer the ISO-3 code, then ISO-2, then the name.
        iso3 = (props.get("iso_a3") or "").strip()
        iso2 = (props.get("iso_a2") or "").strip()
        name = (props.get("name") or "").strip()

        if iso3 and iso3 not in ("-99",):
            feature_id = iso3
        elif iso2 and iso2 not in ("-99",):
            feature_id = iso2
        elif name:
            feature_id = name
        else:
            feature_id = f"country-{index}"

        props["iso_a3"] = iso3
        props["iso_a2"] = iso2
        props["name"] = name
        # Normalised lookup key the client matches on.
        props["name_en"] = (props.get("name_en") or name).strip()
        props["admin"] = (props.get("admin") or name).strip()

        # Natural Earth stores 0 for "unknown" here; make that explicit so
        # the client can fall back to a computed centroid.
        for key in ("latitude", "longitude"):
            try:
                props[key] = float(props.get(key) or 0.0)
            except (TypeError, ValueError):
                props[key] = 0.0

        feature["id"] = feature_id
        feature["properties"] = props
        features.append(feature)
        changed += 1

    doc["features"] = features
    return changed


def fix_provinces(doc):
    """Province polygons: many features per country."""
    changed = 0
    features = []
    for index, feature in enumerate(doc.get("features", [])):
        props = clean_properties(feature.get("properties"))

        admin = (props.get("admin") or "").strip()
        name = (props.get("name") or "").strip()
        # Some provinces carry the country in different keys depending on
        # the resolution that was downloaded.
        for alt in ("adm0_a3", "admin", "sovereignt", "country"):
            if not admin and props.get(alt):
                admin = str(props[alt]).strip()
                break

        iso3 = (props.get("iso_a3") or props.get("adm0_a3") or "").strip()
        gn_id = str(props.get("gn_id") or props.get("hasc_id") or "").strip()

        if gn_id and gn_id not in ("-99", ""):
            feature_id = gn_id
        elif iso3:
            feature_id = f"{iso3}-{index}"
        else:
            feature_id = f"province-{index}"

        props["name"] = name
        props["admin"] = admin
        props["iso_a3"] = iso3

        feature["id"] = feature_id
        feature["properties"] = props
        features.append(feature)
        changed += 1

    doc["features"] = features
    return changed


def main():
    check_only = "--check" in sys.argv
    grand = 0

    for name in FILES:
        path = os.path.join(DATA_DIR, name)
        if not os.path.exists(path):
            print(f"  MISSING {name}")
            continue

        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)

        before = doc.get("features", [])
        padded = sum(
            1
            for f in before
            for v in (f.get("properties") or {}).values()
            if isinstance(v, str) and _STRIP in v
        )

        if name.startswith("countries"):
            count = fix_countries(doc)
        else:
            count = fix_provinces(doc)

        size_mb = os.path.getsize(path) / 1_048_576

        if check_only:
            still = 0
            mojibake = 0
            for f in doc["features"]:
                for v in (f.get("properties") or {}).values():
                    if not isinstance(v, str):
                        continue
                    if _STRIP in v:
                        still += 1
                    if repair_mojibake(v) != v:
                        mojibake += 1
            size_mb = os.path.getsize(path) / 1_048_576
            print(f"  {name}: {count} features, {size_mb:.2f}MB, "
                  f"padded={still}, mojibake={mojibake}")
            grand += still + mojibake
            continue

        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))

        new_size = os.path.getsize(path) / 1_048_576
        print(f"  {name}: {count} features cleaned, "
              f"{padded} padded strings -> 0, {size_mb:.2f}MB -> {new_size:.2f}MB")

    if check_only:
        print("CHECK ONLY — no files written."
              + (" Clean." if grand == 0 else f" {grand} problems remain."))
        return 1 if grand else 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
