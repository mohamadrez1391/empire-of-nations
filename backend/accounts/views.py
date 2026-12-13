"""Views for accounts app."""
from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.db.models import Q
from .serializers import (
    UserCreateSerializer, UserOutSerializer, UserProfileUpdateSerializer,
    PasswordChangeSerializer, UserAdminSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class = UserCreateSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserOutSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({'detail': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.check_password(password):
            return Response({'detail': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            return Response({'detail': 'Account is disabled'}, status=status.HTTP_403_FORBIDDEN)
        user.last_login = __import__('django.utils.timezone', fromlist=['now']).now()
        user.save(update_fields=['last_login'])
        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'token_type': 'bearer',
        })


class RefreshTokenView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'detail': 'Refresh token required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            refresh = RefreshToken(refresh_token)
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'token_type': 'bearer',
            })
        except Exception:
            return Response({'detail': 'Invalid refresh token'}, status=status.HTTP_401_UNAUTHORIZED)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserOutSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        return Response({'ok': True, 'message': 'Password changed successfully'})


class UserStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from game.models import Country, Building, Unit, CountryInfrastructure, World
        from game.infra_catalog import get_infra_item, get_infra_income, get_infra_approval

        countries = Country.objects.filter(owner=request.user)
        world_ids = countries.values_list('world_id', flat=True).distinct()
        wars = countries.filter(at_war=True).count()

        # Resource totals
        total_treasury = sum(c.treasury for c in countries)
        total_military = sum(c.military_power for c in countries)
        total_population = sum(c.population for c in countries)
        total_gdp = sum(c.gdp for c in countries)
        total_energy = sum(c.energy for c in countries)
        total_manpower = sum(c.manpower for c in countries)
        avg_approval = sum(c.public_approval for c in countries) / len(countries) if countries else 0
        avg_tech = sum(c.technology_level for c in countries) / len(countries) if countries else 0

        # Building & unit counts
        total_buildings = Building.objects.filter(country__in=countries).count()
        total_units = sum(u.quantity for u in Unit.objects.filter(country__in=countries))

        # Infrastructure
        infra = CountryInfrastructure.objects.filter(country__in=countries)
        total_infra = infra.count()
        infra_income = sum(i.daily_income for i in infra)
        infra_approval = sum(i.approval_bonus for i in infra)

        # Infrastructure breakdown
        infra_breakdown = {}
        for item in infra:
            cat = get_infra_item(item.infra_type)
            name = cat.get('name_en', item.infra_type) if cat else item.infra_type
            icon = cat.get('icon', '🏗️') if cat else '🏗️'
            key = item.infra_type
            if key not in infra_breakdown:
                infra_breakdown[key] = {'name': name, 'icon': icon, 'category': item.category, 'count': 0, 'daily_income': 0, 'approval': 0}
            infra_breakdown[key]['count'] += item.level
            infra_breakdown[key]['daily_income'] += item.daily_income
            infra_breakdown[key]['approval'] += item.approval_bonus

        return Response({
            'total_countries': countries.count(),
            'total_worlds': len(set(world_ids)),
            'total_wars': wars,
            'total_buildings': total_buildings,
            'total_units': total_units,
            'total_treasury': total_treasury,
            'total_military': total_military,
            'total_population': total_population,
            'total_gdp': total_gdp,
            'total_energy': total_energy,
            'total_manpower': total_manpower,
            'avg_approval': round(avg_approval, 1),
            'avg_tech': round(avg_tech, 1),
            'total_infra': total_infra,
            'infra_daily_income': infra_income,
            'infra_approval': round(infra_approval, 1),
            'infra_breakdown': list(infra_breakdown.values()),
            'countries': [
                {
                    'id': c.id, 'name': c.name, 'world_id': c.world_id,
                    'treasury': c.treasury, 'military_power': c.military_power,
                    'population': c.population, 'gdp': c.gdp,
                    'approval': c.public_approval, 'tech': c.technology_level,
                    'at_war': c.at_war, 'government_type': c.government_type,
                }
                for c in countries
            ],
        })


class UpdateLanguageView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request):
        lang = request.query_params.get('lang', '')
        if lang not in ('en', 'fa'):
            return Response({'detail': "Language must be 'en' or 'fa'"}, status=status.HTTP_400_BAD_REQUEST)
        request.user.language = lang
        request.user.save(update_fields=['language'])
        return Response({'ok': True, 'language': lang})


# ─── Admin Endpoints ───
class AdminUserListView(generics.ListAPIView):
    serializer_class = UserAdminSerializer
    permission_classes = [permissions.IsAdminUser]

    def get_queryset(self):
        qs = User.objects.all().order_by('-id')
        search = self.request.query_params.get('search', '')
        if search:
            qs = qs.filter(Q(username__icontains=search) | Q(email__icontains=search) | Q(display_name__icontains=search))
        return qs


class AdminUserDetailView(generics.RetrieveAPIView):
    serializer_class = UserAdminSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = User.objects.all()


class AdminToggleSuperuserView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def put(self, request, pk):
        user = User.objects.get(pk=pk)
        user.is_superuser = not user.is_superuser
        user.save(update_fields=['is_superuser'])
        return Response({'ok': True, 'is_superuser': user.is_superuser})


class AdminToggleActiveView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def put(self, request, pk):
        user = User.objects.get(pk=pk)
        user.is_active = not user.is_active
        user.save(update_fields=['is_active'])
        return Response({'ok': True, 'is_active': user.is_active})
