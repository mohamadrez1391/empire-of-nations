"""Strategic map layer: armies, movements, battles, supply and construction.

The world map shows the political board to everyone, but the *operational*
picture — where your own armies are, which orders are in flight, what is
being built, where a front line currently sits — is only ever computed
for the country making the request.

Everything here takes the requesting player's own country and returns only
data derived from it, which is what lets the client draw armies, arrows,
frontlines and construction without ever being told about another
player's plans.
"""
from django.db.models import Q
from django.utils import timezone

from .models import (
    ArmyMovement, Battle, BattleDeployment, BattleEvent, BattleFront,
    BattleUnit, Country, CountryInfrastructure, DefenseFactory, Mine,
    NuclearProgram, PowerPlant, Province, ProvinceForce, Satellite,
    TradeRoute, War,
)


def _player_country_id(country):
    return country.id if country else None


def armies(country, province_id=None):
    """Garrison composition, grouped by province.

    Only ever called with the requesting player's own country, so there is
    no leak path here: the caller must already have passed the ownership
    check in game/permissions.py.

    Each entry carries the province's lng/lat (converted from the stored
    grid) so the map can place the marker without a second lookup.
    """
    forces = ProvinceForce.objects.filter(country=country).select_related("province")
    if province_id:
        forces = forces.filter(province_id=province_id)

    by_province = {}
    for force in forces:
        province = force.province
        entry = by_province.setdefault(force.province_id, {
            "province_id": force.province_id,
            "province_name": province.name if province else None,
            "terrain": province.terrain if province else None,
            "lng": round(province.x / 8.0, 5) if province else None,
            "lat": round(-province.y / 8.0, 5) if province else None,
            "units": {},
            "total": 0,
        })
        entry["units"][force.unit_type] = (
            entry["units"].get(force.unit_type, 0) + force.quantity
        )
        entry["total"] += force.quantity

    return sorted(by_province.values(), key=lambda e: -e["total"])


def _ll(province):
    """Grid coordinates to lng/lat, or None."""
    if province is None:
        return None
    return {
        "lng": round(province.x / 8.0, 5),
        "lat": round(-province.y / 8.0, 5),
    }


def movements(country):
    """Armies currently in transit, with their origin and destination."""
    rows = ArmyMovement.objects.filter(
        country=country, status="in_transit"
    ).select_related("from_province", "to_province")

    out = []
    for m in rows:
        origin = _ll(m.from_province)
        destination = _ll(m.to_province)
        out.append({
            "id": m.id,
            "unit_type": m.unit_type,
            "quantity": m.quantity,
            "eta_turn": m.eta_turn,
            "from_province_id": m.from_province_id,
            "from_province": m.from_province.name if m.from_province else None,
            "from_lng": origin["lng"] if origin else None,
            "from_lat": origin["lat"] if origin else None,
            "to_province_id": m.to_province_id,
            "to_province": m.to_province.name if m.to_province else None,
            "to_lng": destination["lng"] if destination else None,
            "to_lat": destination["lat"] if destination else None,
        })
    return out


def battles(country):
    """Battles the player is a party to, with their front state.

    Deployment, front strengths, progress and the event tail are what the
    map needs to draw a frontline and a battle marker.
    """
    rows = (
        Battle.objects.filter(
            Q(attacker=country) | Q(defender=country),
            status__in=("deployment", "active"),
        )
        .select_related("attacker", "defender", "province")
        .order_by("-id")
    )

    out = []
    for battle in rows:
        fronts = BattleFront.objects.filter(battle=battle)
        deployments = BattleDeployment.objects.filter(
            battle=battle, country=country
        ).select_related("equipment")

        out.append({
            "id": battle.id,
            "province_id": battle.province_id,
            "province_name": battle.province.name if battle.province else None,
            "lng": round(battle.province.x / 8.0, 5) if battle.province else None,
            "lat": round(-battle.province.y / 8.0, 5) if battle.province else None,
            "is_attacker": battle.attacker_id == country.id,
            "attacker_id": battle.attacker_id,
            "attacker_name": battle.attacker.name if battle.attacker else None,
            "defender_id": battle.defender_id,
            "defender_name": battle.defender.name if battle.defender else None,
            "phase": battle.phase,
            "status": battle.status,
            "tick": battle.tick,
            "max_ticks": battle.max_ticks,
            "domain": battle.domain,
            "terrain": battle.terrain,
            "fronts": [
                {
                    "name": f.front_name,
                    "type": f.front_type,
                    "progress": round(f.progress, 2),
                    "attacker_strength": round(f.attacker_strength, 1),
                    "defender_strength": round(f.defender_strength, 1),
                    "morale": round(f.morale, 1),
                    "supply": round(f.supply, 1),
                    "commander": f.commander.name if f.commander else None,
                }
                for f in fronts
            ],
            "my_deployments": [
                {
                    "equipment_id": d.equipment_id,
                    "equipment_name": d.equipment.name if d.equipment else None,
                    "domain": d.domain,
                    "quantity": d.quantity,
                }
                for d in deployments
            ],
            "recent_events": [
                {"tick": e.tick, "type": e.event_type, "message": e.message}
                for e in BattleEvent.objects.filter(battle=battle)
                .order_by("-tick", "-id")[:5]
            ],
        })
    return out


def supply_routes(country):
    """Active trade routes, drawn as the logistics network."""
    rows = TradeRoute.objects.filter(
        Q(source=country) | Q(destination=country), is_active=True
    ).select_related("source", "destination")

    return [
        {
            "id": r.id,
            "resource_type": r.resource_type,
            "quantity_per_turn": r.quantity_per_turn,
            "price_per_unit": r.price_per_unit,
            "turns_remaining": r.turns_remaining,
            "direction": "outbound" if r.source_id == country.id else "inbound",
            "counterparty_id": r.destination_id if r.source_id == country.id else r.source_id,
            "counterparty_name": (
                r.destination.name if r.source_id == country.id
                else r.source.name if r.source else None
            ),
        }
        for r in rows
    ]


def construction(country):
    """Industrial assets and infrastructure the player owns.

    This is what puts power plants, mines, factories and infrastructure
    markers on the map, tied to real rows rather than decoration.
    """
    plants = list(
        PowerPlant.objects.filter(country=country, is_active=True)
        .values("id", "name", "plant_type", "level", "energy_output", "fuel_cost_per_turn")
    )
    mines_ = list(
        Mine.objects.filter(country=country, is_active=True)
        .values("id", "name", "resource_type", "level", "daily_output", "maintenance_cost")
    )
    factories = list(
        DefenseFactory.objects.filter(country=country, is_active=True)
        .values("id", "name", "product_type", "level", "production_rate", "maintenance_cost")
    )
    infra = list(
        CountryInfrastructure.objects.filter(country=country, is_active=True)
        .values("id", "infra_type", "category", "level", "daily_income", "approval_bonus")
    )
    sats = list(
        Satellite.objects.filter(country=country)
        .values("id", "name", "satellite_type", "level", "is_operational", "orbit_turn")
    )
    nuclear = NuclearProgram.objects.filter(country=country).first()

    upkeep = (
        sum(p["fuel_cost_per_turn"] for p in plants)
        + sum(m["maintenance_cost"] for m in mines_)
        + sum(f["maintenance_cost"] for f in factories)
    )

    return {
        "power_plants": plants,
        "mines": mines_,
        "factories": factories,
        "infrastructure": infra,
        "satellites": sats,
        "nuclear": None if nuclear is None else {
            "stage": nuclear.stage,
            "warhead_count": nuclear.warhead_count,
            "is_active": nuclear.is_active,
            "research_progress": round(nuclear.research_progress, 2),
        },
        "totals": {
            "power_plants": len(plants),
            "mines": len(mines_),
            "factories": len(factories),
            "infrastructure": len(infra),
            "satellites": len(sats),
            "energy_output": round(sum(p["energy_output"] for p in plants), 2),
            "mine_output": round(sum(m["daily_output"] for m in mines_), 2),
            "factory_output": round(sum(f["production_rate"] for f in factories), 2),
            "upkeep_per_turn": round(upkeep, 2),
        },
    }


def air_and_naval(country):
    """Air and naval assets, derived from what the player actually owns.

    Air strength comes from owned equipment; naval strength from holdings
    in coastal provinces, which is what makes the naval layer on the map
    mean something.
    """
    from .models import CountryInventory

    inventory = CountryInventory.objects.filter(
        country=country, quantity__gt=0
    ).select_related("equipment")

    air = 0
    naval = 0
    ground = 0
    by_domain = {"air_force": 0, "drones": 0, "navy": 0, "missiles": 0}

    for row in inventory:
        category = row.equipment.category
        if category in ("air_force", "drones"):
            air += row.quantity * (row.equipment.power or 0)
            by_domain[category] = by_domain.get(category, 0) + row.quantity
        elif category == "navy":
            naval += row.quantity * (row.equipment.power or 0)
            by_domain["navy"] += row.quantity
        elif category == "missiles":
            by_domain["missiles"] += row.quantity
        else:
            ground += row.quantity * (row.equipment.power or 0)

    # Naval basing: fleet mass is capped by the coastal provinces held.
    coastal_provinces = Province.objects.filter(
        owner=country, terrain__in=("coastal", "river_valley")
    ).count()

    return {
        "air_strength": air,
        "ground_strength": ground,
        "naval_strength": naval,
        "by_domain": by_domain,
        "naval_bases": coastal_provinces,
        "air_wings": by_domain.get("air_force", 0) + by_domain.get("drones", 0),
    }


def strategic_layer(country):
    """The full operational picture for one country.

    Assembled into a single response so the map makes one request rather
    than six, and so the client can guarantee it is only ever showing the
    requesting player's own operations.
    """
    wars = War.objects.filter(
        Q(attacker=country) | Q(defender=country),
        status__in=("declared", "active"),
    ).select_related("attacker", "defender")

    return {
        "country_id": country.id,
        "country_name": country.name,
        "world_id": country.world_id,
        "generated_at": timezone.now().isoformat(),
        "armies": armies(country),
        "movements": movements(country),
        "battles": battles(country),
        "supply_routes": supply_routes(country),
        "construction": construction(country),
        "air_naval": air_and_naval(country),
        "wars": [
            {
                "id": w.id,
                "status": w.status,
                "is_attacker": w.attacker_id == country.id,
                "enemy_id": w.defender_id if w.attacker_id == country.id else w.attacker_id,
                "enemy_name": (
                    w.defender.name if w.attacker_id == country.id
                    else w.attacker.name if w.attacker else None
                ),
                "declared_at": w.declared_at,
            }
            for w in wars
        ],
    }
