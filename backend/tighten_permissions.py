"""
One-off: set explicit permission classes on country-private views.

Several of these already call `_get_owned_country`, which raises 403 on a
foreign country, so they were safe. This makes the requirement explicit
at the permission layer too, so the intent is readable and an
unauthenticated caller gets 401 rather than 403.

Views that are genuinely public (the world board, catalogues, rankings)
are deliberately left alone.
"""
import io
import os
import re
import sys

VIEWS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game", "views.py")

# Only these become IsAuthenticated. Everything else stays public on
# purpose: the map, the country roster, war/letter listings, catalogues.
PRIVATE = [
    "CountrySummaryView",
    "CountryInventoryView",
    "CountryInfraListView",
    "CountryDiplomacyView",
    "EquipmentShopView",
    "DiplomaticLetterListView",
    "AllianceMessagesView",
    "GetBattleView",
    "BattleReportView",
    "BattleEventsView",
]


def main():
    with io.open(VIEWS, encoding="utf-8") as fh:
        src = fh.read()

    changed, skipped = [], []
    for name in PRIVATE:
        pattern = re.compile(
            r"(class " + re.escape(name) + r"\(APIView\):.*?permission_classes\s*=\s*\[)"
            r"permissions\.AllowAny(\])",
            re.S,
        )
        new_src, count = pattern.subn(r"\1permissions.IsAuthenticated\2", src, count=1)
        if count:
            src = new_src
            changed.append(name)
        else:
            skipped.append(name)

    with io.open(VIEWS, "w", encoding="utf-8") as fh:
        fh.write(src)

    print(f"tightened: {len(changed)}")
    for n in changed:
        print(f"   OK  {n}")
    if skipped:
        print(f"already correct or not found: {len(skipped)}")
        for n in skipped:
            print(f"   --  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
