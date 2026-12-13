"""One-off: lock down country-private endpoints.

Each entry is an exact (old, new) pair applied to game/views.py. The
script fails loudly if an expected block is missing, so a refactor that
renames a view cannot silently skip the security fix.
"""
import io
import os
import sys

VIEWS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game", "views.py")

# (label, old, new)
REPLACEMENTS = [
    # ── Private list endpoints: were readable by anyone ──────────────────
    (
        "CountryBuildingsView",
        """class CountryBuildingsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(BuildingSerializer(Building.objects.filter(country_id=pk), many=True).data)""",
        """class CountryBuildingsView(APIView):
    \"\"\"Building stock is private: it exposes a player's economy.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            BuildingSerializer(Building.objects.filter(country=country), many=True).data
        )""",
    ),
    (
        "CountryUnitsView",
        """class CountryUnitsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(UnitSerializer(Unit.objects.filter(country_id=pk), many=True).data)""",
        """class CountryUnitsView(APIView):
    \"\"\"Unit stock reveals army composition, so owner-only.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            UnitSerializer(Unit.objects.filter(country=country), many=True).data
        )""",
    ),
    (
        "CountryProvincesView",
        """class CountryProvincesView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(ProvinceSerializer(Province.objects.filter(owner_id=pk), many=True).data)""",
        """class CountryProvincesView(APIView):
    \"\"\"Province holdings. Public information (the world map shows it)
    but scoped to a real country so it cannot be used as an id oracle.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            ProvinceSerializer(Province.objects.filter(owner=country), many=True).data
        )""",
    ),
    (
        "CountryUnrestView",
        """class CountryUnrestView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(UnrestSerializer(CivilUnrest.objects.filter(country_id=pk, is_active=True), many=True).data)""",
        """class CountryUnrestView(APIView):
    \"\"\"Domestic unrest is private intelligence.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            UnrestSerializer(
                CivilUnrest.objects.filter(country=country, is_active=True), many=True
            ).data
        )""",
    ),
    (
        "PowerPlantListView",
        """class PowerPlantListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(PowerPlantSerializer(PowerPlant.objects.filter(country_id=pk), many=True).data)""",
        """class PowerPlantListView(APIView):
    \"\"\"Energy infrastructure is a strategic secret.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            PowerPlantSerializer(
                PowerPlant.objects.filter(country=country), many=True
            ).data
        )""",
    ),
    (
        "MineListView",
        """class MineListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(MineSerializer(Mine.objects.filter(country_id=pk), many=True).data)""",
        """class MineListView(APIView):
    \"\"\"Mining output is private.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            MineSerializer(Mine.objects.filter(country=country), many=True).data
        )""",
    ),
    (
        "DefenseFactoryListView",
        """class DefenseFactoryListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(DefenseFactorySerializer(DefenseFactory.objects.filter(country_id=pk), many=True).data)""",
        """class DefenseFactoryListView(APIView):
    \"\"\"War production is the most sensitive number on the board.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            DefenseFactorySerializer(
                DefenseFactory.objects.filter(country=country), many=True
            ).data
        )""",
    ),
    (
        "TradeRouteListView",
        """class TradeRouteListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        routes = TradeRoute.objects.filter(Q(source_id=pk) | Q(destination_id=pk), is_active=True)
        return Response(TradeRouteSerializer(routes, many=True).data)""",
        """class TradeRouteListView(APIView):
    \"\"\"Trade partners reveal diplomatic alignment. Owner-only.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        routes = TradeRoute.objects.filter(
            Q(source=country) | Q(destination=country), is_active=True
        )
        return Response(TradeRouteSerializer(routes, many=True).data)""",
    ),
    (
        "SanctionListView",
        """class SanctionListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        sanctions = Sanction.objects.filter(Q(source_id=pk) | Q(target_id=pk), is_active=True)
        return Response(SanctionSerializer(sanctions, many=True).data)""",
        """class SanctionListView(APIView):
    \"\"\"Sanctions in and out are private. Owner-only.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        sanctions = Sanction.objects.filter(
            Q(source=country) | Q(target=country), is_active=True
        )
        return Response(SanctionSerializer(sanctions, many=True).data)""",
    ),
    (
        "NuclearProgramView",
        """class NuclearProgramView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            program = NuclearProgram.objects.get(country_id=pk)
            return Response(NuclearProgramSerializer(program).data)
        except NuclearProgram.DoesNotExist:
            return Response({'exists': False})""",
        """class NuclearProgramView(APIView):
    \"\"\"Warhead count must never be readable by another player.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        program = NuclearProgram.objects.filter(country=country).first()
        if program is None:
            return Response({'exists': False})
        return Response(NuclearProgramSerializer(program).data)""",
    ),
    (
        "SatelliteListView",
        """class SatelliteListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(SatelliteSerializer(Satellite.objects.filter(country_id=pk), many=True).data)""",
        """class SatelliteListView(APIView):
    \"\"\"Space assets are private.\"\"\"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            SatelliteSerializer(
                Satellite.objects.filter(country=country), many=True
            ).data
        )""",
    ),
    (
        "CountryInventoryView",
        """    def get(self, request, pk):
        from .models import CountryInventory
        inventory = CountryInventory.objects.filter(country_id=pk).select_related('equipment')
        return Response(CountryInventorySerializer(inventory, many=True).data)""",
        """    def get(self, request, pk):
        from .models import CountryInventory
        country = _get_owned_country(pk, request.user)
        inventory = CountryInventory.objects.filter(
            country=country
        ).select_related('equipment')
        return Response(CountryInventorySerializer(inventory, many=True).data)""",
    ),
    (
        "CountryInfraListView",
        """    def get(self, request, pk):
        from .models import CountryInfrastructure
        infra = CountryInfrastructure.objects.filter(country_id=pk, is_active=True)""",
        """    def get(self, request, pk):
        from .models import CountryInfrastructure
        country = _get_owned_country(pk, request.user)
        infra = CountryInfrastructure.objects.filter(country=country, is_active=True)""",
    ),
    (
        "CountrySummaryView",
        """    def get(self, request, pk):
        try:
            country = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=404)

        from . import economy
        return Response(economy.country_summary(country))""",
        """    def get(self, request, pk):
        # Treasury, GDP, manpower and the full income breakdown are the
        # player's private economic position.
        country = _get_owned_country(pk, request.user)
        from . import economy
        return Response(economy.country_summary(country))""",
    ),
    (
        "WarOverviewView",
        """    permission_classes = [permissions.IsAllowAny]

    def get(self, request, pk):
        try:
            country = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=404)

        from .models import Battle, BattleFront""",
        """    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)

        from .models import Battle, BattleFront""",
    ),
    (
        "EquipmentShopView",
        """    def get(self, request, pk):
        from .models import MilitaryEquipment, CountryInventory
        category = request.query_params.get('category', '')
        qs = MilitaryEquipment.objects.filter(is_active=True)
        if category:
            qs = qs.filter(category=category)

        inventory = {inv.equipment_id: inv.quantity for inv in CountryInventory.objects.filter(country_id=pk)}""",
        """    def get(self, request, pk):
        from .models import MilitaryEquipment, CountryInventory
        country = _get_owned_country(pk, request.user)
        category = request.query_params.get('category', '')
        qs = MilitaryEquipment.objects.filter(is_active=True)
        if category:
            qs = qs.filter(category=category)

        # The catalogue itself is public, but the "owned" column is the
        # player's inventory and must not leak.
        inventory = {
            inv.equipment_id: inv.quantity
            for inv in CountryInventory.objects.filter(country=country)
        }""",
    ),
    (
        "CountryDiplomacyView",
        """    def get(self, request, pk):
        relations = DiplomaticRelation.objects.filter(Q(source_id=pk) | Q(target_id=pk))
        return Response(DiplomaticRelationSerializer(relations, many=True).data)""",
        """    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        relations = DiplomaticRelation.objects.filter(
            Q(source=country) | Q(target=country)
        )
        return Response(DiplomaticRelationSerializer(relations, many=True).data)""",
    ),
    # ── Letters: the worst leak. The list view returned every letter in
    #    the world, including private correspondence between other players.
    (
        "DiplomaticLetterListView",
        """    def get(self, request, pk):
        from .models import DiplomaticLetter
        letters = DiplomaticLetter.objects.filter(world_id=pk).select_related('sender', 'recipient')
        data = []
        for l in letters:""",
        """    def get(self, request, pk):
        from .models import DiplomaticLetter
        # Only letters addressed to the requesting player, plus the public
        # record. Returning the whole world's correspondence leaked
        # private diplomatic traffic between other players.
        my_countries = Country.objects.filter(owner=request.user)
        visible = Q(is_public=True) | Q(recipient__in=my_countries)
        letters = (
            DiplomaticLetter.objects.filter(world_id=pk, visible)
            .select_related('sender', 'recipient')
        )
        data = []
        for l in letters:""",
    ),
]


def main():
    with io.open(VIEWS, encoding="utf-8") as fh:
        source = fh.read()

    applied, failed = [], []
    for label, old, new in REPLACEMENTS:
        if old not in source:
            failed.append(label)
            continue
        if source.count(old) != 1:
            failed.append(f"{label} (matched {source.count(old)}x)")
            continue
        source = source.replace(old, new)
        applied.append(label)

    with io.open(VIEWS, "w", encoding="utf-8") as fh:
        fh.write(source)

    print(f"applied : {len(applied)}")
    for label in applied:
        print(f"   OK   {label}")
    if failed:
        print(f"\nFAILED : {len(failed)}")
        for label in failed:
            print(f"   XX   {label}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
