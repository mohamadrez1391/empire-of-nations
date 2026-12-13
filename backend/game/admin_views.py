"""Admin API views - full game management control."""
from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db.models import Count, Sum
from django.conf import settings
from .models import World, Country, LiveEvent, CombatLog
from .serializers import WorldSerializer, CountrySerializer, EventSerializer, CombatLogSerializer
from .premade import get_premade_countries


class AdminLoginView(APIView):
    """Separate admin login endpoint."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username', '')
        password = request.data.get('password', '')
        if username == settings.ADMIN_PANEL_USER and password == settings.ADMIN_PANEL_PASSWORD:
            from accounts.models import User
            user, created = User.objects.get_or_create(
                username='__admin_panel__',
                defaults={
                    'is_superuser': True,
                    'is_staff': True,
                    'display_name': 'Admin Panel',
                }
            )
            # Always ensure admin permissions
            user.is_staff = True
            user.is_superuser = True
            user.set_password(settings.ADMIN_PANEL_PASSWORD)
            user.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'is_admin': True,
            })
        return Response({'detail': 'Invalid admin credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class AdminWorldListView(APIView):
    """List and create worlds."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        worlds = World.objects.all().order_by('-created_at')
        data = []
        for w in worlds:
            countries = w.countries.all()
            owners = countries.filter(owner__isnull=False).count()
            data.append({
                'id': w.id,
                'name': w.name,
                'era': w.era,
                'status': w.status,
                'description': w.description,
                'max_players': w.max_players,
                'turn': w.turn,
                'speed': w.speed,
                'country_count': countries.count(),
                'occupied_count': owners,
                'created_at': w.created_at,
            })
        return Response(data)

    def post(self, request):
        serializer = WorldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class AdminWorldDetailView(APIView):
    """Update, delete a world."""
    permission_classes = [permissions.IsAdminUser]

    def put(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)
        for field in ['name', 'era', 'status', 'description', 'max_players', 'speed', 'game_start_hour', 'game_end_hour', 'hours_per_day', 'total_days']:
            if field in request.data:
                setattr(world, field, request.data[field])
        world.save()
        return Response(WorldSerializer(world).data)

    def delete(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)
        world.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminBulkCreateCountriesView(APIView):
    """Bulk create countries for a world."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)

        countries_data = request.data.get('countries', [])
        if not countries_data:
            return Response({'detail': 'No countries provided'}, status=status.HTTP_400_BAD_REQUEST)

        created = []
        for cdata in countries_data:
            country = Country.objects.create(
                world=world,
                name=cdata['name'],
                leader_name=cdata.get('leader_name', ''),
                government_type=cdata.get('government_type', 'republic'),
                population=cdata.get('population', 1000000),
                treasury=cdata.get('treasury', 10000),
                energy=cdata.get('energy', 500),
                manpower=cdata.get('manpower', 10000),
                gdp=cdata.get('gdp', 50000),
                technology_level=cdata.get('technology_level', 1),
                military_power=cdata.get('military_power', 0),
                influence=cdata.get('influence', 50),
                status='available',
            )
            created.append(CountrySerializer(country).data)

        return Response({'created': len(created), 'countries': created}, status=status.HTTP_201_CREATED)


class AdminCountryDetailView(APIView):
    """Edit or delete a country."""
    permission_classes = [permissions.IsAdminUser]

    def put(self, request, pk, cid):
        try:
            country = Country.objects.get(pk=cid, world_id=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)
        for field in ['name', 'leader_name', 'government_type', 'population', 'treasury',
                       'energy', 'manpower', 'gdp', 'technology_level',
                       'military_power', 'influence', 'status']:
            if field in request.data:
                setattr(country, field, request.data[field])
        country.save()
        return Response(CountrySerializer(country).data)

    def delete(self, request, pk, cid):
        try:
            country = Country.objects.get(pk=cid, world_id=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)
        country.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminAdvanceWorldView(APIView):
    """Advance a world's turn."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)
        from .services import advance_world
        result = advance_world(world)
        return Response(result)


class AdminSetWinnerView(APIView):
    """Set the winner of a world."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)
        country_id = request.data.get('country_id')
        if country_id:
            try:
                country = Country.objects.get(pk=country_id, world=world)
                world.status = 'completed'
                world.save()
                return Response({'ok': True, 'winner': country.name, 'world_status': 'completed'})
            except Country.DoesNotExist:
                return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)
        else:
            world.status = 'completed'
            world.save()
            return Response({'ok': True, 'world_status': 'completed'})


class AdminResetWorldView(APIView):
    """Reset a world's progress."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=status.HTTP_404_NOT_FOUND)
        world.turn = 0
        world.status = 'draft'
        world.save()
        world.countries.update(
            owner=None, status='available', at_war=False,
            war_exhaustion=0, public_approval=75.0, turn=0,
            treasury=1000000000, energy=500,
            manpower=10000, military_power=0, influence=50,
        )
        world.countries.filter(buildings__isnull=False).delete()
        world.countries.filter(units__isnull=False).delete()
        LiveEvent.objects.filter(world=world).delete()
        CombatLog.objects.filter(world=world).delete()
        return Response({'ok': True, 'message': 'World reset to draft'})


class AdminPremadeCountriesView(APIView):
    """Get premade country templates."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        era = request.query_params.get('era', 'modern')
        countries = get_premade_countries(era)
        return Response({'era': era, 'countries': countries})


class AdminStatsView(APIView):
    """Global admin stats."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        from accounts.models import User
        from django.db.models import Sum, Avg, Count
        from .models import Building, Unit, ResearchProject, Alliance, LiveEvent, CombatLog, DiplomaticLetter

        total_users = User.objects.exclude(username='__admin_panel__').count()
        active_users = User.objects.exclude(username='__admin_panel__').filter(is_active=True).count()
        total_worlds = World.objects.count()
        active_worlds = World.objects.filter(status='active').count()
        completed_worlds = World.objects.filter(status='completed').count()
        total_countries = Country.objects.count()
        available_countries = Country.objects.filter(status='available').count()
        occupied_countries = Country.objects.filter(owner__isnull=False).count()
        total_buildings = Building.objects.count()
        total_units = Unit.objects.aggregate(total=Sum('quantity'))['total'] or 0
        total_military = Country.objects.aggregate(total=Sum('military_power'))['total'] or 0
        total_treasury = Country.objects.aggregate(total=Sum('treasury'))['total'] or 0
        total_gdp = Country.objects.aggregate(total=Sum('gdp'))['total'] or 0
        total_population = Country.objects.aggregate(total=Sum('population'))['total'] or 0
        total_research = ResearchProject.objects.count()
        active_research = ResearchProject.objects.filter(is_active=True).count()
        total_alliances = Alliance.objects.count()
        total_events = LiveEvent.objects.count()
        total_battles = CombatLog.objects.count()
        total_letters = DiplomaticLetter.objects.count()
        avg_approval = Country.objects.aggregate(avg=Avg('public_approval'))['avg'] or 0
        avg_tech = Country.objects.aggregate(avg=Avg('technology_level'))['avg'] or 0
        countries_at_war = Country.objects.filter(at_war=True).count()

        return Response({
            'total_users': total_users,
            'active_users': active_users,
            'total_worlds': total_worlds,
            'active_worlds': active_worlds,
            'completed_worlds': completed_worlds,
            'total_countries': total_countries,
            'available_countries': available_countries,
            'occupied_countries': occupied_countries,
            'total_buildings': total_buildings,
            'total_units': total_units,
            'total_military_power': total_military,
            'total_treasury': int(total_treasury),
            'total_gdp': int(total_gdp),
            'total_population': total_population,
            'total_research': total_research,
            'active_research': active_research,
            'total_alliances': total_alliances,
            'total_events': total_events,
            'total_battles': total_battles,
            'total_letters': total_letters,
            'avg_approval': round(avg_approval, 1),
            'avg_tech': round(avg_tech, 1),
            'countries_at_war': countries_at_war,
        })


class AdminUsersView(APIView):
    """List all users with stats."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        from accounts.models import User
        users = User.objects.exclude(username__startswith='__').order_by('-id')
        data = []
        for u in users:
            countries = u.countries.all()
            data.append({
                'id': u.id,
                'username': u.username,
                'email': u.email,
                'display_name': u.display_name,
                'is_active': u.is_active,
                'is_superuser': u.is_superuser,
                'country_count': countries.count(),
                'countries': [{'id': c.id, 'name': c.name, 'world': c.world.name} for c in countries],
                'date_joined': u.date_joined,
                'last_login': u.last_login,
            })
        return Response(data)


class AdminEventsView(APIView):
    """All events across all worlds."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        events = LiveEvent.objects.select_related('world').order_by('-created_at')[:100]
        data = []
        for e in events:
            data.append({
                'id': e.id,
                'world_name': e.world.name,
                'category': e.category,
                'message': e.message,
                'created_at': e.created_at,
            })
        return Response(data)


class AdminWorldCountriesView(APIView):
    """List countries for a specific world (admin)."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request, pk):
        countries = Country.objects.filter(world_id=pk).select_related('owner')
        data = []
        for c in countries:
            data.append({
                'id': c.id,
                'name': c.name,
                'status': c.status,
                'leader_name': c.leader_name,
                'government_type': c.government_type,
                'population': c.population,
                'treasury': c.treasury,
                'energy': c.energy,
                'manpower': c.manpower,
                'gdp': c.gdp,
                'technology_level': c.technology_level,
                'military_power': c.military_power,
                'influence': c.influence,
                'owner_id': c.owner_id,
                'owner_username': c.owner.username if c.owner else None,
            })
        return Response(data)


# ══════════════════════════════════════════════════════════════════════════════
# MILITARY EQUIPMENT ADMIN
# ══════════════════════════════════════════════════════════════════════════════

class AdminEquipmentListView(APIView):
    """List all military equipment."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        from .models import MilitaryEquipment
        category = request.query_params.get('category', '')
        era = request.query_params.get('era', '')
        qs = MilitaryEquipment.objects.all()
        if category:
            qs = qs.filter(category=category)
        if era:
            qs = qs.filter(era=era)
        data = []
        for e in qs:
            data.append({
                'id': e.id, 'name': e.name, 'name_fa': e.name_fa,
                'category': e.category, 'price': e.price, 'power': e.power,
                'defense': e.defense, 'speed': e.speed, 'range_km': e.range_km,
                'quantity_per_purchase': e.quantity_per_purchase,
                'energy_cost': e.energy_cost, 'manpower_cost': e.manpower_cost,
                'description': e.description, 'description_fa': e.description_fa,
                'era': e.era, 'is_active': e.is_active,
            })
        return Response(data)

    def post(self, request):
        from .models import MilitaryEquipment
        serializer_data = request.data
        equipment = MilitaryEquipment.objects.create(
            name=serializer_data.get('name', ''),
            name_fa=serializer_data.get('name_fa', ''),
            category=serializer_data.get('category', 'infantry'),
            price=serializer_data.get('price', 100),
            power=serializer_data.get('power', 10),
            defense=serializer_data.get('defense', 0),
            speed=serializer_data.get('speed', 0),
            range_km=serializer_data.get('range_km', 0),
            quantity_per_purchase=serializer_data.get('quantity_per_purchase', 1),
            energy_cost=serializer_data.get('energy_cost', 0),
            manpower_cost=serializer_data.get('manpower_cost', 0),
            description=serializer_data.get('description', ''),
            description_fa=serializer_data.get('description_fa', ''),
            era=serializer_data.get('era', 'modern'),
            is_active=serializer_data.get('is_active', True),
        )
        return Response({'id': equipment.id, 'ok': True}, status=status.HTTP_201_CREATED)


class AdminEquipmentDetailView(APIView):
    """Update or delete military equipment."""
    permission_classes = [permissions.IsAdminUser]

    def put(self, request, pk):
        from .models import MilitaryEquipment
        try:
            equipment = MilitaryEquipment.objects.get(pk=pk)
        except MilitaryEquipment.DoesNotExist:
            return Response({'detail': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        for field in ['name', 'name_fa', 'category', 'price', 'power', 'defense', 'speed',
                       'range_km', 'quantity_per_purchase',
                       'energy_cost', 'manpower_cost', 'description', 'description_fa',
                       'era', 'is_active']:
            if field in request.data:
                setattr(equipment, field, request.data[field])
        equipment.save()
        return Response({'ok': True})

    def delete(self, request, pk):
        from .models import MilitaryEquipment
        try:
            equipment = MilitaryEquipment.objects.get(pk=pk)
        except MilitaryEquipment.DoesNotExist:
            return Response({'detail': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
        equipment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminBulkCreateEquipmentView(APIView):
    """Bulk create military equipment from preset list."""
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        from .models import MilitaryEquipment
        equipment_list = request.data.get('equipment', [])
        era = request.data.get('era', 'modern')
        created = 0
        for item in equipment_list:
            MilitaryEquipment.objects.update_or_create(
                name=item['name'],
                defaults={
                    'name_fa': item.get('name_fa', ''),
                    'category': item.get('category', 'infantry'),
                    'price': item.get('price', 100),
                    'power': item.get('power', 10),
                    'defense': item.get('defense', 0),
                    'speed': item.get('speed', 0),
                    'range_km': item.get('range_km', 0),
                    'quantity_per_purchase': item.get('quantity_per_purchase', 1),
                    'energy_cost': item.get('energy_cost', 0),
                    'manpower_cost': item.get('manpower_cost', 0),
                    'description': item.get('description', ''),
                    'description_fa': item.get('description_fa', ''),
                    'era': era,
                    'is_active': True,
                }
            )
            created += 1
        return Response({'created': created}, status=status.HTTP_201_CREATED)
