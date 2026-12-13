"""Views for game app - DRF ViewSets."""
from rest_framework import viewsets, generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q, Count, Sum
from django.utils import timezone
from .models import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig,
    PowerPlant, Mine, DefenseFactory,
    TradeRoute, Sanction, NuclearProgram, Satellite,
    MilitaryEquipment, CountryInventory, CountryInfrastructure,
    War, Battle, BattleFront, BattleUnit, BattleDeployment,
    BattleEvent, BattleDamage, BattleCasualty, BattleSupply, BattleProvince,
    CommanderAssignment, Commander, DiplomaticDocument,
)
from .serializers import (
    WorldSerializer, CountrySerializer, ProvinceSerializer, BuildingSerializer,
    UnitSerializer, ResearchSerializer, AllianceSerializer,
    AllianceMessageSerializer, DiplomaticRelationSerializer, EventSerializer,
    CombatLogSerializer, MovementSerializer, UnrestSerializer, GlobalEventSerializer,
    VictoryConfigSerializer,
    PowerPlantSerializer, MineSerializer,
    DefenseFactorySerializer, TradeRouteSerializer, SanctionSerializer,
    NuclearProgramSerializer, SatelliteSerializer, CountryInventorySerializer,
    WarSerializer, BattleSerializer, BattleFrontSerializer, BattleUnitSerializer,
    BattleEventSerializer, BattleDamageSerializer, BattleCasualtySerializer,
)
from . import services
from .infra_catalog import get_infra_catalog, get_infra_item, get_infra_cost, get_infra_income, get_infra_approval


def _paginate(queryset, request):
    skip = int(request.query_params.get('skip', 0))
    limit = int(request.query_params.get('limit', 50))
    total = queryset.count()
    items = list(queryset[skip:skip + limit])
    return {"items": items, "total": total, "skip": skip, "limit": limit}


# ─── Worlds ───
class WorldListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = World.objects.all().order_by('-id')
        search = request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        data = _paginate(qs, request)
        data['items'] = WorldSerializer(data['items'], many=True).data
        return Response(data)

    def post(self, request):
        if not request.user.is_superuser:
            return Response({'detail': 'Only admins can create worlds'}, status=403)
        serializer = WorldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        world = serializer.save()
        return Response(WorldSerializer(world).data, status=201)


class WorldDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=404)
        return Response(WorldSerializer(world).data)


class WorldAdvanceView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=404)
        services.advance_world(world)
        return Response({'ok': True, 'new_turn': world.turn})


class WorldEventsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        limit = int(request.query_params.get('limit', 50))
        events = LiveEvent.objects.filter(world_id=pk).order_by('-created_at')[:limit]
        return Response(EventSerializer(events, many=True).data)


class WorldCombatLogsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        limit = int(request.query_params.get('limit', 50))
        logs = CombatLog.objects.filter(world_id=pk).order_by('-created_at')[:limit]
        return Response(CombatLogSerializer(logs, many=True).data)


# ─── Countries ───
class CountryListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Country.objects.all().order_by('-id')
        world_id = request.query_params.get('world_id')
        if world_id:
            qs = qs.filter(world_id=world_id)
        owner_id = request.query_params.get('owner_id')
        if owner_id:
            qs = qs.filter(owner_id=owner_id)
        search = request.query_params.get('search', '')
        if search:
            qs = qs.filter(name__icontains=search)
        data = _paginate(qs, request)
        data['items'] = CountrySerializer(data['items'], many=True).data
        return Response(data)

    def post(self, request):
        serializer = CountrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if Country.objects.filter(owner=request.user, world_id=request.data.get('world_id')).exists():
            return Response({'detail': 'You already have a country in this world'}, status=400)
        country = serializer.save(owner=request.user)
        return Response(CountrySerializer(country).data, status=201)


class CountryDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            country = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=404)
        return Response(CountrySerializer(country).data)


class CountryBuildingsView(APIView):
    """Building stock is private: it exposes a player's economy."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            BuildingSerializer(Building.objects.filter(country=country), many=True).data
        )


class CountryBuildView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        kind = request.data.get('kind')
        try:
            services.build_structure(country, kind)
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryUnitsView(APIView):
    """Unit stock reveals army composition, so owner-only."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            UnitSerializer(Unit.objects.filter(country=country), many=True).data
        )


class CountryRecruitView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.recruit_unit(country, request.data.get('unit_type'), request.data.get('quantity', 1))
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryTaxView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        rate = float(request.query_params.get('rate', 10))
        if rate < 5 or rate > 40:
            return Response({'detail': 'Rate must be 5-40'}, status=400)
        country.tax_rate = rate
        country.save(update_fields=['tax_rate'])
        return Response({'ok': True, 'tax_rate': rate})


class CountryResearchView(APIView):
    """Research progress is private: it exposes a technology advantage."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            ResearchSerializer(
                ResearchProject.objects.filter(country=country), many=True
            ).data
        )


class CountryResearchStartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.start_research(country, request.data.get('field'))
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryAttackView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        attacker = _get_owned_country(pk, request.user)
        try:
            defender = Country.objects.get(id=request.data.get('target_country_id'))
        except Country.DoesNotExist:
            return Response({'detail': 'Target not found'}, status=404)
        world = World.objects.get(id=attacker.world_id)
        result = services.launch_attack(attacker, defender, request.data.get('domain', 'land'), world.turn)
        return Response(result)


class CountryProvincesView(APIView):
    """Province holdings. Public information (the world map shows it)
    but scoped to a real country so it cannot be used as an id oracle."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            ProvinceSerializer(Province.objects.filter(owner=country), many=True).data
        )


class CountryForcesView(APIView):
    """Where the player's armies are stationed. Private to the owner."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        forces = ProvinceForce.objects.filter(country=country).select_related('province')
        return Response([{
            'province_id': f.province_id,
            'province_name': f.province.name if f.province else None,
            'terrain': f.province.terrain if f.province else None,
            'unit_type': f.unit_type,
            'quantity': f.quantity,
        } for f in forces])


class CountryDeployView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.deploy_units(country, int(request.query_params['province_id']),
                request.query_params['unit_type'], int(request.query_params['quantity']))
            return Response({'ok': True})
        except (ValueError, KeyError) as e:
            return Response({'detail': str(e)}, status=400)


class CountryMovementsView(APIView):
    """Armies in transit. Reveals plans, so owner-only."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            MovementSerializer(
                ArmyMovement.objects.filter(country=country), many=True
            ).data
        )


class CountryMovementCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.create_movement(country, request.data['from_province_id'],
                request.data['to_province_id'], request.data['unit_type'], request.data['quantity'])
            return Response({'ok': True})
        except (ValueError, KeyError) as e:
            return Response({'detail': str(e)}, status=400)


# ─── Alliance ───
class AllianceListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Alliance.objects.all()
        world_id = request.query_params.get('world_id')
        if world_id:
            qs = qs.filter(world_id=world_id)
        return Response(AllianceSerializer(qs, many=True).data)


class CountryAllianceCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            alliance = services.create_alliance(country, request.data['name'], request.data.get('description', ''))
            return Response({'ok': True, 'alliance_id': alliance.id})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryAllianceJoinView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            alliance = Alliance.objects.get(id=request.data['alliance_id'])
            services.join_alliance(country, alliance)
            return Response({'ok': True})
        except (Alliance.DoesNotExist, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


class CountryAllianceLeaveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.leave_alliance(country)
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryAllianceDisbandView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.disband_alliance(country)
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class AllianceMessagesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, alliance_id):
        if not AllianceMembership.objects.filter(country_id=pk, alliance_id=alliance_id).exists():
            return Response({'detail': 'Not a member'}, status=403)
        limit = int(request.query_params.get('limit', 50))
        msgs = AllianceMessage.objects.filter(alliance_id=alliance_id).order_by('-created_at')[:limit]
        return Response(AllianceMessageSerializer(msgs, many=True).data)

    def post(self, request, pk, alliance_id):
        if not AllianceMembership.objects.filter(country_id=pk, alliance_id=alliance_id).exists():
            return Response({'detail': 'Not a member'}, status=403)
        try:
            country = Country.objects.get(id=pk)
            services.send_alliance_message(country, request.data['message'])
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ─── Diplomacy ───
class CountryDiplomacyView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        relations = DiplomaticRelation.objects.filter(
            Q(source=country) | Q(target=country)
        )
        return Response(DiplomaticRelationSerializer(relations, many=True).data)


class CountryDiplomacyProposeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            services.propose_relation(country, request.data['target_country_id'], request.data.get('relation_type', 'peace'))
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryDiplomacyRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, pk, relation_id):
        country = _get_owned_country(pk, request.user)
        accept = request.query_params.get('accept', 'true').lower() == 'true'
        try:
            services.respond_relation(country, relation_id, accept)
            return Response({'ok': True})
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class CountryDiplomacyRemoveView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk, relation_id):
        country = _get_owned_country(pk, request.user)
        try:
            relation = DiplomaticRelation.objects.get(id=relation_id)
            if relation.source_id != pk and relation.target_id != pk:
                return Response({'detail': 'Not your relation'}, status=403)
            relation.delete()
            return Response({'ok': True})
        except DiplomaticRelation.DoesNotExist:
            return Response({'detail': 'Not found'}, status=404)


# ─── Unrest ───
class CountryUnrestView(APIView):
    """Domestic unrest is private intelligence."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            UnrestSerializer(
                CivilUnrest.objects.filter(country=country, is_active=True), many=True
            ).data
        )


class CountryUnrestSuppressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, unrest_id):
        country = _get_owned_country(pk, request.user)
        try:
            result = services.suppress_unrest(country, unrest_id)
            return Response(result)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ─── Global Events ───
class WorldGlobalEventsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        return Response(GlobalEventSerializer(GlobalEvent.objects.filter(world_id=pk, is_active=True), many=True).data)


# ─── Victory ───
class WorldVictoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            config = VictoryConfig.objects.get(world_id=pk)
            return Response(VictoryConfigSerializer(config).data)
        except VictoryConfig.DoesNotExist:
            return Response({'configured': False})


class WorldVictoryConfigView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        config, created = VictoryConfig.objects.get_or_create(world_id=pk)
        return Response({'ok': True, 'config_id': config.id})


# ─── Helper ───
def _get_owned_country(country_id, user):
    try:
        country = Country.objects.get(id=country_id)
    except Country.DoesNotExist:
        from rest_framework.exceptions import NotFound
        raise NotFound('Country not found')
    if country.owner_id != user.id and not user.is_superuser:
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied('Not your country')
    return country


# ─── Claim Country ───
class CountryClaimView(APIView):
    """Claim an available country in a world."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            country = Country.objects.select_related('world').get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)

        if country.status != 'available':
            return Response({'detail': 'Country is not available'}, status=status.HTTP_400_BAD_REQUEST)

        if country.world.status != 'active':
            return Response({'detail': 'World is not active'}, status=status.HTTP_400_BAD_REQUEST)

        existing = Country.objects.filter(world=country.world, owner=request.user).exists()
        if existing:
            return Response({'detail': 'You already have a country in this world'}, status=status.HTTP_400_BAD_REQUEST)

        country.owner = request.user
        country.status = 'taken'
        country.save()

        return Response(CountrySerializer(country).data)


class CountryReleaseView(APIView):
    """Release/abandon your country (resets to available)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            country = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)

        if country.owner_id != request.user.id:
            return Response({'detail': 'Not your country'}, status=status.HTTP_403_FORBIDDEN)

        country.owner = None
        country.status = 'available'
        country.save()
        return Response({'ok': True})


class CountryBuyItemView(APIView):
    """Buy an item (building/unit) from the admin shop."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            country = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)

        if country.owner_id != request.user.id:
            return Response({'detail': 'Not your country'}, status=status.HTTP_403_FORBIDDEN)

        item_type = request.data.get('item_type', '')
        item_key = request.data.get('item_key', '')
        quantity = int(request.data.get('quantity', 1))

        PRICES = {
            'building': {'factory': 5000, 'power_plant': 4000, 'refinery': 6000, 'barracks': 3000, 'research_center': 7000, 'port': 5000, 'airport': 8000},
            'unit': {'infantry': 100, 'armor': 300, 'artillery': 250, 'fighter': 500, 'naval': 400},
        }

        if item_type not in PRICES or item_key not in PRICES[item_type]:
            return Response({'detail': 'Invalid item'}, status=status.HTTP_400_BAD_REQUEST)

        cost = PRICES[item_type][item_key] * quantity
        if country.treasury < cost:
            return Response({'detail': f'Not enough treasury (need ${cost}, have ${int(country.treasury)})'}, status=status.HTTP_400_BAD_REQUEST)

        country.treasury -= cost

        if item_type == 'building':
            building, created = Building.objects.get_or_create(country=country, kind=item_key, defaults={'quantity': 0})
            building.quantity += quantity
            building.save()
            country.military_power += quantity * 10 if item_key in ('barracks', 'airport') else 0
        elif item_type == 'unit':
            unit, created = Unit.objects.get_or_create(country=country, unit_type=item_key, defaults={'quantity': 0})
            unit.quantity += quantity
            unit.save()
            POWER = {'infantry': 5, 'armor': 20, 'artillery': 15, 'fighter': 30, 'naval': 25}
            country.military_power += POWER.get(item_key, 5) * quantity

        country.save()
        return Response({
            'ok': True,
            'treasury': country.treasury,
            'military_power': country.military_power,
        })


# ─── Diplomatic Chamber ───
class DiplomaticChamberView(APIView):
    """Everything the chamber needs to draw its first frame.

    Partners, both document feeds and the open counts in one request, so
    the cinematic entrance never waits on a second round trip.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from . import diplomacy
        from .permissions import owned_country

        try:
            country = owned_country(pk, request.user)
        except (Country.DoesNotExist, PermissionDenied):
            return Response(
                {'detail': 'Country not found or not yours.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(diplomacy.chamber_payload(country))


class DiplomaticDocumentListView(APIView):
    """The document history: sent, received, and public records."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from . import diplomacy
        from .permissions import owned_country

        try:
            country = owned_country(pk, request.user)
        except (Country.DoesNotExist, PermissionDenied):
            return Response(
                {'detail': 'Country not found or not yours.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        kind = request.query_params.get('kind')
        if kind not in (None, '', 'negotiation', 'statement'):
            return Response(
                {'detail': 'kind must be negotiation or statement.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response([
            diplomacy.document_payload(d, country)
            for d in diplomacy.visible_documents(country, kind=kind or None)
        ])


class DiplomaticNegotiationCreateView(APIView):
    """Place a negotiation on the table."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        from . import diplomacy
        from .permissions import owned_country

        try:
            country = owned_country(pk, request.user)
        except (Country.DoesNotExist, PermissionDenied):
            return Response(
                {'detail': 'Country not found or not yours.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        recipient_id = request.data.get('recipient_id')
        recipient = None
        if recipient_id is not None:
            try:
                recipient = Country.objects.get(
                    id=int(recipient_id), world_id=country.world_id
                )
            except (Country.DoesNotExist, TypeError, ValueError):
                return Response(
                    {'detail': 'That nation is not in your world.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            document = diplomacy.create_negotiation(
                sender=country,
                recipient=recipient,
                subject=request.data.get('subject', ''),
                body=request.data.get('body', ''),
                terms=request.data.get('terms', []),
                location=request.data.get('location', ''),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            diplomacy.document_payload(document, country),
            status=status.HTTP_201_CREATED,
        )


class DiplomaticStatementCreateView(APIView):
    """Publish or send an official statement."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        from . import diplomacy
        from .permissions import owned_country

        try:
            country = owned_country(pk, request.user)
        except (Country.DoesNotExist, PermissionDenied):
            return Response(
                {'detail': 'Country not found or not yours.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        recipient = None
        recipient_id = request.data.get('recipient_id')
        if recipient_id not in (None, '', 'broadcast'):
            try:
                recipient = Country.objects.get(
                    id=int(recipient_id), world_id=country.world_id
                )
            except (Country.DoesNotExist, TypeError, ValueError):
                return Response(
                    {'detail': 'That nation is not in your world.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # A directed statement is private to both parties; anything else
        # goes out to the whole world.
        is_public = request.data.get('is_public')
        if is_public is None:
            is_public = recipient is None
        else:
            is_public = str(is_public).lower() not in ('false', '0', 'no')

        try:
            document = diplomacy.create_statement(
                sender=country,
                subject=request.data.get('subject', ''),
                body=request.data.get('body', ''),
                location=request.data.get('location', ''),
                is_public=is_public,
                recipient=recipient,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            diplomacy.document_payload(document, country),
            status=status.HTTP_201_CREATED,
        )


class DiplomaticDocumentDetailView(APIView):
    """Read one document, and answer or withdraw it where permitted."""
    permission_classes = [permissions.IsAuthenticated]

    def _resolve(self, request, document_id):
        """Return (country, document) or raise to be caught by the caller.

        Visibility is the same rule as the history feed: your documents,
        plus public records. A negotiation between two other players is
        a 404 here, not a 403 — its existence is itself private.
        """
        from . import diplomacy
        from .permissions import active_world_for

        doc = (
            DiplomaticDocument.objects
            .select_related('sender', 'recipient', 'world')
            .filter(id=document_id)
            .first()
        )
        if doc is None:
            raise Country.DoesNotExist

        countries = Country.objects.filter(owner=request.user, world=doc.world)
        if doc.recipient_id is not None:
            countries = countries | Country.objects.filter(
                id=doc.recipient_id, owner=request.user
            )
        if doc.sender_id is not None:
            countries = countries | Country.objects.filter(
                id=doc.sender_id, owner=request.user
            )

        for country in countries.distinct():
            if country.id == doc.sender_id or country.id == doc.recipient_id:
                return country, doc
            if doc.is_public and country.world_id == doc.world_id:
                return country, doc
        raise Country.DoesNotExist

    def get(self, request, document_id):
        from . import diplomacy
        try:
            country, doc = self._resolve(request, document_id)
        except Country.DoesNotExist:
            return Response(
                {'detail': 'Document not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(diplomacy.document_payload(doc, country))

    def post(self, request, document_id):
        from . import diplomacy
        try:
            country, doc = self._resolve(request, document_id)
        except Country.DoesNotExist:
            return Response(
                {'detail': 'Document not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        action = request.data.get('action')

        if action == 'respond':
            accept = str(request.data.get('accept', '')).lower() in (
                'true', '1', 'yes', 'accept', 'accepted',
            )
            try:
                diplomacy.respond_to_document(
                    doc, country, accept,
                    response_body=request.data.get('response_body', ''),
                )
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        elif action == 'withdraw':
            try:
                diplomacy.withdraw_document(doc, country)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(
                {'detail': "action must be 'respond' or 'withdraw'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(diplomacy.document_payload(doc, country))


# ─── Diplomatic Letters (legacy) ───
class DiplomaticLetterListView(APIView):
    """List diplomatic letters for a world."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from .models import DiplomaticLetter
        # Only letters addressed to the requesting player, plus the public
        # record. Returning the whole world's correspondence leaked
        # private diplomatic traffic between other players.
        my_countries = Country.objects.filter(owner=request.user)
        visible = Q(is_public=True) | Q(recipient__in=my_countries)
        letters = (
            DiplomaticLetter.objects
            .filter(Q(world_id=pk) & visible)
            .select_related('sender', 'recipient')
        )
        data = []
        for l in letters:
            data.append({
                'id': l.id,
                'sender_name': l.sender.name,
                'recipient_name': l.recipient.name if l.recipient else None,
                'letter_type': l.letter_type,
                'subject': l.subject,
                'body': l.body,
                'location': l.location,
                'is_read': l.is_read,
                'is_public': l.is_public,
                'created_at': l.created_at,
            })
        return Response(data)


class DiplomaticLetterSendView(APIView):
    """Send a diplomatic letter."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        from .models import DiplomaticLetter
        try:
            sender = Country.objects.get(pk=pk)
        except Country.DoesNotExist:
            return Response({'detail': 'Country not found'}, status=status.HTTP_404_NOT_FOUND)

        if sender.owner_id != request.user.id:
            return Response({'detail': 'Not your country'}, status=status.HTTP_403_FORBIDDEN)

        recipient_id = request.data.get('recipient_id')
        letter_type = request.data.get('letter_type', 'message')
        subject = request.data.get('subject', '')
        body = request.data.get('body', '')
        location = request.data.get('location', '')
        is_public = request.data.get('is_public', False)

        if not subject or not body:
            return Response({'detail': 'Subject and body are required'}, status=status.HTTP_400_BAD_REQUEST)

        recipient = None
        if recipient_id:
            try:
                recipient = Country.objects.get(pk=recipient_id, world=sender.world)
            except Country.DoesNotExist:
                return Response({'detail': 'Recipient not found'}, status=status.HTTP_404_NOT_FOUND)

        letter = DiplomaticLetter.objects.create(
            world=sender.world,
            sender=sender,
            recipient=recipient,
            letter_type=letter_type,
            subject=subject,
            body=body,
            location=location,
            is_public=is_public,
        )

        return Response({
            'id': letter.id,
            'ok': True,
        }, status=status.HTTP_201_CREATED)


class DiplomaticLetterReadView(APIView):
    """Mark a letter as read."""
    permission_classes = [permissions.IsAuthenticated]

    def put(self, request, pk, lid):
        from .models import DiplomaticLetter
        try:
            letter = DiplomaticLetter.objects.get(pk=lid, world_id=pk)
        except DiplomaticLetter.DoesNotExist:
            return Response({'detail': 'Letter not found'}, status=status.HTTP_404_NOT_FOUND)
        letter.is_read = True
        letter.save()
        return Response({'ok': True})


# ─── Spy Operations ───
class SpyOperationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        return Response({'detail': 'Not implemented yet'}, status=501)

    def post(self, request, pk):
        return Response({'detail': 'Not implemented yet'}, status=501)


# ─── War List ───
class WarListView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        world_id = request.query_params.get('world_id')
        qs = War.objects.all().order_by('-declared_at')
        if world_id:
            qs = qs.filter(world_id=world_id)
        return Response(WarSerializer(qs, many=True).data)


# ─── War Declaration ───
class WarDeclareView(APIView):
    """Declare war on another country."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        attacker = _get_owned_country(pk, request.user)
        target_id = request.data.get('target_country_id')

        try:
            defender = Country.objects.get(id=target_id)
        except Country.DoesNotExist:
            return Response({'detail': 'Target country not found'}, status=status.HTTP_404_NOT_FOUND)

        world = World.objects.get(id=attacker.world_id)

        # Prevent attacking own country
        if attacker.id == defender.id:
            return Response({'detail': 'Cannot attack your own country'}, status=status.HTTP_400_BAD_REQUEST)

        # Prevent attacking countries in different worlds
        if defender.world_id != world.id:
            return Response({'detail': 'Target is in a different world'}, status=status.HTTP_400_BAD_REQUEST)

        # Check if already at war
        if attacker.at_war or defender.at_war:
            # Check if war already exists
            existing_war = War.objects.filter(
                models.Q(attacker=attacker, defender=defender) | models.Q(attacker=defender, defender=attacker),
                world=world
            ).first()
            if existing_war:
                return Response({'detail': 'Already at war with this country'}, status=status.HTTP_400_BAD_REQUEST)

        # AI countries cannot initiate war
        if defender.owner_id is None:
            return Response({'detail': 'AI countries cannot be declared war on; they only react to attacks'}, 
                          status=status.HTTP_400_BAD_REQUEST)

        # Create war
        war = War.objects.create(
            world=world,
            attacker=attacker,
            defender=defender,
            war_type='regular',
            status='declared'
        )

        # Update country war status
        attacker.at_war = True
        defender.at_war = True
        attacker.save(update_fields=['at_war'])
        defender.save(update_fields=['at_war'])

        services.create_event(world.id, "war", f"{attacker.name} declared war on {defender.name}!")

        return Response({
            'ok': True,
            'war_id': war.id,
            'attacker': attacker.name,
            'defender': defender.name,
        })


class WarResolveView(APIView):
    """Resolve/end a war."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        war = War.objects.get(pk=pk)
        # Only countries in the war can resolve it
        if request.user.id != war.attacker.owner_id and request.user.id != war.defender.owner_id:
            return Response({'detail': 'Not your war'}, status=status.HTTP_403_FORBIDDEN)

        war.status = 'resolved'
        war.peace_accepted_at = timezone.now()
        war.save()

        # Update country states
        attacker = war.attacker
        defender = war.defender
        attacker.at_war = False
        defender.at_war = False
        attacker.last_attack_turn = 0
        defender.last_attack_turn = 0
        attacker.save(update_fields=['at_war', 'last_attack_turn'])
        defender.save(update_fields=['at_war', 'last_attack_turn'])

        services.create_event(war.world_id, "war", f"War between {attacker.name} and {defender.name} resolved!")

        return Response({
            'ok': True,
            'war_id': war.id,
            'status': war.status,
        })


# ─── Battle Management ───
class CreateBattleView(APIView):
    """Create a new battle for a war front."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, war_id):
        try:
            war = War.objects.get(pk=war_id)
        except War.DoesNotExist:
            return Response({'detail': 'War not found'}, status=status.HTTP_404_NOT_FOUND)

        if request.user.id != war.attacker.owner_id and request.user.id != war.defender.owner_id:
            return Response({'detail': 'Not your war'}, status=status.HTTP_403_FORBIDDEN)

        terrain = request.data.get('terrain', 'plains')
        province_id = request.data.get('province_id')
        max_ticks = request.data.get('max_ticks', 12)

        province = None
        if province_id:
            try:
                province = Province.objects.get(pk=province_id)
            except Province.DoesNotExist:
                return Response({'detail': 'Province not found'}, status=status.HTTP_404_NOT_FOUND)

        from . import battle_engine
        try:
            battle = battle_engine.create_battle(
                war.attacker, war.defender, terrain, province, max_ticks)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        services.create_event(war.world_id, "battle",
            f"New battle: {war.attacker.name} vs {war.defender.name} ({terrain})")

        return Response({
            'ok': True,
            'battle_id': battle.id,
            'terrain': terrain,
            'phase': 'deployment',
            'status': 'deployment',
        }, status=status.HTTP_201_CREATED)


class GetBattleView(APIView):
    """Get battle state."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
            data = BattleSerializer(battle).data
            data['attacker_name'] = battle.attacker.name if battle.attacker else None
            data['defender_name'] = battle.defender.name if battle.defender else None
            data['province_name'] = battle.province.name if battle.province else None
            data['winner_name'] = battle.winner.name if battle.winner else None
            return Response(data)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=status.HTTP_404_NOT_FOUND)


class AdvanceBattleView(APIView):
    """Advance battle one tick (for AI auto-resolution)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=status.HTTP_404_NOT_FOUND)

        war = battle.war
        if request.user.id != war.attacker.owner_id and request.user.id != war.defender.owner_id:
            return Response({'detail': 'Not your battle'}, status=status.HTTP_403_FORBIDDEN)

        from . import battle_engine
        try:
            battle = battle_engine.advance_battle(battle)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'ok': True,
            'phase': battle.phase,
            'tick': battle.tick,
            'status': battle.status,
            'events': (battle.battle_events or [])[-10:],
        })


# ─── Front Management ───
class FrontDeployView(APIView):
    """Deploy units to a front."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=status.HTTP_404_NOT_FOUND)

        war = battle.war
        if request.user.id != war.attacker.owner_id and request.user.id != war.defender.owner_id:
            return Response({'detail': 'Not your battle'}, status=status.HTTP_403_FORBIDDEN)

        equipment_id = request.data.get('equipment_id')
        domain = request.data.get('domain', 'ground')
        quantity = request.data.get('quantity', 1)
        commander_id = request.data.get('commander_id')

        from . import battle_engine
        try:
            # Determine which country this user owns in this battle
            if request.user.id == war.attacker.owner_id:
                country_id = war.attacker_id
            else:
                country_id = war.defender_id
            battle = battle_engine.deploy_unit(
                battle, country_id, equipment_id, domain, quantity, commander_id)
            return Response({'ok': True, 'deployment': battle.deployment})
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CommanderAssignView(APIView):
    """Assign commander to a front."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=status.HTTP_404_NOT_FOUND)

        war = battle.war
        if request.user.id != war.attacker.owner_id and request.user.id != war.defender.owner_id:
            return Response({'detail': 'Not your battle'}, status=status.HTTP_403_FORBIDDEN)

        front_id = request.data.get('front_id')
        commander_id = request.data.get('commander_id')

        try:
            front = BattleFront.objects.get(pk=front_id, battle=battle)
        except BattleFront.DoesNotExist:
            return Response({'detail': 'Front not found'}, status=status.HTTP_404_NOT_FOUND)

        from .models import Commander
        try:
            commander = Commander.objects.get(id=commander_id)
        except Commander.DoesNotExist:
            return Response({'detail': 'Commander not found'}, status=status.HTTP_404_NOT_FOUND)

        front.commander = commander
        front.save()

        BattleUnit.objects.filter(front=front).update(commander=commander)

        services.create_event(battle.war.world_id, "battle",
            f"{commander.name} assigned as commander of {front.front_name} front")

        return Response({
            'ok': True,
            'front': front.front_name,
            'commander': commander.name,
        })


# ─── Battle Report ───
class BattleReportView(APIView):
    """Get battle report at resolution."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=status.HTTP_404_NOT_FOUND)

        fronts = BattleFront.objects.filter(battle=battle)
        events = BattleEvent.objects.filter(battle=battle).order_by('tick', 'id')
        units = BattleUnit.objects.filter(battle=battle)
        damages = BattleDamage.objects.filter(battle_unit__in=units)
        casualties = BattleCasualty.objects.filter(battle=battle)
        supplies = BattleSupply.objects.filter(battle_front__in=fronts)

        attacker_units = units.filter(side='attacker')
        defender_units = units.filter(side='defender')
        total_attacker_losses = sum(u.quantity for u in attacker_units)
        total_defender_losses = sum(u.quantity for u in defender_units)

        return Response({
            'battle_id': battle.id,
            'war_id': battle.war_id,
            'domain': battle.domain,
            'front': battle.front,
            'phase': battle.phase,
            'tick': battle.tick,
            'status': battle.status,
            'attacker_losses': total_attacker_losses,
            'defender_losses': total_defender_losses,
            'events': [
                {'tick': e.tick, 'message': e.message, 'event_type': e.event_type}
                for e in events
            ],
            'units': [
                {'unit_type': u.unit_type, 'side': u.side, 'quantity': u.quantity,
                 'power': u.power, 'damage_state': u.damage_state}
                for u in units
            ],
        })


# ══════════════════════════════════════════════════════════════════════════════
# INFRASTRUCTURE & ECONOMY VIEWS
# ══════════════════════════════════════════════════════════════════════════════

# ─── Power Plants ───
class PowerPlantListView(APIView):
    """Energy infrastructure is a strategic secret."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            PowerPlantSerializer(
                PowerPlant.objects.filter(country=country), many=True
            ).data
        )


class PowerPlantCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            plant = services.build_power_plant(country, request.data.get('plant_type', 'coal'), request.data.get('name', ''))
            return Response(PowerPlantSerializer(plant).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ─── Mines ───
class MineListView(APIView):
    """Mining output is private."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            MineSerializer(Mine.objects.filter(country=country), many=True).data
        )


class MineCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            mine = services.build_mine(country, request.data.get('resource_type', 'iron'), request.data.get('name', ''))
            return Response(MineSerializer(mine).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class MineUpgradeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, mine_id):
        country = _get_owned_country(pk, request.user)
        try:
            mine = Mine.objects.get(id=mine_id, country=country)
            services.upgrade_mine(mine)
            return Response(MineSerializer(mine).data)
        except (Mine.DoesNotExist, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


# ─── Defense Factories ───
class DefenseFactoryListView(APIView):
    """War production is the most sensitive number on the board."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            DefenseFactorySerializer(
                DefenseFactory.objects.filter(country=country), many=True
            ).data
        )


class DefenseFactoryCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            factory = services.build_defense_factory(country, request.data.get('product_type', 'small_arms'), request.data.get('name', ''))
            return Response(DefenseFactorySerializer(factory).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class DefenseFactoryUpgradeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, factory_id):
        country = _get_owned_country(pk, request.user)
        try:
            factory = DefenseFactory.objects.get(id=factory_id, country=country)
            services.upgrade_defense_factory(factory)
            return Response(DefenseFactorySerializer(factory).data)
        except (DefenseFactory.DoesNotExist, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


# ─── Trade Routes ───
class TradeRouteListView(APIView):
    """Trade partners reveal diplomatic alignment. Owner-only."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        routes = TradeRoute.objects.filter(
            Q(source=country) | Q(destination=country), is_active=True
        )
        return Response(TradeRouteSerializer(routes, many=True).data)


class TradeRouteCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            route = services.create_trade_route(
                country, request.data['destination_id'], request.data['resource_type'],
                request.data.get('quantity_per_turn', 10), request.data.get('price_per_unit', 10.0),
                request.data.get('duration_turns', 10)
            )
            return Response(TradeRouteSerializer(route).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class TradeRouteCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, route_id):
        country = _get_owned_country(pk, request.user)
        try:
            route = TradeRoute.objects.get(id=route_id, source_id=pk)
            route.is_active = False
            route.save(update_fields=['is_active'])
            return Response({'ok': True})
        except TradeRoute.DoesNotExist:
            return Response({'detail': 'Not found'}, status=404)


# ─── Sanctions ───
class SanctionListView(APIView):
    """Sanctions in and out are private. Owner-only."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        sanctions = Sanction.objects.filter(
            Q(source=country) | Q(target=country), is_active=True
        )
        return Response(SanctionSerializer(sanctions, many=True).data)


class SanctionImposeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            sanction = services.impose_sanction(
                country, request.data['target_id'],
                request.data.get('sanction_type', 'economic'),
                request.data.get('description', ''),
                request.data.get('duration_turns', 5)
            )
            return Response(SanctionSerializer(sanction).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ─── Nuclear Program ───
class NuclearProgramView(APIView):
    """Warhead count must never be readable by another player."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        program = NuclearProgram.objects.filter(country=country).first()
        if program is None:
            return Response({'exists': False})
        return Response(NuclearProgramSerializer(program).data)


class NuclearProgramStartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            program = services.start_nuclear_program(country)
            return Response(NuclearProgramSerializer(program).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class NuclearProgramLaunchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            target = Country.objects.get(id=request.data['target_id'], world=country.world)
            result = services.launch_nuclear(country, target)
            return Response(result)
        except (Country.DoesNotExist, ValueError) as e:
            return Response({'detail': str(e)}, status=400)


# ─── Satellites ───
class SatelliteListView(APIView):
    """Space assets are private."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        return Response(
            SatelliteSerializer(
                Satellite.objects.filter(country=country), many=True
            ).data
        )


class SatelliteLaunchView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        try:
            satellite = services.launch_satellite(
                country, request.data.get('name', 'Satellite-1'),
                request.data.get('satellite_type', 'recon')
            )
            return Response(SatelliteSerializer(satellite).data, status=201)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ══════════════════════════════════════════════════════════════════════════════
# MILITARY EQUIPMENT SHOP
# ══════════════════════════════════════════════════════════════════════════════

class EquipmentShopView(APIView):
    """List available military equipment for purchase."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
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
        }

        data = []
        for e in qs:
            data.append({
                'id': e.id, 'name': e.name, 'name_fa': e.name_fa,
                'category': e.category, 'price': e.price, 'power': e.power,
                'defense': e.defense, 'speed': e.speed, 'range_km': e.range_km,
                'quantity_per_purchase': e.quantity_per_purchase,
                'energy_cost': e.energy_cost, 'manpower_cost': e.manpower_cost,
                'description': e.description, 'description_fa': e.description_fa,
                'era': e.era,
                'owned': inventory.get(e.id, 0),
            })
        return Response(data)


class CountryInventoryView(APIView):
    """View country's purchased equipment."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from .models import CountryInventory
        country = _get_owned_country(pk, request.user)
        inventory = CountryInventory.objects.filter(
            country=country
        ).select_related('equipment')
        return Response(CountryInventorySerializer(inventory, many=True).data)


class EquipmentBuyView(APIView):
    """Buy military equipment."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        equipment_id = request.data.get('equipment_id')
        quantity = int(request.data.get('quantity', 1))

        try:
            result = services.buy_equipment(country, equipment_id, quantity)
            return Response(result)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


class EquipmentSellView(APIView):
    """Sell military equipment."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        equipment_id = request.data.get('equipment_id')
        quantity = int(request.data.get('quantity', 1))

        try:
            result = services.sell_equipment(country, equipment_id, quantity)
            return Response(result)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)


# ══════════════════════════════════════════════════════════════════════════════
# UNIFIED INFRASTRUCTURE VIEWS
# ══════════════════════════════════════════════════════════════════════════════

class InfraCatalogView(APIView):
    """Get the full infrastructure catalog with costs and benefits."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        category = request.query_params.get('category', '')
        lang = request.query_params.get('lang', 'en')

        catalog = get_infra_catalog(category if category else None)
        items = []
        for key, item in catalog.items():
            items.append({
                'id': key,
                'name': item[f'name_{lang}'] if f'name_{lang}' in item else item['name_en'],
                'icon': item['icon'],
                'category': item['category'],
                'subcategory': item.get('subcategory', ''),
                'cost': item['cost'],
                'daily_income': item['daily_income'],
                'approval_bonus': item['approval_bonus'],
                'description': item[f'description_{lang}'] if f'description_{lang}' in item else item['description_en'],
            })
        return Response(items)


class CountryInfraListView(APIView):
    """List infrastructure built by a country."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        from .models import CountryInfrastructure
        country = _get_owned_country(pk, request.user)
        infra = CountryInfrastructure.objects.filter(country=country, is_active=True)
        data = []
        for item in infra:
            catalog_item = get_infra_item(item.infra_type)
            data.append({
                'id': item.id,
                'infra_type': item.infra_type,
                'category': item.category,
                'level': item.level,
                'daily_income': get_infra_income(item.infra_type, item.level),
                'approval_bonus': get_infra_approval(item.infra_type, item.level),
                'name': catalog_item.get('name_en', item.infra_type) if catalog_item else item.infra_type,
                'icon': catalog_item.get('icon', '🏗️') if catalog_item else '🏗️',
            })
        return Response(data)


class CountryInfraBuildView(APIView):
    """Build a new infrastructure (max 20 of each type). Approval is applied to country."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        from .models import CountryInfrastructure
        MAX_QUANTITY = 20
        country = _get_owned_country(pk, request.user)
        infra_type = request.data.get('infra_type', '')

        catalog_item = get_infra_item(infra_type)
        if not catalog_item:
            return Response({'detail': 'Unknown infrastructure type'}, status=400)

        existing = CountryInfrastructure.objects.filter(country=country, infra_type=infra_type).first()
        if existing:
            if existing.level >= MAX_QUANTITY:
                return Response({'detail': f'Max {MAX_QUANTITY} reached for this infrastructure'}, status=400)
            new_level = existing.level + 1
            cost = get_infra_cost(infra_type, new_level)
            if country.treasury < cost:
                return Response({'detail': f'Insufficient treasury. Need ${cost:,}'}, status=400)
            country.treasury -= cost
            # Apply approval bonus to country
            approval_gain = get_infra_approval(infra_type, new_level) - get_infra_approval(infra_type, existing.level)
            country.public_approval = min(100.0, country.public_approval + approval_gain)
            country.save(update_fields=['treasury', 'public_approval'])
            existing.level = new_level
            existing.daily_income = get_infra_income(infra_type, new_level)
            existing.approval_bonus = get_infra_approval(infra_type, new_level)
            existing.save()
            return Response({
                'ok': True,
                'infra_id': existing.id,
                'level': existing.level,
                'approval_gain': approval_gain,
                'public_approval': country.public_approval,
                'treasury': country.treasury,
            })
        else:
            cost = get_infra_cost(infra_type, 1)
            if country.treasury < cost:
                return Response({'detail': f'Insufficient treasury. Need ${cost:,}'}, status=400)
            country.treasury -= cost
            # Apply approval bonus to country
            approval_gain = get_infra_approval(infra_type, 1)
            country.public_approval = min(100.0, country.public_approval + approval_gain)
            country.save(update_fields=['treasury', 'public_approval'])
            infra = CountryInfrastructure.objects.create(
                country=country,
                infra_type=infra_type,
                category=catalog_item['category'],
                level=1,
                daily_income=catalog_item['daily_income'],
                approval_bonus=catalog_item['approval_bonus'],
            )
            return Response({
                'ok': True,
                'infra_id': infra.id,
                'level': 1,
                'approval_gain': approval_gain,
                'public_approval': country.public_approval,
                'treasury': country.treasury,
            }, status=201)


class CountryInfraUpgradeView(APIView):
    """Upgrade an existing infrastructure."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, infra_id):
        from .models import CountryInfrastructure
        country = _get_owned_country(pk, request.user)

        try:
            infra = CountryInfrastructure.objects.get(id=infra_id, country=country)
        except CountryInfrastructure.DoesNotExist:
            return Response({'detail': 'Infrastructure not found'}, status=404)

        new_level = infra.level + 1
        cost = get_infra_cost(infra.infra_type, new_level)
        if country.treasury < cost:
            return Response({'detail': f'Insufficient treasury. Need ${cost:,}'}, status=400)

        country.treasury -= cost
        # Apply approval bonus to country
        approval_gain = get_infra_approval(infra.infra_type, new_level) - get_infra_approval(infra.infra_type, infra.level)
        country.public_approval = min(100.0, country.public_approval + approval_gain)
        country.save(update_fields=['treasury', 'public_approval'])

        infra.level = new_level
        infra.daily_income = get_infra_income(infra.infra_type, new_level)
        infra.approval_bonus = get_infra_approval(infra.infra_type, new_level)
        infra.save()

        return Response({
            'ok': True,
            'level': infra.level,
            'daily_income': infra.daily_income,
            'approval_bonus': infra.approval_bonus,
            'approval_gain': approval_gain,
            'public_approval': country.public_approval,
            'treasury': country.treasury,
        })


# ══════════════════════════════════════════════════════════════════════════════
# MAP-FIRST ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

class WorldMapView(APIView):
    """Dynamic map layer for a world: province ownership, terrain, neighbours.

    Geometry is served as static Natural Earth GeoJSON from the client
    public folder; this endpoint supplies only the state that changes.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            world = World.objects.get(pk=pk)
        except World.DoesNotExist:
            return Response({'detail': 'World not found'}, status=404)

        # The adjacency list triples the payload; only send it on request.
        want_neighbours = request.query_params.get('neighbors', '0').lower() in (
            '1', 'true', 'yes',
        )

        from . import worldmap
        return Response(
            worldmap.world_map_payload(
                world, viewer=request.user, include_neighbors=want_neighbours
            )
        )


class ProvinceDetailView(APIView):
    """Full detail for one province — drives the map's info panel."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        try:
            province = Province.objects.filter(pk=pk).prefetch_related('neighbors').first()
        except Province.DoesNotExist:
            return Response({'detail': 'Province not found'}, status=404)

        from . import worldmap
        return Response(worldmap.province_detail(province, viewer=request.user))


class CountrySummaryView(APIView):
    """Headline figures and income breakdown for a country."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        # Treasury, GDP, manpower and the full income breakdown are the
        # player's private economic position.
        country = _get_owned_country(pk, request.user)
        from . import economy
        return Response(economy.country_summary(country))


class CollectOfflineIncomeView(APIView):
    """Accrue real-time income into the treasury."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        from . import economy
        return Response(economy.collect_offline_income(country))


class ProvincePathView(APIView):
    """Cheapest multi-hop route between two of a country's provinces.

    ``pk`` is the country id. The origin province may be given explicitly
    via ``?from=<province_id>``; otherwise the owned province with the
    cheapest route to the destination is used.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, to_id):
        from . import worldmap

        country = _get_owned_country(pk, request.user)
        owned_ids = list(
            Province.objects.filter(owner=country).values_list('id', flat=True)
        )

        try:
            destination = Province.objects.get(pk=to_id, world=country.world)
        except Province.DoesNotExist:
            return Response({'detail': 'Destination province not found in this world'}, status=404)

        from_id = request.query_params.get('from')
        if from_id:
            try:
                origin = Province.objects.get(pk=int(from_id), owner=country)
            except (Province.DoesNotExist, ValueError):
                return Response(
                    {'detail': 'Origin province not found or not yours'}, status=404
                )
        else:
            # No explicit origin: pick the owned province with the cheapest route.
            origin, best_cost = None, None
            owned = Province.objects.filter(id__in=owned_ids).prefetch_related('neighbors')
            for candidate in owned:
                route = worldmap.find_path(candidate, destination)
                if route is None:
                    continue
                cost = worldmap.path_cost(route)
                if best_cost is None or cost < best_cost:
                    origin, best_cost = candidate, cost

            if origin is None:
                return Response(
                    {'detail': 'You own no province from which a route exists.'}, status=404
                )

        path_ids = worldmap.find_path(origin, destination)
        if path_ids is None:
            return Response({'detail': 'No route found'}, status=404)

        provinces = Province.objects.filter(id__in=path_ids).select_related('owner')
        by_id = {p.id: p for p in provinces}
        ordered = [by_id[pid] for pid in path_ids if pid in by_id]

        return Response({
            'from': {'id': origin.id, 'name': origin.name},
            'to': {'id': destination.id, 'name': destination.name},
            'path': [
                {
                    'id': p.id,
                    'name': p.name or f'Province {p.id}',
                    'terrain': p.terrain,
                    'move_cost': worldmap.move_cost(p),
                    'owner_id': p.owner_id,
                    'owner_name': p.owner.name if p.owner else None,
                    'color': worldmap.country_color(p.owner_id),
                }
                for p in ordered
            ],
            'hop_count': len(ordered) - 1,
            'total_move_cost': worldmap.path_cost(path_ids),
        })


class WarOverviewView(APIView):
    """All wars involving a country, plus fronts and contested provinces.

    Owner-only: the war list exposes your exhaustion, your enemy and your
    front positions all at once.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)

        from .models import Battle, BattleFront

        wars = War.objects.filter(
            Q(attacker=country) | Q(defender=country)
        ).select_related('attacker', 'defender', 'world').order_by('-declared_at')

        payload = []
        for war in wars:
            is_attacker = war.attacker_id == country.id
            enemy = war.defender if is_attacker else war.attacker
            battles = Battle.objects.filter(war=war).select_related('province')

            payload.append({
                'war_id': war.id,
                'status': war.status,
                'war_type': war.war_type,
                'declared_at': war.declared_at,
                'is_attacker': is_attacker,
                'enemy': {
                    'id': enemy.id,
                    'name': enemy.name,
                    'military_power': enemy.military_power,
                    'color': __import__(
                        'game.worldmap', fromlist=['country_color']
                    ).country_color(enemy.id),
                },
                'my_war_exhaustion': round(
                    country.war_exhaustion if is_attacker else enemy.war_exhaustion, 2
                ),
                'battles': [
                    {
                        'id': b.id,
                        'province_id': b.province_id,
                        'province_name': b.province.name if b.province else None,
                        'phase': b.phase,
                        'tick': b.tick,
                        'max_ticks': b.max_ticks,
                        'status': b.status,
                        'domain': b.domain,
                        'terrain': b.terrain,
                    }
                    for b in battles
                ],
                'active_battle_count': battles.filter(
                    status__in=('deployment', 'active')
                ).count(),
            })

        return Response({
            'country_id': country.id,
            'at_war': country.at_war,
            'war_exhaustion': round(country.war_exhaustion, 2),
            'wars': payload,
            'province_count': Province.objects.filter(owner=country).count(),
        })


class EnemyProvincesView(APIView):
    """Enemy provinces reachable for attack, with cost and defence info."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, enemy_id):
        country = _get_owned_country(pk, request.user)
        try:
            enemy = Country.objects.get(pk=enemy_id, world=country.world)
        except Country.DoesNotExist:
            return Response({'detail': 'Enemy country not found'}, status=404)

        from . import worldmap
        from .models import ProvinceForce, Battle

        my_province_ids = set(
            Province.objects.filter(owner=country).values_list('id', flat=True)
        )
        contested = set(
            Battle.objects.filter(
                world=country.world, status__in=('deployment', 'active'),
                province__isnull=False,
            ).values_list('province_id', flat=True)
        )

        enemy_provinces = Province.objects.filter(owner=enemy).prefetch_related('neighbors')
        payload = []
        for province in enemy_provinces:
            path = worldmap.find_path(
                self._nearest_owned(country, province, my_province_ids), province
            ) if my_province_ids else None

            garrison = ProvinceForce.objects.filter(province=province)
            payload.append({
                'id': province.id,
                'name': province.name or f'Province {province.id}',
                'terrain': province.terrain,
                'defense_level': province.defense_level,
                'resource_bonus': province.resource_bonus,
                'move_cost': worldmap.move_cost(province),
                'is_contested': province.id in contested,
                'garrison': [
                    {
                        'country_id': f.country_id,
                        'country_name': f.country.name if f.country else None,
                        'unit_type': f.unit_type,
                        'quantity': f.quantity,
                    }
                    for f in garrison.select_related('country')
                ],
                'garrison_total': sum(f.quantity for f in garrison),
                'attackable_path': path,
                'hop_count': (len(path) - 1) if path else None,
                'bordering_my_provinces': sorted(
                    set(province.neighbors.values_list('id', flat=True))
                    & my_province_ids
                ),
            })

        return Response({
            'country_id': country.id,
            'enemy': {
                'id': enemy.id,
                'name': enemy.name,
                'military_power': enemy.military_power,
                'color': worldmap.country_color(enemy.id),
            },
            'at_war': country.at_war and enemy.at_war,
            'provinces': payload,
            'total': len(payload),
        })

    def _nearest_owned(self, country, target, my_province_ids):
        """Closest owned province that can reach the target."""
        owned = list(Province.objects.filter(id__in=my_province_ids).prefetch_related('neighbors'))
        if not owned:
            return target
        for province in owned:
            if target.id in province.neighbors.values_list('id', flat=True):
                return province
        return owned[0]


class ProvinceAttackView(APIView):
    """Open a battle against an enemy province."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        province_id = request.data.get('province_id')
        if not province_id:
            return Response({'detail': 'province_id is required'}, status=400)

        try:
            province = Province.objects.get(pk=province_id, world=country.world)
        except (Province.DoesNotExist, ValueError):
            return Response({'detail': 'Province not found in this world'}, status=404)

        if province.owner_id == country.id:
            return Response({'detail': 'You already control this province.'}, status=400)
        if province.owner_id is None:
            return Response({'detail': 'This province is unclaimed.'}, status=400)
        if not country.at_war:
            return Response(
                {'detail': 'You must declare war before attacking a province.'}, status=400
            )

        defender = province.owner

        # Refuse a second parallel battle on the same front.
        from .battle_engine import active_battle_between
        existing = active_battle_between(country.id, defender.id)
        if existing:
            return Response({
                'detail': f'You already have an active battle with {defender.name}.',
                'battle_id': existing.id,
            }, status=400)

        from . import battle_engine
        try:
            battle = battle_engine.create_battle(
                country, defender, terrain=province.terrain, province=province
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)

        services.create_event(
            country.world_id, 'battle',
            f"{country.name} launched an assault on {province.name} "
            f"({province.terrain})."
        )

        return Response({
            'ok': True,
            'battle_id': battle.id,
            'province_id': province.id,
            'province_name': province.name,
            'terrain': battle.terrain,
            'phase': battle.phase,
            'status': battle.status,
        }, status=201)


# ══════════════════════════════════════════════════════════════════════════════
# COMMANDERS
# ══════════════════════════════════════════════════════════════════════════════

class CommanderListCreateView(APIView):
    """List a country's commanders or commission a new one."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        commanders = Commander.objects.filter(country=country)
        return Response([_commander_payload(c) for c in commanders])

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        name = (request.data.get('name') or '').strip()
        specialization = request.data.get('specialization', 'ground')

        if not name:
            return Response({'detail': 'Name is required'}, status=400)
        if specialization not in ('ground', 'air', 'naval'):
            return Response(
                {'detail': 'Specialization must be ground, air or naval'}, status=400
            )

        cost = 5000
        if country.treasury < cost:
            return Response(
                {'detail': f'Insufficient treasury. Need ${cost:,}'}, status=400
            )

        country.treasury -= cost
        country.save(update_fields=['treasury'])

        commander = Commander.objects.create(
            country=country, name=name, specialization=specialization, level=1
        )
        services.create_event(
            country.world_id, 'military',
            f"{country.name} commissioned {name} as a {specialization} commander."
        )
        return Response(_commander_payload(commander), status=201)


def _commander_payload(commander):
    return {
        'id': commander.id,
        'country_id': commander.country_id,
        'name': commander.name,
        'level': commander.level,
        'specialization': commander.specialization,
        'experience': commander.experience,
        'assigned': commander.assigned,
        'capacity': commander.capacity,
        'attack_bonus': round(commander.attack_bonus, 3),
        'defense_bonus': round(commander.defense_bonus, 3),
        'morale_bonus': round(commander.morale_bonus, 3),
    }


# ══════════════════════════════════════════════════════════════════════════════
# BATTLE ENDPOINTS (thin wrappers over battle_engine)
# ══════════════════════════════════════════════════════════════════════════════

class BattleListCreateView(APIView):
    """List the caller's battles, or open a new one."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        country_id = request.query_params.get('country_id')
        status_filter = request.query_params.get('status')

        if country_id:
            countries = Country.objects.filter(pk=country_id, owner=request.user)
        else:
            countries = Country.objects.filter(owner=request.user)
        if not countries.exists():
            return Response({'items': [], 'total': 0})

        from .battle_engine import get_country_battles
        battles = get_country_battles(countries[0].id, status=status_filter)
        # get_country_battles returns a queryset; add the display names the
        # battle list needs before serialising.
        payload = []
        for b in battles.select_related('attacker', 'defender', 'province', 'winner'):
            item = BattleSerializer(b).data
            item.update({
                'attacker_name': b.attacker.name if b.attacker else None,
                'defender_name': b.defender.name if b.defender else None,
                'province_name': b.province.name if b.province else None,
                'winner_name': b.winner.name if b.winner else None,
                'is_mine': bool(
                    b.attacker_id and b.attacker
                    and b.attacker.owner_id == request.user.id
                ),
            })
            payload.append(item)

        return Response({
            'items': payload,
            'total': len(payload),
            'country_id': countries[0].id,
        })

    def post(self, request):
        war_id = request.data.get('war_id')
        if not war_id:
            return Response({'detail': 'war_id is required'}, status=400)

        try:
            war = War.objects.get(pk=war_id)
        except (War.DoesNotExist, ValueError):
            return Response({'detail': 'War not found'}, status=404)

        if request.user.id not in (war.attacker.owner_id, war.defender.owner_id):
            return Response({'detail': 'Not your war'}, status=403)

        province_id = request.data.get('province_id')
        province = None
        if province_id:
            province = Province.objects.filter(pk=province_id, world=war.world).first()

        from . import battle_engine
        try:
            battle = battle_engine.create_battle(
                war.attacker, war.defender,
                terrain=request.data.get('terrain', 'plains'),
                province=province,
                max_ticks=int(request.data.get('max_ticks', 12)),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)

        services.create_event(
            war.world_id, 'battle',
            f"New battle: {war.attacker.name} vs {war.defender.name} "
            f"({battle.terrain})."
        )
        return Response({
            'ok': True, 'battle_id': battle.id, 'terrain': battle.terrain,
            'phase': battle.phase, 'status': battle.status,
        }, status=201)


class BattleEventsView(APIView):
    """Chronological event feed for a battle."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, battle_id):
        try:
            battle = Battle.objects.get(pk=battle_id)
        except Battle.DoesNotExist:
            return Response({'detail': 'Battle not found'}, status=404)

        limit = int(request.query_params.get('limit', 100))
        since_tick = request.query_params.get('since_tick')

        events = BattleEvent.objects.filter(battle=battle).order_by('tick', 'id')
        if since_tick is not None:
            events = events.filter(tick__gt=int(since_tick))
        events = list(events[:limit])

        return Response({
            'battle_id': battle.id,
            'phase': battle.phase,
            'tick': battle.tick,
            'status': battle.status,
            'events': BattleEventSerializer(events, many=True).data,
        })


class BattleUndeployView(APIView):
    """Withdraw equipment from a battle front back into reserve."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        battle = _get_battle_for_user(battle_id, request.user)
        country_id = _battle_country_id(battle, request.user)
        from . import battle_engine
        try:
            battle = battle_engine.undeploy_unit(
                battle, country_id,
                request.data.get('domain', 'ground'),
                request.data.get('equipment_id'),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response({'ok': True, 'deployment': battle.deployment})


class BattleAssignCommanderView(APIView):
    """Assign a commander to one of this country's fronts."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        battle = _get_battle_for_user(battle_id, request.user)
        country_id = _battle_country_id(battle, request.user)
        from . import battle_engine
        try:
            battle = battle_engine.assign_commander(
                battle, country_id,
                request.data.get('domain', 'ground'),
                request.data.get('commander_id'),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response({'ok': True, 'deployment': battle.deployment})


class BattleCommandView(APIView):
    """Issue a tactical order (tactic stance) to a front."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        battle = _get_battle_for_user(battle_id, request.user)
        country_id = _battle_country_id(battle, request.user)
        command = request.data.get('command') or request.data.get('tactic')
        if not command:
            return Response({'detail': 'command is required'}, status=400)

        from . import battle_engine
        try:
            battle = battle_engine.set_tactic(
                battle, country_id, request.data.get('domain', 'ground'), command
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response({'ok': True, 'orders': battle.orders})


class BattleRetreatView(APIView):
    """Withdraw from an active battle."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        battle = _get_battle_for_user(battle_id, request.user)
        country_id = _battle_country_id(battle, request.user)
        from . import battle_engine
        try:
            battle = battle_engine.retreat_battle(battle, country_id)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response({
            'ok': True, 'status': battle.status, 'phase': battle.phase,
            'result': battle.result,
        })


class BattleCancelView(APIView):
    """Cancel a battle that has not yet gone active."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, battle_id):
        battle = _get_battle_for_user(battle_id, request.user)
        from . import battle_engine
        try:
            battle = battle_engine.cancel_battle(battle)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response({'ok': True, 'status': battle.status, 'phase': battle.phase})


def _get_battle_for_user(battle_id, user):
    try:
        battle = Battle.objects.select_related('war', 'attacker', 'defender').get(pk=battle_id)
    except Battle.DoesNotExist:
        from rest_framework.exceptions import NotFound
        raise NotFound('Battle not found')
    if battle.attacker_id and battle.attacker.owner_id != user.id \
            and battle.defender.owner_id != user.id:
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied('Not your battle')
    return battle


def _battle_country_id(battle, user):
    """Which side of this battle the requesting user controls."""
    if battle.attacker_id and battle.attacker.owner_id == user.id:
        return battle.attacker_id
    return battle.defender_id


class CountryStrategyView(APIView):
    """Operational picture for the requesting player's own country.

    Returns armies, armies in transit, battles with their front state,
    supply routes, construction and air/naval posture. Ownership is
    checked first, so this can never be pointed at another player.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        from . import strategy
        return Response(strategy.strategic_layer(country))


class PlayerHQView(APIView):
    """The account hub: profile, progression, stats, worlds, feed.

    Reports only values read from real tables. Systems without gameplay
    rules yet come back with ``implemented: False`` and null values so
    the UI can say so honestly.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from . import hq
        return Response(hq.player_hq_payload(request.user))


class NotificationListView(APIView):
    """The player's own notification inbox."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from accounts.models import Notification

        rows = Notification.objects.filter(user=request.user).order_by('-created_at')[:100]
        return Response([
            {
                'id': n.id,
                'category': n.category,
                'title': n.title,
                'body': n.body,
                'link': n.link,
                'is_read': n.is_read,
                'created_at': n.created_at,
            }
            for n in rows
        ])

    def post(self, request):
        from accounts.models import Notification

        notification_id = request.data.get('id')
        updated = Notification.objects.filter(
            id=notification_id, user=request.user
        ).update(is_read=True)
        if not updated:
            return Response({'detail': 'Notification not found'}, status=404)
        return Response({'ok': True, 'id': notification_id})


class CountryStrategySummaryView(APIView):
    """Compact strategic digest used by the map header strip.

    Kept separate from the full layer so the map can refresh cheaply.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        from . import strategy

        armies_list = strategy.armies(country)
        battles_list = strategy.battles(country)
        construction_data = strategy.construction(country)
        air_naval = strategy.air_and_naval(country)

        return Response({
            'country_id': country.id,
            'army_count': len(armies_list),
            'total_troops': sum(a['total'] for a in armies_list),
            'fronts': [
                {'name': f.front_name, 'type': f.front_type,
                 'progress': round(f.progress, 2), 'status': f.status}
                for f in BattleFront.objects.filter(
                    battle__in=[b['id'] for b in battles_list]
                ) if f.battle_id in {b['id'] for b in battles_list}
            ],
            'active_battles': len(battles_list),
            'movements_in_transit': len(strategy.movements(country)),
            'supply_routes': len(strategy.supply_routes(country)),
            'construction': construction_data['totals'],
            'air_naval': air_naval,
        })


# ══════════════════════════════════════════════════════════════════════════════
# EQUIPMENT CATALOG
# ══════════════════════════════════════════════════════════════════════════════

class EquipmentCatalogView(APIView):
    """World-level equipment catalog, filtered by era and category."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from .battle_engine import get_equipment_catalog
        era = request.query_params.get('era')
        category = request.query_params.get('category')
        world_id = request.query_params.get('world_id')

        if not era and world_id:
            world = World.objects.filter(pk=world_id).first()
            era = world.era if world else None

        # get_equipment_catalog returns {equipment_id: spec}; expose a list.
        catalog = get_equipment_catalog(era)
        items = list(catalog.values())
        if category:
            items = [i for i in items if i.get('category') == category]
        return Response(items)


class CountryEquipmentCatalogView(APIView):
    """Catalog annotated with how much of each item the country owns."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        country = _get_owned_country(pk, request.user)
        from .models import CountryInventory

        inventory = {
            inv.equipment_id: inv.quantity
            for inv in CountryInventory.objects.filter(country=country)
        }
        from .models import MilitaryEquipment
        data = []
        for eq in MilitaryEquipment.objects.filter(is_active=True):
            data.append({
                'id': eq.id, 'name': eq.name, 'name_fa': eq.name_fa,
                'category': eq.category, 'price': eq.price, 'power': eq.power,
                'defense': eq.defense, 'speed': eq.speed, 'range_km': eq.range_km,
                'quantity_per_purchase': eq.quantity_per_purchase,
                'energy_cost': eq.energy_cost, 'manpower_cost': eq.manpower_cost,
                'description': eq.description, 'description_fa': eq.description_fa,
                'era': eq.era, 'owned': inventory.get(eq.id, 0),
            })
        return Response(data)


# ══════════════════════════════════════════════════════════════════════════════
# MARKET ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

class OfferListView(APIView):
    """Browse live market listings."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from . import market

        world_id = request.query_params.get('world_id')
        if not world_id:
            worlds = World.objects.filter(
                countries__owner=request.user
            ).distinct() if request.user.is_authenticated else World.objects.none()
            world = worlds.first()
        else:
            world = World.objects.filter(pk=world_id).first()

        if world is None:
            return Response({'items': [], 'total': 0, 'world_id': None})

        offers = market.list_offers(
            world, viewer=request.user,
            category=request.query_params.get('category'),
            status=request.query_params.get('status'),
            seller_id=request.query_params.get('seller_id'),
        )
        return Response({
            'items': offers, 'total': len(offers), 'world_id': world.id,
        })


class MarketCreateOfferView(APIView):
    """Post a listing to the world market."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        country = _get_owned_country(pk, request.user)
        from . import market
        try:
            offer = market.create_offer(
                country,
                request.data.get('equipment_id'),
                request.data.get('quantity', 1),
                request.data.get('price_per_unit'),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response(market.offer_payload(offer, viewer=request.user), status=201)


class MarketBuyOfferView(APIView):
    """Buy all or part of a listing."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, offer_id):
        country = _get_owned_country(pk, request.user)
        from . import market
        try:
            result = market.buy_offer(country, offer_id, request.data.get('quantity'))
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response(result)


class MarketCancelOfferView(APIView):
    """Withdraw one of your own listings."""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk, offer_id):
        country = _get_owned_country(pk, request.user)
        from . import market
        try:
            result = market.cancel_offer(country, offer_id)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=400)
        return Response(result)
