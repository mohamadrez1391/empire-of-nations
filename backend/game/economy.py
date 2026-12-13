"""Economy calculations — income rates, offline accrual and province valuation.

The per-turn figures here MUST stay consistent with
``services._recalculate_country`` so that offline collection never
disagrees with a world advance. Both paths share the helpers below.
"""
from datetime import timedelta

from django.utils import timezone

from .models import (
    Country, GlobalEvent, Province, CountryInfrastructure,
)
from .services import BUILDING_CATALOG, GOVERNMENT_MODIFIERS, UNIT_CATALOG
from .infra_catalog import get_infra_income

# Real seconds that make up one game turn. Used to convert wall-clock
# elapsed time into an equivalent number of turns for offline income.
SECONDS_PER_TURN = 3600

# Offline accrual is capped so that a long absence cannot produce an
# absurd jackpot. Six hours of catch-up is the ceiling.
MAX_OFFLINE_TURNS = 6


def government_modifier(country):
    return GOVERNMENT_MODIFIERS.get(
        country.government_type, GOVERNMENT_MODIFIERS["republic"]
    )


def _event_multipliers(world_id):
    """Aggregate the multipliers of every active global event in a world."""
    income_mult = 1.0
    gdp_mult = 1.0
    for event in GlobalEvent.objects.filter(world_id=world_id, is_active=True):
        income_mult *= event.effect_treasury_mult
        gdp_mult *= event.effect_gdp_mult
    return income_mult, gdp_mult


def _research_bonus(country, field):
    bonus = 1.0
    for project in country.research_projects.filter(field=field):
        bonus += project.level * 0.05
    return bonus


def income_breakdown(country):
    """Full, itemised income report for one country.

    Returns a dict with the gross components, the net per-turn figure and
    the multipliers that were applied. Used by the country summary
    endpoint and by offline collection.
    """
    govt = government_modifier(country)

    base_income = 200 + (country.tax_rate * 10)

    building_income = sum(
        BUILDING_CATALOG.get(b.kind, {}).get("income", 0) * b.quantity
        for b in country.buildings.all()
    )

    province_bonus = sum(
        p.resource_bonus * _terrain_yield(p.terrain)
        for p in country.provinces.all()
    )

    infra_income = sum(
        get_infra_income(i.infra_type, i.level)
        for i in country.infrastructures.filter(is_active=True)
    )

    research_bonus = _research_bonus(country, "economy")
    income_mult, gdp_mult = _event_multipliers(country.world_id)

    gross = (base_income + building_income + province_bonus + infra_income) \
        * govt["income"] * research_bonus * income_mult

    upkeep = sum(
        UNIT_CATALOG.get(u.unit_type, {}).get("upkeep_treasury", 0) * u.quantity
        for u in country.units.all()
    )

    return {
        "base_income": round(base_income, 2),
        "building_income": round(building_income, 2),
        "province_income": round(province_bonus, 2),
        "infrastructure_income": round(infra_income, 2),
        "research_bonus": round(research_bonus, 3),
        "government_income_mult": govt["income"],
        "event_income_mult": round(income_mult, 3),
        "event_gdp_mult": round(gdp_mult, 3),
        "gross_income": round(gross, 2),
        "army_upkeep": round(upkeep, 2),
        "net_income": round(gross - upkeep, 2),
    }


# Terrain multipliers on a province's resource yield. Mountains and tundra
# are poor, river valleys and coastal provinces are rich.
TERRAIN_YIELD = {
    "plains": 1.0,
    "grassland": 1.1,
    "forest": 0.9,
    "hills": 0.8,
    "mountain": 0.5,
    "desert": 0.4,
    "marsh": 0.6,
    "urban": 1.5,
    "coastal": 1.2,
    "river_valley": 1.6,
    "tundra": 0.3,
    "jungle": 0.7,
}


def _terrain_yield(terrain):
    return TERRAIN_YIELD.get(terrain, 1.0)


def pending_offline_turns(country, now=None):
    """How many turns of income have accrued since the last collection.

    Countries that have never been collected from are anchored to their
    world start rather than to the epoch, otherwise a brand new country
    would immediately claim a full offline windfall.
    """
    now = now or timezone.now()
    anchor = country.last_income_at
    if anchor is None:
        world_created = country.world.created_at
        anchor = world_created or now
    elapsed = (now - anchor).total_seconds()
    if elapsed <= 0:
        return 0
    return min(int(elapsed // SECONDS_PER_TURN), MAX_OFFLINE_TURNS)


def collect_offline_income(country, now=None):
    """Accrue real-time income into the treasury and reset the anchor.

    Returns a breakdown so the UI can show exactly where the money came
    from. Safe to call repeatedly: each call only pays for the time that
    has passed since the previous one.
    """
    from .models import CountryInfrastructure as _Infra  # noqa: F401  (keeps import graph obvious)
    from . import services

    now = now or timezone.now()
    turns = pending_offline_turns(country, now)
    breakdown = income_breakdown(country)

    if turns == 0:
        return {
            "collected": False,
            "turns": 0,
            "amount": 0.0,
            "treasury": round(country.treasury, 2),
            "breakdown": breakdown,
        }

    amount = breakdown["net_income"] * turns
    gdp_gain = breakdown["gross_income"] * turns * 0.3 * breakdown["event_gdp_mult"]

    country.treasury = max(0.0, country.treasury + amount)
    country.gdp = max(0.0, country.gdp + gdp_gain)
    country.last_income_at = now
    country.save(update_fields=["treasury", "gdp", "last_income_at"])

    services.create_event(
        country.world_id,
        "economy",
        f"{country.name} collected ${round(amount):,} in offline income "
        f"({turns} turn{'s' if turns != 1 else ''}).",
    )

    return {
        "collected": True,
        "turns": turns,
        "amount": round(amount, 2),
        "gdp_gain": round(gdp_gain, 2),
        "treasury": round(country.treasury, 2),
        "gdp": round(country.gdp, 2),
        "next_turn_at": (now + timedelta(seconds=SECONDS_PER_TURN)).isoformat(),
        "breakdown": breakdown,
    }


def province_summary(province):
    """Compact payload describing a single province for map tooltips."""
    return {
        "id": province.id,
        "name": province.name or f"Province {province.id}",
        "iso_code": province.iso_code,
        "owner_id": province.owner_id,
        "owner_name": province.owner.name if province.owner else None,
        "terrain": province.terrain,
        "defense_level": province.defense_level,
        "resource_bonus": province.resource_bonus,
        "income": round(province.resource_bonus * _terrain_yield(province.terrain), 2),
        "neighbors": list(
            province.neighbors.values_list("id", flat=True)
        ),
    }


def country_summary(country):
    """Headline figures for the country overview / HQ panel."""
    provinces = Province.objects.filter(owner=country)
    forces = sum(f.quantity for f in country.province_forces.all())
    breakdown = income_breakdown(country)

    from .models import War, Commander, ResearchProject

    active_wars = War.objects.filter(
        world=country.world, status__in=("declared", "active")
    ).filter(models_q_attack_defend(country))

    research = country.research_projects.filter(is_active=True).first()

    return {
        "country_id": country.id,
        "name": country.name,
        "world_id": country.world_id,
        "status": country.status,
        "government_type": country.government_type,
        "leader_name": country.leader_name,
        "population": country.population,
        "treasury": round(country.treasury, 2),
        "gdp": round(country.gdp, 2),
        "energy": country.energy,
        "manpower": country.manpower,
        "military_power": country.military_power,
        "technology_level": country.technology_level,
        "public_approval": round(country.public_approval, 2),
        "influence": country.influence,
        "tax_rate": country.tax_rate,
        "at_war": country.at_war,
        "war_exhaustion": round(country.war_exhaustion, 2),
        "province_count": provinces.count(),
        "province_income": round(
            sum(p.resource_bonus * _terrain_yield(p.terrain) for p in provinces), 2
        ),
        "garrisoned_forces": forces,
        "building_count": country.buildings.count(),
        "infrastructure_count": country.infrastructures.filter(is_active=True).count(),
        "equipment_types": country.inventory.count(),
        "commander_count": Commander.objects.filter(country=country).count(),
        "active_wars": active_wars.count(),
        "active_research": (
            {"field": research.field, "progress": round(research.progress, 2),
             "required": research.required_points}
            if research else None
        ),
        "income": breakdown,
        "pending_offline_turns": pending_offline_turns(country),
    }


def models_q_attack_defend(country):
    """Small helper keeping the Q-object construction readable."""
    from django.db.models import Q

    return Q(attacker=country) | Q(defender=country)
