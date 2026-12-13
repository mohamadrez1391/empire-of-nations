from django.contrib import admin
from .models import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig, CountryInfrastructure,
)

admin.site.register(World)
admin.site.register(Country)
admin.site.register(Province)
admin.site.register(Building)
admin.site.register(Unit)
admin.site.register(ProvinceForce)
admin.site.register(ResearchProject)
admin.site.register(Alliance)
admin.site.register(AllianceMembership)
admin.site.register(AllianceMessage)
admin.site.register(DiplomaticRelation)
admin.site.register(LiveEvent)
admin.site.register(CombatLog)
admin.site.register(ArmyMovement)
admin.site.register(CivilUnrest)
admin.site.register(GlobalEvent)
admin.site.register(VictoryConfig)
admin.site.register(CountryInfrastructure)
