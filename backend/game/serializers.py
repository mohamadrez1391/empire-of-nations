"""Serializers for game app."""
from rest_framework import serializers
from .models import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig,
    PowerPlant, Mine, DefenseFactory,
    TradeRoute, Sanction, NuclearProgram, Satellite,
    MilitaryEquipment, CountryInventory,
    War, Battle, BattleFront, BattleUnit, BattleDeployment, BattleEvent,
    BattleDamage, BattleCasualty, BattleSupply, BattleProvince, CommanderAssignment,
)


class WorldSerializer(serializers.ModelSerializer):
    country_count = serializers.SerializerMethodField()

    class Meta:
        model = World
        fields = ['id', 'name', 'era', 'status', 'description', 'max_players', 'turn', 'speed', 'is_private', 'created_at', 'country_count', 'game_start_hour', 'game_end_hour', 'hours_per_day', 'total_days']

    def get_country_count(self, obj):
        return obj.countries.count()


class CountrySerializer(serializers.ModelSerializer):
    owner_id = serializers.IntegerField(source='owner.id', read_only=True, default=None)

    class Meta:
        model = Country
        fields = ['id', 'name', 'status', 'leader_name', 'government_type', 'population', 'treasury',
                  'energy', 'manpower', 'gdp', 'technology_level',
                  'public_approval', 'military_power', 'influence', 'tax_rate',
                  'at_war', 'war_exhaustion', 'owner_id', 'world_id']


class ProvinceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Province
        fields = ['id', 'name', 'owner_id', 'x', 'y', 'width', 'height', 'defense_level', 'resource_bonus']


class BuildingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields = ['id', 'kind', 'quantity']


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ['id', 'unit_type', 'quantity']


class ResearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchProject
        fields = ['id', 'field', 'level', 'progress', 'required_points', 'is_active']


class AllianceSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Alliance
        fields = ['id', 'name', 'founder_country_id', 'description', 'member_count']

    def get_member_count(self, obj):
        return obj.memberships.count()


class AllianceMessageSerializer(serializers.ModelSerializer):
    country_name = serializers.SerializerMethodField()

    class Meta:
        model = AllianceMessage
        fields = ['id', 'alliance_id', 'country_id', 'message', 'created_at', 'country_name']

    def get_country_name(self, obj):
        return obj.country.name if obj.country else None


class DiplomaticRelationSerializer(serializers.ModelSerializer):
    source_name = serializers.SerializerMethodField()
    target_name = serializers.SerializerMethodField()

    class Meta:
        model = DiplomaticRelation
        fields = ['id', 'world_id', 'source_id', 'target_id', 'relation_type', 'status', 'trust_score', 'source_name', 'target_name']

    def get_source_name(self, obj):
        return obj.source.name if obj.source else None

    def get_target_name(self, obj):
        return obj.target.name if obj.target else None


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = LiveEvent
        fields = ['id', 'category', 'message', 'payload', 'created_at']


class CombatLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = CombatLog
        fields = ['id', 'attacker_id', 'defender_id', 'winner_id', 'domain', 'summary',
                  'attacker_losses', 'defender_losses', 'created_at']


class MovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArmyMovement
        fields = ['id', 'from_province_id', 'to_province_id', 'unit_type', 'quantity', 'eta_turn', 'status']


class UnrestSerializer(serializers.ModelSerializer):
    class Meta:
        model = CivilUnrest
        fields = ['id', 'event_type', 'severity', 'turns_remaining', 'suppression_cost',
                  'effect_treasury', 'effect_approval', 'effect_gdp', 'is_active']


class GlobalEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = GlobalEvent
        fields = ['id', 'event_type', 'name_en', 'name_fa', 'description_en', 'description_fa',
                  'effect_type', 'turns_remaining']


class VictoryConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = VictoryConfig
        fields = ['id', 'military_threshold', 'economic_threshold', 'alliance_threshold',
                  'tech_threshold', 'influence_threshold', 'max_turns', 'winner_id', 'winner_type']


# ══════════════════════════════════════════════════════════════════════════════
# INFRASTRUCTURE & ECONOMY SERIALIZERS
# ══════════════════════════════════════════════════════════════════════════════

class PowerPlantSerializer(serializers.ModelSerializer):
    class Meta:
        model = PowerPlant
        fields = ['id', 'name', 'plant_type', 'level', 'energy_output', 'fuel_cost_per_turn', 'is_active', 'created_at']


class MineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Mine
        fields = ['id', 'name', 'resource_type', 'level', 'daily_output', 'is_active', 'maintenance_cost', 'created_at']


class DefenseFactorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DefenseFactory
        fields = ['id', 'name', 'product_type', 'level', 'production_rate', 'is_active', 'maintenance_cost', 'created_at']


class TradeRouteSerializer(serializers.ModelSerializer):
    source_name = serializers.SerializerMethodField()
    destination_name = serializers.SerializerMethodField()

    class Meta:
        model = TradeRoute
        fields = ['id', 'source_id', 'destination_id', 'resource_type', 'quantity_per_turn',
                  'price_per_unit', 'is_active', 'duration_turns', 'turns_remaining', 'created_at',
                  'source_name', 'destination_name']

    def get_source_name(self, obj):
        return obj.source.name if obj.source else None

    def get_destination_name(self, obj):
        return obj.destination.name if obj.destination else None


class SanctionSerializer(serializers.ModelSerializer):
    source_name = serializers.SerializerMethodField()
    target_name = serializers.SerializerMethodField()

    class Meta:
        model = Sanction
        fields = ['id', 'source_id', 'target_id', 'sanction_type', 'description',
                  'effect_treasury_mult', 'effect_trade_mult', 'duration_turns',
                  'turns_remaining', 'is_active', 'created_at', 'source_name', 'target_name']

    def get_source_name(self, obj):
        return obj.source.name if obj.source else None

    def get_target_name(self, obj):
        return obj.target.name if obj.target else None


class NuclearProgramSerializer(serializers.ModelSerializer):
    class Meta:
        model = NuclearProgram
        fields = ['id', 'stage', 'warhead_count', 'delivery_system', 'is_active',
                  'research_progress', 'required_research', 'created_at']


class SatelliteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Satellite
        fields = ['id', 'name', 'satellite_type', 'level', 'is_operational', 'orbit_turn', 'created_at']


class MilitaryEquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = MilitaryEquipment
        fields = ['id', 'name', 'name_fa', 'category', 'price', 'power', 'defense', 'speed',
                  'range_km', 'quantity_per_purchase', 'energy_cost',
                  'manpower_cost', 'description', 'description_fa', 'era', 'is_active', 'created_at']


class CountryInventorySerializer(serializers.ModelSerializer):
    equipment_name = serializers.SerializerMethodField()
    equipment_name_fa = serializers.SerializerMethodField()
    equipment_category = serializers.SerializerMethodField()
    equipment_power = serializers.SerializerMethodField()

    class Meta:
        model = CountryInventory
        fields = ['id', 'equipment_id', 'quantity', 'purchased_at', 'equipment_name', 'equipment_name_fa', 'equipment_category', 'equipment_power']

    def get_equipment_name(self, obj):
        return obj.equipment.name if obj.equipment else None

    def get_equipment_name_fa(self, obj):
        return obj.equipment.name_fa if obj.equipment else None

    def get_equipment_category(self, obj):
        return obj.equipment.category if obj.equipment else None

    def get_equipment_power(self, obj):
        return obj.equipment.power if obj.equipment else 0


# ══════════════════════════════════════════════════════════════════════════════
# WAR & BATTLE SERIALIZERS
# ═══════════════════════════════════════════════════════════════════════════════

class WarSerializer(serializers.ModelSerializer):
    class Meta:
        model = War
        fields = ['id', 'war_type', 'status', 'declared_at', 'peace_offered_at', 'peace_accepted_at',
                  'attacker', 'defender', 'world']


class BattleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Battle
        fields = ['id', 'war', 'world', 'attacker', 'defender', 'province', 'winner',
                  'front', 'domain', 'terrain', 'phase', 'tick', 'max_ticks', 'seed',
                  'status', 'started_at', 'ended_at', 'resolved_at',
                  'deployment', 'front_state', 'battle_events', 'logistics', 'orders', 'result']


class BattleFrontSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleFront
        fields = ['id', 'front_name', 'front_type', 'side', 'attacker_strength', 'defender_strength',
                  'progress', 'morale', 'supply', 'terrain_modifier', 'commander', 'casualties', 'reserve',
                  'air_support', 'artillery_support']


class BattleUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleUnit
        fields = ['id', 'unit_type', 'quantity', 'damage_state', 'fuel', 'ammunition', 'supply', 'morale',
                  'x', 'y', 'rotation', 'front_damage', 'side_damage', 'rear_damage', 'turret_damage',
                  'track_damage', 'engine_damage', 'ammo_damage', 'optics_damage', 'commander', 'front', 'battle']


class BattleDeploymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleDeployment
        fields = ['id', 'battle', 'country', 'equipment', 'domain', 'quantity', 'deployed_at']


class BattleEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleEvent
        fields = ['id', 'battle', 'front', 'event_type', 'tick', 'message', 'details']


class BattleDamageSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleDamage
        fields = ['id', 'battle_unit', 'damage_type', 'damage_value', 'component', 'cause', 'tick']


class BattleCasualtySerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleCasualty
        fields = ['id', 'battle', 'country', 'unit_type', 'quantity_lost', 'damage_state_before', 'tick']


class BattleSupplySerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleSupply
        fields = ['id', 'battle_front', 'supply_level', 'supply_source', 'turns_until_shortage']


class BattleProvinceSerializer(serializers.ModelSerializer):
    class Meta:
        model = BattleProvince
        fields = ['id', 'battle_front', 'province', 'controller', 'progress', 'is_capital']


class CommanderAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommanderAssignment
        fields = ['id', 'battle_front', 'commander', 'command_capacity', 'assigned_at']
