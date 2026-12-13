"""URL patterns for game app."""
from django.urls import path
from . import views

urlpatterns = [
    # Worlds
    path('worlds/', views.WorldListView.as_view(), name='world_list'),
    path('worlds/<int:pk>/', views.WorldDetailView.as_view(), name='world_detail'),
    path('worlds/<int:pk>/advance/', views.WorldAdvanceView.as_view(), name='world_advance'),
    path('worlds/<int:pk>/events/', views.WorldEventsView.as_view(), name='world_events'),
    path('worlds/<int:pk>/combat-logs/', views.WorldCombatLogsView.as_view(), name='world_combat_logs'),
    path('worlds/<int:pk>/global-events/', views.WorldGlobalEventsView.as_view(), name='world_global_events'),
    path('worlds/<int:pk>/victory/', views.WorldVictoryView.as_view(), name='world_victory'),
    path('worlds/<int:pk>/victory/config/', views.WorldVictoryConfigView.as_view(), name='world_victory_config'),

    # Countries
    path('countries/', views.CountryListView.as_view(), name='country_list'),
    path('countries/<int:pk>/', views.CountryDetailView.as_view(), name='country_detail'),
    path('countries/<int:pk>/claim/', views.CountryClaimView.as_view(), name='country_claim'),
    # ── Diplomatic Chamber: negotiations, statements, document history ──
    path('countries/<int:pk>/diplomacy/chamber/', views.DiplomaticChamberView.as_view(), name='diplomatic_chamber'),
    path('countries/<int:pk>/diplomacy/documents/', views.DiplomaticDocumentListView.as_view(), name='diplomatic_documents'),
    path('countries/<int:pk>/diplomacy/negotiations/', views.DiplomaticNegotiationCreateView.as_view(), name='diplomatic_negotiation_create'),
    path('countries/<int:pk>/diplomacy/statements/', views.DiplomaticStatementCreateView.as_view(), name='diplomatic_statement_create'),
    path('diplomacy/documents/<int:document_id>/', views.DiplomaticDocumentDetailView.as_view(), name='diplomatic_document_detail'),
    path('countries/<int:pk>/release/', views.CountryReleaseView.as_view(), name='country_release'),
    path('countries/<int:pk>/buy/', views.CountryBuyItemView.as_view(), name='country_buy'),
    path('countries/<int:pk>/buildings/', views.CountryBuildingsView.as_view(), name='country_buildings'),
    path('countries/<int:pk>/build/', views.CountryBuildView.as_view(), name='country_build'),
    path('countries/<int:pk>/units/', views.CountryUnitsView.as_view(), name='country_units'),
    path('countries/<int:pk>/recruit/', views.CountryRecruitView.as_view(), name='country_recruit'),
    path('countries/<int:pk>/tax/', views.CountryTaxView.as_view(), name='country_tax'),
    path('countries/<int:pk>/research/', views.CountryResearchView.as_view(), name='country_research'),
    path('countries/<int:pk>/research/start/', views.CountryResearchStartView.as_view(), name='country_research_start'),
    path('countries/<int:pk>/attack/', views.CountryAttackView.as_view(), name='country_attack'),
    path('countries/<int:pk>/provinces/', views.CountryProvincesView.as_view(), name='country_provinces'),
    path('countries/<int:pk>/forces/', views.CountryForcesView.as_view(), name='country_forces'),
    path('countries/<int:pk>/deploy/', views.CountryDeployView.as_view(), name='country_deploy'),
    path('countries/<int:pk>/movements/', views.CountryMovementsView.as_view(), name='country_movements'),
    path('countries/<int:pk>/movement/create/', views.CountryMovementCreateView.as_view(), name='country_movement_create'),

    # Alliance
    path('alliances/', views.AllianceListView.as_view(), name='alliance_list'),
    path('countries/<int:pk>/alliances/create/', views.CountryAllianceCreateView.as_view(), name='country_alliance_create'),
    path('countries/<int:pk>/alliances/join/', views.CountryAllianceJoinView.as_view(), name='country_alliance_join'),
    path('countries/<int:pk>/alliances/leave/', views.CountryAllianceLeaveView.as_view(), name='country_alliance_leave'),
    path('countries/<int:pk>/alliances/disband/', views.CountryAllianceDisbandView.as_view(), name='country_alliance_disband'),
    path('countries/<int:pk>/alliances/<int:alliance_id>/messages/', views.AllianceMessagesView.as_view(), name='alliance_messages'),

    # Diplomacy
    path('countries/<int:pk>/diplomacy/', views.CountryDiplomacyView.as_view(), name='country_diplomacy'),
    path('countries/<int:pk>/diplomacy/propose/', views.CountryDiplomacyProposeView.as_view(), name='country_diplomacy_propose'),
    path('countries/<int:pk>/diplomacy/<int:relation_id>/', views.CountryDiplomacyRespondView.as_view(), name='country_diplomacy_respond'),
    path('countries/<int:pk>/diplomacy/<int:relation_id>/delete/', views.CountryDiplomacyRemoveView.as_view(), name='country_diplomacy_remove'),

    # Unrest
    path('countries/<int:pk>/unrest/', views.CountryUnrestView.as_view(), name='country_unrest'),
    path('countries/<int:pk>/unrest/suppress/<int:unrest_id>/', views.CountryUnrestSuppressView.as_view(), name='country_unrest_suppress'),

    # Diplomatic Letters
    path('worlds/<int:pk>/letters/', views.DiplomaticLetterListView.as_view(), name='letter_list'),
    path('countries/<int:pk>/letters/send/', views.DiplomaticLetterSendView.as_view(), name='letter_send'),
    path('worlds/<int:pk>/letters/<int:lid>/read/', views.DiplomaticLetterReadView.as_view(), name='letter_read'),

    # Spy Operations
    path('countries/<int:pk>/spy/', views.SpyOperationView.as_view(), name='spy_operation'),

    # ═══ War & Battle System ═══
    path('wars/declare/', views.WarDeclareView.as_view(), name='war_declare'),
    path('wars/resolve/', views.WarResolveView.as_view(), name='war_resolve'),
    path('wars/', views.WarListView.as_view(), name='war_list'),
    path('battles/create/', views.CreateBattleView.as_view(), name='create_battle'),
    path('battles/<int:battle_id>/', views.GetBattleView.as_view(), name='get_battle'),
    path('battles/<int:battle_id>/advance/', views.AdvanceBattleView.as_view(), name='advance_battle'),
    path('battles/<int:battle_id>/deploy/', views.FrontDeployView.as_view(), name='front_deploy'),
    path('battles/<int:battle_id>/commander/assign/', views.CommanderAssignView.as_view(), name='commander_assign'),
    path('battles/<int:battle_id>/report/', views.BattleReportView.as_view(), name='battle_report'),

    # ═══ Infrastructure & Economy ═══
    # Power Plants
    path('countries/<int:pk>/power-plants/', views.PowerPlantListView.as_view(), name='power_plant_list'),
    path('countries/<int:pk>/power-plants/create/', views.PowerPlantCreateView.as_view(), name='power_plant_create'),

    # Mines
    path('countries/<int:pk>/mines/', views.MineListView.as_view(), name='mine_list'),
    path('countries/<int:pk>/mines/create/', views.MineCreateView.as_view(), name='mine_create'),
    path('countries/<int:pk>/mines/<int:mine_id>/upgrade/', views.MineUpgradeView.as_view(), name='mine_upgrade'),

    # Defense Factories
    path('countries/<int:pk>/defense-factories/', views.DefenseFactoryListView.as_view(), name='defense_factory_list'),
    path('countries/<int:pk>/defense-factories/create/', views.DefenseFactoryCreateView.as_view(), name='defense_factory_create'),
    path('countries/<int:pk>/defense-factories/<int:factory_id>/upgrade/', views.DefenseFactoryUpgradeView.as_view(), name='defense_factory_upgrade'),

    # Trade Routes
    path('countries/<int:pk>/trade-routes/', views.TradeRouteListView.as_view(), name='trade_route_list'),
    path('countries/<int:pk>/trade-routes/create/', views.TradeRouteCreateView.as_view(), name='trade_route_create'),
    path('countries/<int:pk>/trade-routes/<int:route_id>/cancel/', views.TradeRouteCancelView.as_view(), name='trade_route_cancel'),

    # Sanctions
    path('countries/<int:pk>/sanctions/', views.SanctionListView.as_view(), name='sanction_list'),
    path('countries/<int:pk>/sanctions/impose/', views.SanctionImposeView.as_view(), name='sanction_impose'),

    # Nuclear Program
    path('countries/<int:pk>/nuclear/', views.NuclearProgramView.as_view(), name='nuclear_program'),
    path('countries/<int:pk>/nuclear/start/', views.NuclearProgramStartView.as_view(), name='nuclear_start'),
    path('countries/<int:pk>/nuclear/launch/', views.NuclearProgramLaunchView.as_view(), name='nuclear_launch'),

    # Satellites
    path('countries/<int:pk>/satellites/', views.SatelliteListView.as_view(), name='satellite_list'),
    path('countries/<int:pk>/satellites/launch/', views.SatelliteLaunchView.as_view(), name='satellite_launch'),

    # ═══ Military Equipment Shop ═══
    path('countries/<int:pk>/shop/', views.EquipmentShopView.as_view(), name='equipment_shop'),
    path('countries/<int:pk>/inventory/', views.CountryInventoryView.as_view(), name='country_inventory'),
    path('countries/<int:pk>/shop/buy/', views.EquipmentBuyView.as_view(), name='equipment_buy'),
    path('countries/<int:pk>/shop/sell/', views.EquipmentSellView.as_view(), name='equipment_sell'),

    # ═══ Unified Infrastructure ═══
    path('infra-catalog/', views.InfraCatalogView.as_view(), name='infra_catalog'),
    path('countries/<int:pk>/infra/', views.CountryInfraListView.as_view(), name='country_infra_list'),
    path('countries/<int:pk>/infra/build/', views.CountryInfraBuildView.as_view(), name='country_infra_build'),
    path('countries/<int:pk>/infra/<int:infra_id>/upgrade/', views.CountryInfraUpgradeView.as_view(), name='country_infra_upgrade'),

    # ═══ Map-First Endpoints ═══
    path('worlds/<int:pk>/map/', views.WorldMapView.as_view(), name='world_map'),
    path('provinces/<int:pk>/', views.ProvinceDetailView.as_view(), name='province_detail'),
    path('countries/<int:pk>/summary/', views.CountrySummaryView.as_view(), name='country_summary'),
    path('countries/<int:pk>/collect-income/', views.CollectOfflineIncomeView.as_view(), name='country_collect_income'),
    path('countries/<int:pk>/path/<int:to_id>/', views.ProvincePathView.as_view(), name='country_province_path'),
    path('countries/<int:pk>/war-overview/', views.WarOverviewView.as_view(), name='country_war_overview'),
    path('countries/<int:pk>/enemy-provinces/<int:enemy_id>/', views.EnemyProvincesView.as_view(), name='country_enemy_provinces'),
    path('countries/<int:pk>/province-attack/', views.ProvinceAttackView.as_view(), name='country_province_attack'),

    # ═══ Commanders ═══
    path('countries/<int:pk>/commanders/', views.CommanderListCreateView.as_view(), name='country_commanders'),

    # Operational / strategic layer (owner-only): armies, movements,
    # battles, supply routes, construction and air/naval posture.
    path('countries/<int:pk>/strategy/', views.CountryStrategyView.as_view(), name='country_strategy'),
    path('countries/<int:pk>/strategy/summary/', views.CountryStrategySummaryView.as_view(), name='country_strategy_summary'),

    # ═══ Player HQ ═══
    path('me/hq/', views.PlayerHQView.as_view(), name='player_hq'),
    path('me/notifications/', views.NotificationListView.as_view(), name='notification_list'),

    # ═══ Equipment Catalog ═══
    path('equipment-catalog/', views.EquipmentCatalogView.as_view(), name='equipment_catalog'),
    path('countries/<int:pk>/equipment-catalog/', views.CountryEquipmentCatalogView.as_view(), name='country_equipment_catalog'),

    # ═══ Battle Endpoints ═══
    path('battles/', views.BattleListCreateView.as_view(), name='battle_list_create'),
    path('battles/<int:battle_id>/events/', views.BattleEventsView.as_view(), name='battle_events'),
    # Frontend calls these without a trailing slash; both are registered.
    path('battles/<int:battle_id>/deploy', views.FrontDeployView.as_view(), name='battle_deploy_noslash'),
    path('battles/<int:battle_id>/report', views.BattleReportView.as_view(), name='battle_report_noslash'),
    path('battles/<int:battle_id>/undeploy', views.BattleUndeployView.as_view(), name='battle_undeploy'),
    path('battles/<int:battle_id>/assign-commander', views.BattleAssignCommanderView.as_view(), name='battle_assign_commander'),
    path('battles/<int:battle_id>/command', views.BattleCommandView.as_view(), name='battle_command'),
    path('battles/<int:battle_id>/retreat', views.BattleRetreatView.as_view(), name='battle_retreat'),
    path('battles/<int:battle_id>/cancel', views.BattleCancelView.as_view(), name='battle_cancel'),

    # ═══ Market ═══
    path('offers/', views.OfferListView.as_view(), name='offer_list'),
    path('countries/<int:pk>/market/create/', views.MarketCreateOfferView.as_view(), name='market_create_offer'),
    path('countries/<int:pk>/market/buy/<int:offer_id>/', views.MarketBuyOfferView.as_view(), name='market_buy_offer'),
    path('countries/<int:pk>/market/cancel/<int:offer_id>/', views.MarketCancelOfferView.as_view(), name='market_cancel_offer'),

    # ═══ Client-compat aliases (frontend paths without /send/ or /delete/) ═══
    path('countries/<int:pk>/letters/', views.DiplomaticLetterSendView.as_view(), name='letter_send_alias'),
    path('countries/<int:pk>/inventory/buy/', views.EquipmentBuyView.as_view(), name='inventory_buy_alias'),
]
