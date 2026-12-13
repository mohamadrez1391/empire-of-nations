"""Give every country a real starting force so the map has armies on it.

Without garrisons the military layer, the attack planner and the
province-attack flow all have nothing to show, and the map reads as a
plain political map. This seeds each country's capital province with a
garrison scaled from its military power, plus a handful of units held in
the national reserve.

Only countries with a real owner (players) and AI countries that own land
both get forces, so the world looks alive on turn one.

Usage:  python seed_forces.py [--world 1] [--rebuild]
"""
import argparse
import os
import sys

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from game.models import Country, Province, ProvinceForce, Unit  # noqa: E402
from game.services import UNIT_CATALOG  # noqa: E402

# The five unit types the map's military layer knows how to draw.
GARRISON_TYPES = ["infantry", "armor", "artillery", "fighter", "naval"]

# Naval troops only make sense on provinces that front the sea.
NAVAL_TERRAIN = {"coastal", "river_valley"}


def capital_of(country):
    """Pick the country's most defensible province as its capital.

    Prefer a high defence level, then a strong resource yield, so the
    capital is a sensible place to find a garrison rather than whichever
    row the database happened to return first.
    """
    provinces = list(
        Province.objects.filter(owner=country).order_by("-defense_level", "-resource_bonus")
    )
    return provinces[0] if provinces else None


def split_garrison(total):
    """Split a troop total across the five unit types, deterministically."""
    if total <= 0:
        return []
    weights = [0.40, 0.22, 0.16, 0.12, 0.10]
    out = []
    for unit_type, weight in zip(GARRISON_TYPES, weights):
        amount = int(total * weight)
        if amount > 0:
            out.append((unit_type, amount))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", type=int, default=1)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--min-troops", type=int, default=1200)
    parser.add_argument("--max-troops", type=int, default=24000)
    args = parser.parse_args()

    if args.rebuild:
        deleted, _ = ProvinceForce.objects.filter(
            country__world_id=args.world
        ).delete()
        print(f"cleared {deleted} existing force rows")

    countries = list(Country.objects.filter(world_id=args.world))
    print(f"countries: {len(countries)}")

    total_rows = 0
    total_troops = 0
    no_capital = []

    for country in countries:
        capital = capital_of(country)
        if capital is None:
            no_capital.append(country.name)
            continue

        # Scale the garrison from the country's declared military power,
        # clamped into a sane band so tiny and huge nations both look right.
        power = max(0, country.military_power or 0)
        if power <= 0:
            # No power figure yet: derive one from population so the
            # distribution is still proportional rather than uniform.
            power = country.population / 2000.0
        strength = int(power ** 0.5 * 40)
        troops = max(args.min_troops, min(args.max_troops, strength))

        rows = split_garrison(troops)
        for unit_type, amount in rows:
            # Naval troops need water; skip them inland.
            if unit_type == "naval" and capital.terrain not in NAVAL_TERRAIN:
                continue
            ProvinceForce.objects.update_or_create(
                country=country,
                province=capital,
                unit_type=unit_type,
                defaults={"quantity": amount},
            )
            total_rows += 1
            total_troops += amount

        # A small national reserve in the pool, not on the map.
        reserve = max(200, troops // 8)
        for unit_type in ("infantry", "armor"):
            unit, _ = Unit.objects.get_or_create(
                country=country, unit_type=unit_type, defaults={"quantity": 0}
            )
            unit.quantity += reserve
            unit.save(update_fields=["quantity"])

    print(f"garrison rows created : {total_rows}")
    print(f"troops on the map     : {total_troops:,}")
    if no_capital:
        print(f"countries with no province (skipped): {len(no_capital)}")
        print(f"    {no_capital[:12]}")

    # Show a few examples so the numbers can be sanity-checked.
    print("\nsample garrisons:")
    for country in countries[:6]:
        forces = ProvinceForce.objects.filter(country=country)
        if not forces:
            continue
        province = forces.first().province
        breakdown = ", ".join(
            f"{f.unit_type}×{f.quantity}" for f in forces
        )
        print(f"  {country.name[:20]:<22} {province.name[:20]:<22} {breakdown}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
