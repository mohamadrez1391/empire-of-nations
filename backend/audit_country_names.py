"""Report how well the database country names line up with the map GeoJSON.

Run before seeding provinces so the alias table below stays accurate.
"""
import json
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from game.models import Country  # noqa: E402

GEO = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "frontend", "public", "map-data", "countries-50m.geojson",
)

# Database name -> Natural Earth 50m name, for the handful of countries whose
# naming differs between the game data and the map data.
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
    # French Guiana has no sovereign polygon in the 50m set; it folds into France.
    "French Guiana": "France",
}


def main():
    with open(GEO, encoding="utf-8") as fh:
        geo = json.load(fh)

    by_name = {f["properties"]["name"]: f for f in geo["features"]}
    names = set(by_name)

    db = list(Country.objects.filter(world_id=1).order_by("name"))
    print(f"database countries : {len(db)}")
    print(f"geojson polygons   : {len(geo['features'])}")

    exact = [c.name for c in db if c.name in names]
    aliased = [(c.name, ALIASES[c.name]) for c in db
               if c.name not in names and ALIASES.get(c.name) in names]
    missing = [c.name for c in db
               if c.name not in names and ALIASES.get(c.name) not in names]

    print(f"\nexact name match   : {len(exact)}")
    print(f"matched via alias  : {len(aliased)}")
    for db_name, geo_name in aliased:
        print(f"    {db_name:<28} -> {geo_name}")
    print(f"unmatched          : {len(missing)}")
    for name in missing:
        print(f"    {name}")

    print("\ngeojson countries with no database row (map will show them neutral):")
    db_names = {c.name for c in db} | set(ALIASES)
    orphans = sorted(n for n in names if n not in db_names)
    print(f"    {len(orphans)}: {orphans[:20]}")


if __name__ == "__main__":
    main()
