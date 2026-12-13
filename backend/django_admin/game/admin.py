from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    World, Country, Province, Building, Unit, ProvinceForce,
    DiplomaticRelation, Alliance, AllianceMembership, AllianceMessage,
    OfficialStatement, ResearchProject,
    LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig
)

admin.site.site_header = "NationCraft - Admin Panel"
admin.site.site_title = "NC Admin"
admin.site.index_title = "Game Management"


class WorldAdmin(admin.ModelAdmin):
    list_display = ("name", "era", "turn", "speed", "is_private", "created_at")
    list_filter = ("era", "is_private")
    search_fields = ("name",)


class CountryAdmin(admin.ModelAdmin):
    list_display = ("name", "world", "owner", "government_type", "treasury", "military_power", "public_approval")
    list_filter = ("world", "government_type", "at_war")
    search_fields = ("name", "leader_name")
    raw_id_fields = ("owner", "world")


class ProvinceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "world", "owner", "x", "y", "defense_level", "resource_bonus")
    list_filter = ("world",)
    raw_id_fields = ("owner",)


class BuildingAdmin(admin.ModelAdmin):
    list_display = ("country", "kind", "quantity")
    list_filter = ("kind",)
    raw_id_fields = ("country",)


class UnitAdmin(admin.ModelAdmin):
    list_display = ("country", "unit_type", "quantity")
    list_filter = ("unit_type",)
    raw_id_fields = ("country",)


class ProvinceForceAdmin(admin.ModelAdmin):
    list_display = ("country", "province", "unit_type", "quantity")
    raw_id_fields = ("country", "province")


class DiplomaticRelationAdmin(admin.ModelAdmin):
    list_display = ("source", "target", "relation_type", "status", "trust_score")
    list_filter = ("relation_type", "status")
    raw_id_fields = ("source", "target")


class AllianceAdmin(admin.ModelAdmin):
    list_display = ("name", "world", "founder", "description")
    raw_id_fields = ("founder",)


class AllianceMembershipAdmin(admin.ModelAdmin):
    list_display = ("alliance", "country", "role")
    raw_id_fields = ("alliance", "country")


class AllianceMessageAdmin(admin.ModelAdmin):
    list_display = ("alliance", "country", "message", "created_at")
    raw_id_fields = ("alliance", "country")


class ResearchProjectAdmin(admin.ModelAdmin):
    list_display = ("country", "field", "level", "progress", "required_points", "is_active")
    list_filter = ("field", "is_active")
    raw_id_fields = ("country",)


class LiveEventAdmin(admin.ModelAdmin):
    list_display = ("world", "category", "message", "created_at")
    list_filter = ("category",)
    raw_id_fields = ("world",)


class CombatLogAdmin(admin.ModelAdmin):
    list_display = ("attacker", "defender", "winner", "domain", "created_at")
    list_filter = ("domain",)
    raw_id_fields = ("attacker", "defender", "winner")


class ArmyMovementAdmin(admin.ModelAdmin):
    list_display = ("country", "from_province", "to_province", "unit_type", "quantity", "eta_turn", "status")
    list_filter = ("status", "unit_type")
    raw_id_fields = ("country", "from_province", "to_province")


admin.site.register(World, WorldAdmin)
admin.site.register(Country, CountryAdmin)
admin.site.register(Province, ProvinceAdmin)
admin.site.register(Building, BuildingAdmin)
admin.site.register(Unit, UnitAdmin)
admin.site.register(ProvinceForce, ProvinceForceAdmin)
admin.site.register(DiplomaticRelation, DiplomaticRelationAdmin)
admin.site.register(Alliance, AllianceAdmin)
admin.site.register(AllianceMembership, AllianceMembershipAdmin)
admin.site.register(AllianceMessage, AllianceMessageAdmin)
admin.site.register(OfficialStatement)
admin.site.register(ResearchProject, ResearchProjectAdmin)
admin.site.register(LiveEvent, LiveEventAdmin)
admin.site.register(CombatLog, CombatLogAdmin)
admin.site.register(ArmyMovement, ArmyMovementAdmin)


class CivilUnrestAdmin(admin.ModelAdmin):
    list_display = ("country", "event_type", "severity", "turns_remaining", "suppression_cost", "is_active")
    list_filter = ("event_type", "is_active")
    raw_id_fields = ("country",)


class GlobalEventAdmin(admin.ModelAdmin):
    list_display = ("world", "event_type", "name_en", "effect_type", "turns_remaining", "is_active")
    list_filter = ("event_type", "effect_type", "is_active")
    raw_id_fields = ("world",)


class VictoryConfigAdmin(admin.ModelAdmin):
    list_display = ("world", "military_threshold", "economic_threshold", "tech_threshold", "winner_type")
    raw_id_fields = ("world", "winner")


admin.site.register(CivilUnrest, CivilUnrestAdmin)
admin.site.register(GlobalEvent, GlobalEventAdmin)
admin.site.register(VictoryConfig, VictoryConfigAdmin)
