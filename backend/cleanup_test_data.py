"""Remove throwaway fixtures left behind by the smoke/regression runs.

Keeps the real game world(s) and deletes worlds whose names match the
test naming patterns, plus orphaned test users.
"""
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from game.models import Country, Province, World  # noqa: E402

User = get_user_model()

TEST_PREFIXES = ("Smoke World", "Reg ", "T17", "A17", "F17", "Test World")
TEST_USERS = ("smoke_", "reg", "a17", "b17", "t17", "clm", "oth", "demo_")


def main():
    worlds = World.objects.all()
    keep, drop = [], []

    for w in worlds:
        if w.name.startswith(TEST_PREFIXES) or any(
            w.name.startswith(p) for p in TEST_PREFIXES
        ):
            drop.append(w)
        else:
            keep.append(w)

    print(f"Worlds: {worlds.count()} total -> keeping {len(keep)}, dropping {len(drop)}")
    for w in keep:
        print(f"  KEEP  id={w.id:<4} {w.name!r}  countries={w.countries.count()}  "
              f"provinces={Province.objects.filter(world=w).count()}")

    for w in drop:
        Province.objects.filter(world=w).delete()
        Country.objects.filter(world=w).delete()
        w.delete()

    if drop:
        print(f"  dropped: {[w.name for w in drop]}")

    # Test users, but only once they no longer own any country.
    stale = []
    for u in User.objects.all():
        if not any(u.username.startswith(p) for p in TEST_USERS):
            continue
        if Country.objects.filter(owner=u).exists():
            continue
        stale.append(u)

    for u in stale:
        u.delete()
    print(f"Users: removed {len(stale)} orphaned test account(s)")

    print("\nRemaining worlds:")
    for w in World.objects.all():
        print(f"  id={w.id:<4} {w.name!r} status={w.status} turn={w.turn} "
              f"countries={w.countries.count()} provinces={Province.objects.filter(world=w).count()}")


if __name__ == "__main__":
    main()
