"""Build a coarse land/ocean mask from the country polygons.

Used to decide which provinces actually front the sea. Guessing from
latitude/longitude boxes marks entire inland countries as coastal, so the
shoreline is instead rasterised from real geometry with a scanline fill.

The mask is written as a compact binary file so the province seeder does
not have to re-rasterise 242 country polygons on every run.

Usage:  python build_land_mask.py [--res 0.25]
"""
import argparse
import json
import os
import struct

GEO_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "public", "map-data",
)
OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "land_mask.bin"
)

COUNTRIES = os.path.join(GEO_DIR, "countries-50m.geojson")


def rings_of(geometry):
    gtype = geometry.get("type")
    coords = geometry.get("coordinates") or []
    if gtype == "Polygon":
        for ring in coords:
            yield ring
    elif gtype == "MultiPolygon":
        for polygon in coords:
            for ring in polygon:
                yield ring


def rasterize(features, res):
    """Scanline-fill every country polygon into a land bitmap."""
    width = int(round(360.0 / res))
    height = int(round(180.0 / res))
    mask = bytearray(width * height)

    def fill_ring(ring):
        if len(ring) < 3:
            return
        ys = [p[1] for p in ring]
        # Row 0 is latitude -90, row height-1 is +90.
        row_start = max(0, int((min(ys) + 90.0) / res))
        row_end = min(height - 1, int((max(ys) + 90.0) / res) + 1)
        n = len(ring)
        for row in range(row_start, row_end + 1):
            lat = (row * res) - 90.0
            xs = []
            for i in range(n):
                x1, y1v = ring[i][0], ring[i][1]
                x2, y2v = ring[(i + 1) % n][0], ring[(i + 1) % n][1]
                if (y1v <= lat < y2v) or (y2v <= lat < y1v):
                    t = (lat - y1v) / (y2v - y1v)
                    xs.append(x1 + t * (x2 - x1))
            if not xs:
                continue
            xs.sort()
            base = row * width
            # Even-odd fill: pairs of crossings bound the interior.
            for k in range(0, len(xs) - 1, 2):
                # Column 0 is longitude -180.
                ca = int((xs[k] + 180.0) / res)
                cb = int((xs[k + 1] + 180.0) / res)
                if ca < 0:
                    ca = 0
                if cb > width - 1:
                    cb = width - 1
                for col in range(ca, cb + 1):
                    mask[base + col] = 1

    for feature in features:
        for ring in rings_of(feature.get("geometry") or {}):
            fill_ring(ring)

    return mask, width, height


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--res", type=float, default=0.25)
    args = parser.parse_args()

    with open(COUNTRIES, encoding="utf-8") as fh:
        features = json.load(fh)["features"]

    mask, width, height = rasterize(features, args.res)
    land = sum(mask)
    total = width * height

    with open(OUT, "wb") as fh:
        fh.write(struct.pack("<III", width, height, 0))
        fh.write(bytes(mask))

    print(f"resolution      : {args.res} deg  ({width} x {height} cells)")
    print(f"land cells      : {land:,} / {total:,} ({100.0 * land / total:.1f}%)")
    print(f"mask written    : {OUT} ({os.path.getsize(OUT) / 1_048_576:.2f} MB)")


if __name__ == "__main__":
    main()
