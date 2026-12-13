"""Battle engine for Nationcraft — deterministic grand-strategy combat.

Ported from FastAPI async engine to Django sync ORM. Preserves all combat
mechanics: three-front combat (GROUND / AIR / NAVAL), equipment-based
deployment, commander bonuses, terrain effects, war logistics, front
progress/breakthrough/province capture, AI defense, deterministic damage.

The engine uses NO randomness. Identical battle state always produces
identical results.
"""
from datetime import datetime, timezone
from typing import Optional
import copy

from django.db import transaction
from django.db.models import Q, Sum

from .models import (
    Country, Commander, Battle, CombatLog, World, DiplomaticRelation,
    Province, Building, CountryInventory, MilitaryEquipment, LiveEvent,
    BattleFront, BattleUnit, BattleEvent, BattleDamage, BattleCasualty,
    BattleSupply, BattleProvince, CommanderAssignment, War,
)


# ─────────────────────────────────────────────────────────────
# Domain / counter / terrain / tactic tables
# ─────────────────────────────────────────────────────────────
DOMAINS = ["ground", "air", "naval"]
STRATEGIC_CATS = {"missiles", "space", "cyber", "special"}

CATEGORY_DOMAIN = {
    "infantry": "ground", "armor": "ground", "artillery": "ground",
    "air_force": "air", "drones": "air", "air_defense": "air",
    "navy": "naval",
    "missiles": "strategic", "space": "strategic",
    "cyber": "strategic", "special": "strategic",
}

STRONG_AGAINST = {
    "armor": ["infantry"],
    "artillery": ["armor", "infantry"],
    "infantry": [],
    "air_force": ["air_force", "drones", "air_defense"],
    "drones": ["armor", "infantry", "artillery"],
    "air_defense": ["air_force", "drones"],
    "navy": ["navy"],
    "missiles": ["armor", "navy", "air_force"],
    "special": ["infantry"],
}
WEAK_AGAINST = {
    "infantry": ["armor", "artillery", "air_force"],
    "armor": ["artillery", "drones"],
    "artillery": ["infantry", "air_force", "drones"],
    "air_force": ["air_defense"],
    "drones": ["air_defense"],
    "navy": [],
}

TERRAIN_MOD = {
    "plains":    {"ground": 1.0,  "air": 1.0,  "naval": 1.0},
    "mountain":  {"ground": 0.8,  "air": 1.1,  "naval": 0.9},
    "desert":    {"ground": 0.85, "air": 1.0,  "naval": 1.0},
    "forest":    {"ground": 0.95, "air": 0.95, "naval": 1.0},
    "urban":     {"ground": 1.1,  "air": 0.9,  "naval": 1.0},
    "hills":     {"ground": 0.9,  "air": 1.0,  "naval": 1.0},
    "coastal":   {"ground": 1.0,  "air": 1.0,  "naval": 1.1},
    "island":    {"ground": 0.9,  "air": 1.05, "naval": 1.1},
}
VALID_TERRAINS = set(TERRAIN_MOD)

TERRAIN_CAT_MOD = {
    "mountain": {"armor": 0.7,  "infantry": 1.15, "artillery": 0.85, "defense": 1.2},
    "forest":   {"armor": 0.8,  "infantry": 1.1,  "artillery": 0.9,  "defense": 1.1},
    "urban":    {"armor": 0.85, "infantry": 1.1,  "artillery": 0.9,  "defense": 1.25},
    "hills":    {"armor": 0.9,  "infantry": 1.05, "artillery": 1.1,  "defense": 1.1},
    "desert":   {"armor": 1.05, "infantry": 0.95, "artillery": 1.05, "defense": 0.95},
}

ORDERS = [
    "attack", "defend", "hold", "advance", "retreat",
    "blitz", "raid", "ambush",
    "bombard", "recon", "air_super", "blockade", "escort", "patrol",
]

TACTIC_MOD = {
    "advance":    {"ground": 1.1,  "air": 1.05, "naval": 1.05},
    "attack":     {"ground": 1.15, "air": 1.15, "naval": 1.15},
    "blitz":      {"ground": 1.2,  "air": 1.1,  "naval": 1.0},
    "raid":       {"ground": 1.05, "air": 1.1,  "naval": 1.15},
    "ambush":     {"ground": 1.15, "air": 1.0,  "naval": 1.05},
    "defend":     {"ground": 1.15, "air": 1.0,  "naval": 1.0},
    "hold":       {"ground": 1.0,  "air": 1.0,  "naval": 1.0},
    "retreat":    {"ground": 0.6,  "air": 0.6,  "naval": 0.6},
    "bombard":    {"ground": 1.05, "air": 1.2,  "naval": 1.0},
    "recon":      {"ground": 1.0,  "air": 1.1,  "naval": 1.0},
    "air_super":  {"ground": 1.0,  "air": 1.2,  "naval": 1.0},
    "blockade":   {"ground": 1.0,  "air": 1.0,  "naval": 1.25},
    "escort":     {"ground": 1.0,  "air": 1.0,  "naval": 1.15},
    "patrol":     {"ground": 1.0,  "air": 1.0,  "naval": 1.05},
}

MAX_TICKS = 12
DAMAGE_INTENSITY = 0.16

DAMAGE_CONDITIONS = [
    (0.10, "normal", 1.0),
    (0.30, "light_damage", 0.9),
    (0.55, "damaged", 0.75),
    (0.80, "heavy_damage", 0.55),
    (1.01, "critical", 0.35),
]

SUPPLY_PER_UNIT_DEPLOY = 0.5
SUPPLY_PER_UNIT_TICK = 0.15
AMMO_USE = {"ground": 0.25, "air": 0.4, "naval": 0.4}
FUEL_USE = {
    "infantry": 0.05, "armor": 0.4, "artillery": 0.4, "defense": 0.3,
    "air_force": 0.7, "drones": 0.5, "air_defense": 0.3,
    "navy": 0.9, "missiles": 0.3, "space": 0.2, "cyber": 0.1, "special": 0.2,
}
SHORTAGE_THRESHOLD = 30.0
UPKEEP_RATE = 0.01
MOBILIZATION_FEE = 2_000_000
PROVINCE_DEFENSE_POWER = 25.0
BREAKTHROUGH_PROGRESS = 100.0

ERA_BAND = {"ww1": 60, "ww2": 220, "cold_war": 420, "modern": 1e9}
AI_DEF_TACTIC = {"ground": "defend", "air": "air_super", "naval": "escort"}
AI_COUNTER_TACTIC = {"ground": "attack", "air": "attack", "naval": "attack"}
AI_RETREAT_TACTIC = "retreat"

_AI_GROUND_PLAN = [("infantry", 0.45), ("armor", 0.22), ("artillery", 0.18), ("defense", 0.15)]
_AI_AIR_PLAN = [("air_force", 0.45), ("air_defense", 0.35), ("drones", 0.20)]
_AI_NAVAL_PLAN = [("navy", 1.0)]
_AI_CAT_DOMAIN = {
    "infantry": "ground", "armor": "ground", "artillery": "ground", "defense": "ground",
    "air_force": "air", "drones": "air", "air_defense": "air", "navy": "naval",
}


def _utc():
    return datetime.now(timezone.utc)


def _snapshot(battle):
    """Force JSON field saves."""
    battle.save(update_fields=["deployment", "front_state", "battle_events", "result", "logistics", "orders"])


def era_compatible(eq_era, world_era):
    eq_era = (eq_era or "modern").lower()
    world_era = (world_era or "modern").lower()
    if eq_era in ("any", "common", world_era):
        return True
    return world_era in ("modern", "cold_war")


def counter_bonus(my_cats, opp_cats):
    mult = 1.0
    opp = set(opp_cats)
    for c in set(my_cats):
        strong = set(STRONG_AGAINST.get(c, []))
        weak = set(WEAK_AGAINST.get(c, []))
        if strong & opp:
            mult += 0.12 * len(strong & opp)
        if weak & opp:
            mult -= 0.10 * len(weak & opp)
    return max(0.6, min(1.5, mult))


def init_fronts():
    out = {}
    for d in DOMAINS:
        out[d] = {
            "attacker": {"power": 0, "raw": 0, "morale": 100, "supply": 100,
                         "commander_id": None, "tactic": "advance"},
            "defender": {"power": 0, "raw": 0, "morale": 100, "supply": 100,
                         "commander_id": None, "tactic": "defend"},
            "status": "stable",
            "progress": 0.0,
            "superiority": "contested",
        }
    out["totals"] = {"attacker": 0, "defender": 0}
    return out


def init_logistics():
    return {
        side: {"supply": 100.0, "fuel": 100.0, "ammo": 100.0,
               "warned": [],
               "consumed": {"supply": 0.0, "fuel": 0.0, "ammo": 0.0}}
        for side in ("attacker", "defender")
    }


def damage_condition(lost, deployed):
    if not deployed:
        return "normal", 1.0
    ratio = max(0.0, min(1.0, (lost or 0) / deployed))
    for threshold, name, mult in DAMAGE_CONDITIONS:
        if ratio < threshold:
            return name, mult
    return "critical", 0.35


def _stack_terrain_mult(category, terrain, side):
    mult = TERRAIN_CAT_MOD.get(terrain, {}).get(category, 1.0)
    if side == "attacker" and mult > 1.0 and category in ("infantry", "defense"):
        mult = 1.0
    return mult


# ─────────────────────────────────────────────────────────────
# Inventory / availability helpers (Django ORM)
# ─────────────────────────────────────────────────────────────

def get_equipment_catalog(world_era=None):
    """Build equipment catalog from MilitaryEquipment model.
    Returns dict: equipment_id (str) -> {name, category, power, cost, ...}
    """
    qs = MilitaryEquipment.objects.filter(is_active=True)
    catalog = {}
    for e in qs:
        eq_id = str(e.id)
        if world_era and not era_compatible(e.era, world_era):
            continue
        catalog[eq_id] = {
            "equipment_id": eq_id,
            "name": e.name,
            "category": e.category,
            "power": e.power,
            "cost": e.price,
            "defense": e.defense,
            "speed": e.speed,
            "range_km": e.range_km,
            "quantity_per_purchase": e.quantity_per_purchase,
            "energy_cost": e.energy_cost,
            "manpower_cost": e.manpower_cost,
            "era": e.era,
        }
    return catalog


def get_country_inventory(country_id, world_era=None):
    """Get available equipment inventory for a country.
    Returns list of dicts with equipment_id, name, category, power, quantity.
    """
    inventory = CountryInventory.objects.filter(
        country_id=country_id, quantity__gt=0
    ).select_related('equipment')

    catalog = get_equipment_catalog(world_era)
    result = []
    for inv in inventory:
        eq = inv.equipment
        eq_id = str(eq.id)
        spec = catalog.get(eq_id)
        if not spec:
            continue
        result.append({
            "equipment_id": eq_id,
            "name": eq.name,
            "category": eq.category,
            "power": eq.power,
            "cost": eq.price,
            "quantity": inv.quantity,
            "era": eq.era,
        })
    return result


def front_capacity(country):
    return 80 + (country.technology_level or 1) * 4


def _side_of(battle, country_id):
    if battle.attacker_id == country_id:
        return "attacker"
    if battle.defender_id == country_id:
        return "defender"
    return None


def _domain_items(deployment, side, domain):
    return deployment.get(side, {}).get(domain, [])


def _recompute_powers(battle, countries):
    """Recompute raw + effective power for every front."""
    deployment = battle.deployment
    logistics = battle.logistics or {}
    cat_cache = {"attacker": {}, "defender": {}}
    strategic = {"attacker": 0, "defender": 0}
    for side in ("attacker", "defender"):
        for domain in DOMAINS:
            items = _domain_items(deployment, side, domain)
            for it in items:
                cat_cache[side].setdefault(domain, set()).add(it["category"])
                if it["category"] in STRATEGIC_CATS:
                    strategic[side] += (it.get("power", 0) or 0) * (it.get("quantity", 0) or 0)

    prov_defense = 0
    if battle.province_id:
        try:
            province = Province.objects.get(id=battle.province_id)
            prov_defense = (province.defense_level or 0) * PROVINCE_DEFENSE_POWER
        except Province.DoesNotExist:
            pass

    air_sup = battle.front_state.get("air", {}).get("superiority", "contested")

    for domain in DOMAINS:
        for side in ("attacker", "defender"):
            opp = "defender" if side == "attacker" else "attacker"
            items = _domain_items(deployment, side, domain)
            raw = 0.0
            for it in items:
                cond, cond_mult = damage_condition(it.get("lost", 0), it.get("deployed", it.get("quantity", 0)))
                it["condition"] = cond
                cat_mult = _stack_terrain_mult(it.get("category", ""), battle.terrain or "plains", side)
                raw += (it.get("power", 0) or 0) * (it.get("quantity", 0) or 0) * cond_mult * cat_mult
            cats = list(cat_cache[side].get(domain, set()))
            opp_cats = list(cat_cache[opp].get(domain, set()))
            c_bonus = counter_bonus(cats, opp_cats)
            country = countries[side]
            tech = 1 + ((country.technology_level or 1) - 1) * 0.03
            fstate = battle.front_state[domain][side]
            commander_id = fstate.get("commander_id")
            cmd = 1.0
            cmd_morale = 1.0
            if commander_id:
                try:
                    commander = Commander.objects.get(id=commander_id)
                    if commander.specialization == domain:
                        cmd = commander.attack_bonus if side == "attacker" else commander.defense_bonus
                    else:
                        cmd = 1 + (commander.attack_bonus - 1) * 0.4
                    cmd_morale = 1 + (commander.morale_bonus - 1) * 0.5
                except Commander.DoesNotExist:
                    pass
            morale = max(0.05, (fstate.get("morale", 100) or 100) / 100)
            supply = max(0.05, (fstate.get("supply", 100) or 100) / 100)
            pool = (logistics.get(side) or {})
            supply_eff = 0.4 + 0.6 * max(0.0, min(1.0, (pool.get("supply", 100) or 0) / 100))
            ammo_eff = 0.3 + 0.7 * max(0.0, min(1.0, (pool.get("ammo", 100) or 0) / 100))
            fuel_eff = 1.0
            if domain in ("air", "naval") or any(
                    (it.get("category") in ("armor", "artillery")) for it in items):
                fuel_eff = 0.5 + 0.5 * max(0.0, min(1.0, (pool.get("fuel", 100) or 0) / 100))
            terrain = TERRAIN_MOD.get(battle.terrain, {}).get(domain, 1.0)
            tactic = TACTIC_MOD.get(fstate.get("tactic", "advance"), {}).get(domain, 1.0)
            air_pressure = 1.0
            if domain == "ground":
                if air_sup == "attacker" and side == "defender":
                    air_pressure = 0.92
                elif air_sup == "defender" and side == "attacker":
                    air_pressure = 0.92
            strategic_flat = strategic[side] / 3.0
            effective = (raw * c_bonus * tech * cmd * cmd_morale * morale * supply
                         * supply_eff * fuel_eff * ammo_eff * tactic * terrain
                         * air_pressure + strategic_flat)
            if domain == "ground" and side == "defender":
                effective += prov_defense
            fstate["raw"] = round(raw, 2)
            fstate["power"] = round(effective, 2)
            fstate["counter"] = round(c_bonus, 2)


# ─────────────────────────────────────────────────────────────
# Defensive AI
# ─────────────────────────────────────────────────────────────

def is_ai_country(country):
    return country.owner_id is None


def _ai_strength(country):
    pop = country.population or 1_000_000
    gdp = country.gdp or 0
    tech = country.technology_level or 1
    tre = country.treasury or 0
    s = 120 + (pop / 1_000_000) * 40 + (gdp / 1_000) * 4 + tech * 30 + (tre / 1e8) * 2
    return int(max(120, min(1800, s)))


def _ai_choose(by_cat, category, band):
    cands = [c for c in (by_cat.get(category) or []) if (c["power"] or 0) <= band]
    if not cands:
        cands = by_cat.get(category) or []
    if not cands:
        return None
    cands = sorted(cands, key=lambda c: c["power"] or 0)
    return cands[len(cands) // 2]


def _ai_item(eq, qty):
    return {
        "equipment_id": eq["equipment_id"], "name": eq["name"],
        "category": eq["category"], "power": eq["power"],
        "quantity": int(qty), "commander_id": None,
    }


def mobilize_defense(battle, defender):
    """AI builds balanced defensive army from real resources."""
    world = defender.world
    era = (getattr(world, "era", None) or "modern").lower()
    band = ERA_BAND.get(era, 1e9)

    catalog = get_equipment_catalog(era)
    by_cat = {}
    for k, v in catalog.items():
        cat = v.get("category")
        if not cat:
            continue
        by_cat.setdefault(cat, []).append({
            "equipment_id": k, "name": v.get("name"),
            "category": cat, "power": v.get("power") or 0,
        })

    strength = _ai_strength(defender)
    total = int(max(8, min(55, round(strength / 20))))
    coastal = not bool((defender.metas or {}).get("landlocked")) if hasattr(defender, 'metas') else True
    if coastal:
        g = round(total * 0.55); a = round(total * 0.30); n = total - g - a
    else:
        g = round(total * 0.65); a = total - g; n = 0

    ddef = battle.deployment.setdefault("defender", {d: [] for d in DOMAINS})
    for d in DOMAINS:
        ddef.setdefault(d, [])
    reserve = {d: [] for d in DOMAINS}

    def add_cat(cat, count, reserve_frac=0.15):
        count = int(count)
        if count <= 0:
            return
        eq = _ai_choose(by_cat, cat, band)
        if not eq:
            return
        dom = _AI_CAT_DOMAIN.get(cat)
        if not dom:
            return
        rcount = int(round(count * reserve_frac))
        dcount = count - rcount
        if dcount > 0:
            ddef[dom].append(_ai_item(eq, dcount))
        if rcount > 0:
            reserve[dom].append(_ai_item(eq, rcount))

    for cat, w in _AI_GROUND_PLAN:
        add_cat(cat, max(1, round(g * w)))
    for cat, w in _AI_AIR_PLAN:
        add_cat(cat, max(1, round(a * w)))
    if n > 0:
        for cat, w in _AI_NAVAL_PLAN:
            add_cat(cat, max(1, round(n * w)))

    cap = front_capacity(defender)
    for d in DOMAINS:
        items = ddef[d]
        used = sum(it["quantity"] for it in items)
        if used > cap:
            scale = cap / used
            for it in items:
                it["quantity"] = max(1, int(it["quantity"] * scale))

    mob_cost = 0.0
    for d in DOMAINS:
        for it in ddef[d]:
            spec = catalog.get(it["equipment_id"]) or {}
            mob_cost += (spec.get("cost", 0) or 0) * (it["quantity"] or 0)
        for it in reserve[d]:
            spec = catalog.get(it["equipment_id"]) or {}
            mob_cost += (spec.get("cost", 0) or 0) * (it["quantity"] or 0) * 0.5
    mob_cost = int(mob_cost * 0.1)
    if mob_cost > 0:
        defender.treasury = max(0, (defender.treasury or 0) - mob_cost)
        defender.save(update_fields=['treasury'])
        _push_event(battle, battle.tick,
                    f"{defender.name} mobilizes for defense (war expenditure ${mob_cost:,}).", "info")

    countries = {"attacker": Country.objects.get(id=battle.attacker_id), "defender": defender}
    for d in DOMAINS:
        if ddef[d]:
            lvl = min(10, max(2, (defender.technology_level or 1) + 1))
            cmd = Commander.objects.create(
                country_id=defender.id, name=f"AI {d.title()} Cmd",
                specialization=d, level=lvl)
            battle.front_state[d]["defender"]["commander_id"] = cmd.id
            battle.front_state[d]["defender"]["tactic"] = AI_DEF_TACTIC.get(d, "defend")

    battle.result["ai_reserve"] = reserve
    _recompute_powers(battle, countries)
    _snapshot(battle)
    return battle


def ai_react(battle, defender, countries):
    """Per-turn defensive reaction."""
    for d in DOMAINS:
        a = battle.front_state[d]["attacker"]["power"] or 0
        dv = battle.front_state[d]["defender"]["power"] or 0
        if dv >= a * 1.15:
            tac = AI_COUNTER_TACTIC.get(d, "attack")
        elif dv < a * 0.30:
            tac = AI_RETREAT_TACTIC
        elif dv < a * 0.60:
            tac = "defend" if d != "air" else "air_super"
        else:
            tac = AI_DEF_TACTIC.get(d, "defend")
        battle.front_state[d]["defender"]["tactic"] = tac

    reserve = battle.result.get("ai_reserve")
    if reserve:
        weak = min(DOMAINS, key=lambda dm:
                   (battle.front_state[dm]["defender"]["power"] or 0) -
                   (battle.front_state[dm]["attacker"]["power"] or 0))
        if (battle.front_state[weak]["defender"]["power"] or 0) < (battle.front_state[weak]["attacker"]["power"] or 0):
            items = reserve.get(weak)
            if items:
                battle.deployment["defender"][weak].extend(items)
                reserve[weak] = []
                battle.result["ai_reserve"] = reserve


# ─────────────────────────────────────────────────────────────
# Battle lifecycle
# ─────────────────────────────────────────────────────────────

def active_battle_between(attacker_id, defender_id):
    return Battle.objects.filter(
        attacker_id=attacker_id,
        defender_id=defender_id,
        status__in=["deployment", "active"],
    ).first()


@transaction.atomic
def create_battle(attacker, defender, terrain="plains", province=None, max_ticks=MAX_TICKS):
    terrain = (terrain or "plains").lower()
    if terrain not in VALID_TERRAINS:
        raise ValueError(f"Unknown terrain '{terrain}'")

    rel = DiplomaticRelation.objects.filter(
        world_id=attacker.world_id,
        relation_type="war",
    ).filter(
        Q(source=attacker, target=defender) | Q(source=defender, target=attacker)
    ).first()
    if not rel:
        rel = DiplomaticRelation.objects.create(
            world_id=attacker.world_id, source=attacker,
            target=defender, relation_type="war",
        )

    war = War.objects.filter(
        world=attacker.world,
        attacker__in=[attacker, defender],
        defender__in=[attacker, defender],
        status__in=['declared', 'active'],
    ).first()
    if not war:
        war = War.objects.create(
            world=attacker.world, attacker=attacker, defender=defender,
            war_type='regular', status='active',
        )

    battle = Battle(
        world_id=attacker.world_id, attacker_id=attacker.id, defender_id=defender.id,
        war=war,
        province=province,
        terrain=terrain, status="deployment", phase="deployment",
        tick=0, max_ticks=max_ticks or MAX_TICKS,
        deployment={"attacker": {d: [] for d in DOMAINS}, "defender": {d: [] for d in DOMAINS}},
        front_state=init_fronts(),
        battle_events=[], logistics=init_logistics(), orders=[],
        result={"casualties": {"attacker": 0, "defender": 0},
                "equipment_losses": {"attacker": {}, "defender": {}}},
    )
    battle.save()
    battle.seed = battle.id
    battle.save(update_fields=['seed'])

    where = f" over {province.name}" if province is not None else ""
    _push_event(battle, 0,
                f"{attacker.name} opened battle against {defender.name}{where} "
                f"({terrain} terrain).", "info")
    _snapshot(battle)
    return battle


def get_battle(battle_id):
    return Battle.objects.filter(id=battle_id).first()


def _deployed_elsewhere(country_id, equipment_id, exclude_battle_id):
    rows = Battle.objects.filter(
        Q(attacker_id=country_id) | Q(defender_id=country_id),
        status__in=["deployment", "active"],
    ).exclude(id=exclude_battle_id)
    total = 0
    for b in rows:
        side = _side_of(b, country_id)
        if not side:
            continue
        for d in DOMAINS:
            for it in _domain_items(b.deployment or {}, side, d):
                if it.get("equipment_id") == equipment_id:
                    total += it.get("quantity", 0) or 0
    return total


def get_country_battles(country_id, status=None):
    qs = Battle.objects.filter(
        Q(attacker_id=country_id) | Q(defender_id=country_id)
    )
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-id')


@transaction.atomic
def deploy_unit(battle, country_id, equipment_id, domain, quantity, commander_id=None):
    if battle.status != "deployment":
        raise ValueError("Deployment phase is over for this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    if not quantity or quantity < 1:
        raise ValueError("Quantity must be at least 1")
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")

    country = Country.objects.get(id=country_id)
    world = battle.world or World.objects.get(id=battle.world_id)
    world_era = getattr(world, "era", None)
    forces = get_country_inventory(country_id, world_era)
    spec = next((f for f in forces if f["equipment_id"] == equipment_id), None)
    if not spec:
        raise ValueError("Equipment not available for this country/era")

    deployed_qty = sum(
        it["quantity"] for it in _domain_items(battle.deployment, side, domain)
        if it["equipment_id"] == equipment_id
    )
    committed_elsewhere = _deployed_elsewhere(country_id, equipment_id, battle.id)
    available = spec["quantity"] - deployed_qty - committed_elsewhere
    if quantity > available:
        raise ValueError(f"Only {available} units available to deploy")

    cap = front_capacity(country)
    used = sum(it["quantity"] for it in _domain_items(battle.deployment, side, domain))
    if used + quantity > cap:
        raise ValueError(f"Front capacity reached ({used}/{cap})")

    logistics = battle.logistics or {}
    battle.logistics = logistics
    pool = logistics.setdefault(side, {"supply": 100.0, "fuel": 100.0, "ammo": 100.0,
                                       "warned": [],
                                       "consumed": {"supply": 0.0, "fuel": 0.0, "ammo": 0.0}})
    need = quantity * SUPPLY_PER_UNIT_DEPLOY
    if (pool.get("supply", 100) or 0) < need:
        raise ValueError("Not enough war supply to deploy these units")
    pool["supply"] = (pool.get("supply", 100) or 0) - need
    pool.setdefault("consumed", {}).setdefault("supply", 0.0)
    pool["consumed"]["supply"] = (pool["consumed"].get("supply", 0.0) or 0.0) + need

    if commander_id:
        commander = Commander.objects.filter(id=commander_id, country_id=country_id).first()
        if not commander:
            raise ValueError("Invalid commander")
        cmd_used = 0
        for d in DOMAINS:
            for it in _domain_items(battle.deployment, side, d):
                if it.get("commander_id") == commander_id:
                    cmd_used += it["quantity"]
        cmd_used += quantity
        if cmd_used > commander.capacity:
            raise ValueError(f"Commander capacity exceeded ({cmd_used}/{commander.capacity})")

    items = battle.deployment[side][domain]
    existing = next((it for it in items if it["equipment_id"] == equipment_id), None)
    if existing:
        existing["quantity"] += quantity
        existing["deployed"] = (existing.get("deployed", 0) or 0) + quantity
        existing["commander_id"] = commander_id
    else:
        items.append({
            "equipment_id": equipment_id,
            "name": spec["name"],
            "category": spec["category"],
            "power": spec["power"],
            "quantity": quantity,
            "deployed": quantity,
            "lost": 0,
            "condition": "normal",
            "commander_id": commander_id,
        })
    battle.deployment[side][domain] = items

    countries = _load_participants(battle)
    _recompute_powers(battle, countries)
    _snapshot(battle)
    return battle


@transaction.atomic
def undeploy_unit(battle, country_id, domain, equipment_id):
    if battle.status != "deployment":
        raise ValueError("Units can only be withdrawn during the deployment phase")
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    items = battle.deployment[side][domain]
    battle.deployment[side][domain] = [it for it in items if it["equipment_id"] != equipment_id]
    countries = _load_participants(battle)
    _recompute_powers(battle, countries)
    _snapshot(battle)
    return battle


@transaction.atomic
def assign_commander(battle, country_id, domain, commander_id):
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    commander = Commander.objects.filter(id=commander_id, country_id=country_id).first()
    if not commander:
        raise ValueError("Invalid commander")
    battle.front_state[domain][side]["commander_id"] = commander_id
    commander.assigned = True
    commander.save(update_fields=['assigned'])
    countries = _load_participants(battle)
    _recompute_powers(battle, countries)
    _snapshot(battle)
    return battle


@transaction.atomic
def set_tactic(battle, country_id, domain, command):
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    if command not in TACTIC_MOD:
        raise ValueError("Invalid tactic")
    battle.front_state[domain][side]["tactic"] = command
    orders = battle.orders or []
    orders.append({"tick": battle.tick, "side": side, "domain": domain, "command": command})
    battle.orders = orders[-200:]
    _snapshot(battle)
    return battle


def _load_participants(battle):
    return {
        "attacker": Country.objects.filter(id=battle.attacker_id).first(),
        "defender": Country.objects.filter(id=battle.defender_id).first(),
    }


def _push_event(battle, tick, message, kind="info"):
    events = battle.battle_events or []
    events.append({
        "tick": tick, "message": message, "kind": kind,
        "ts": _utc().isoformat(),
    })
    if len(events) > 200:
        events = events[-200:]
    battle.battle_events = events


def _front_status(share, progress, morale_side, power):
    if progress >= BREAKTHROUGH_PROGRESS:
        return "captured"
    if power <= 0:
        return "stable"
    if morale_side < 20 and share < 0.4:
        return "collapsing"
    if share > 0.65 and progress > 25:
        return "advancing"
    if share < 0.35 or progress < -25:
        return "retreating"
    return "contested"


def _update_superiority(battle, tick):
    contests = [
        ("air", 1.3, "air"),
        ("naval", 1.2, "naval"),
    ]
    for domain, ratio, kind in contests:
        att = battle.front_state[domain]["attacker"]["power"] or 0
        dfn = battle.front_state[domain]["defender"]["power"] or 0
        if att > dfn * ratio:
            holder = "attacker"
        elif dfn > att * ratio:
            holder = "defender"
        else:
            holder = "contested"
        prev = battle.front_state[domain].get("superiority", "contested")
        battle.front_state[domain]["superiority"] = holder
        if holder != prev and (att > 0 or dfn > 0):
            if holder == "contested":
                _push_event(battle, tick,
                            f"{domain.title()} superiority contested.", kind)
            else:
                name = "Attacker" if holder == "attacker" else "Defender"
                _push_event(battle, tick,
                            f"{name} seizes {domain} superiority.", kind)


def _update_fronts(battle, tick):
    breakthrough = False
    for d in DOMAINS:
        att_p = battle.front_state[d]["attacker"]["power"] or 0
        dfn_p = battle.front_state[d]["defender"]["power"] or 0
        total = att_p + dfn_p
        share = (att_p / total) if total > 0 else 0.5
        prev_progress = battle.front_state[d].get("progress", 0.0) or 0.0
        progress = max(-100.0, min(100.0, prev_progress + (share - 0.5) * 25))
        battle.front_state[d]["progress"] = round(progress, 1)
        prev_status = battle.front_state[d].get("status", "stable")
        morale_att = battle.front_state[d]["attacker"].get("morale", 100) or 0
        status = _front_status(share, progress, morale_att, total)
        battle.front_state[d]["status"] = status
        if status != prev_status:
            if status == "collapsing":
                _push_event(battle, tick,
                            f"{d.title()} front collapsing!", "combat")
            elif status == "advancing" and prev_status in ("stable", "contested", "retreating"):
                _push_event(battle, tick,
                            f"{d.title()} front advancing (progress {progress:.0f}%).", "combat")
            elif status == "retreating" and prev_status in ("advancing", "contested", "stable"):
                _push_event(battle, tick,
                            f"{d.title()} front retreating (progress {progress:.0f}%).", "combat")
        if d == "ground" and progress >= BREAKTHROUGH_PROGRESS:
            breakthrough = True
    return breakthrough


@transaction.atomic
def advance_battle(battle):
    """One deterministic battle tick."""
    if battle.status not in ("deployment", "active"):
        raise ValueError(f"Battle is {battle.status} and cannot advance")

    countries = _load_participants(battle)
    if not countries["attacker"] or not countries["defender"]:
        raise ValueError("Battle participants no longer exist")

    if is_ai_country(countries["defender"]):
        ai_react(battle, countries["defender"], countries)

    battle.tick += 1
    tick = battle.tick

    if battle.phase == "deployment":
        battle.phase = "opening"
        _push_event(battle, tick, "Battle joined — opening moves on all fronts.", "info")
    elif battle.phase == "opening":
        battle.phase = "main"
    elif battle.phase == "main" and tick > 6:
        battle.phase = "breakthrough"

    _consume_logistics(battle, tick)
    _charge_upkeep(battle, countries)

    _recompute_powers(battle, countries)

    att_total = sum(battle.front_state[d]["attacker"]["power"] for d in DOMAINS)
    def_total = sum(battle.front_state[d]["defender"]["power"] for d in DOMAINS)
    total = att_total + def_total
    att_share = (att_total / total) if total > 0 else 0.5

    _update_superiority(battle, tick)
    naval_att = battle.front_state["naval"]["attacker"]["power"]
    naval_def = battle.front_state["naval"]["defender"]["power"]
    if naval_att > naval_def * 1.2:
        battle.front_state["naval"]["defender"]["supply"] = max(0, battle.front_state["naval"]["defender"]["supply"] - 6)
    elif naval_def > naval_att * 1.2:
        battle.front_state["naval"]["attacker"]["supply"] = max(0, battle.front_state["naval"]["attacker"]["supply"] - 6)
    air_att = battle.front_state["air"]["attacker"]["power"]
    air_def = battle.front_state["air"]["defender"]["power"]
    if air_att > air_def * 1.3:
        battle.front_state["ground"]["defender"]["morale"] = max(0, battle.front_state["ground"]["defender"]["morale"] - 3)
    elif air_def > air_att * 1.3:
        battle.front_state["ground"]["attacker"]["morale"] = max(0, battle.front_state["ground"]["attacker"]["morale"] - 3)

    att_loss = (1 - att_share) * DAMAGE_INTENSITY * 1.4
    def_loss = att_share * DAMAGE_INTENSITY * 1.4
    _apply_losses(battle, "attacker", att_loss)
    _apply_losses(battle, "defender", def_loss)

    delta = (att_share - 0.5) * 9
    for d in DOMAINS:
        a = battle.front_state[d]["attacker"]
        b = battle.front_state[d]["defender"]
        a["morale"] = max(0, min(100, a["morale"] + delta))
        b["morale"] = max(0, min(100, b["morale"] - delta))
        a["supply"] = max(0, a["supply"] - (4 + (0 if naval_att > naval_def else 2)))
        b["supply"] = max(0, b["supply"] - (4 + (0 if naval_def > naval_att else 2)))

    breakthrough = _update_fronts(battle, tick)

    strongest = max(DOMAINS, key=lambda d: battle.front_state[d]["attacker"]["power"] + battle.front_state[d]["defender"]["power"])
    _push_event(battle, tick,
                f"{strongest.title()} front engaged — A:{int(att_total)} vs D:{int(def_total)}.",
                "combat")

    att_morale = sum(battle.front_state[d]["attacker"]["morale"] for d in DOMAINS) / 3
    def_morale = sum(battle.front_state[d]["defender"]["morale"] for d in DOMAINS) / 3
    att_raw = sum(battle.front_state[d]["attacker"]["raw"] for d in DOMAINS)
    def_raw = sum(battle.front_state[d]["defender"]["raw"] for d in DOMAINS)

    if breakthrough and battle.province_id:
        _capture_province(battle, countries, tick)
        _resolve(battle, countries, att_total, def_total,
                 att_morale, def_morale,
                 outcome="attacker_victory", reason="breakthrough")
    elif (battle.tick >= (battle.max_ticks or MAX_TICKS)
            or att_morale <= 5 or def_morale <= 5
            or (att_raw == 0 and def_raw > 0) or (def_raw == 0 and att_raw > 0)
            or (att_raw == 0 and def_raw == 0)):
        _resolve(battle, countries, att_total, def_total,
                 att_morale, def_morale)
    else:
        battle.status = "active"

    _snapshot(battle)
    return battle


def _apply_losses(battle, side, frac):
    losses = battle.result.setdefault("equipment_losses", {}).setdefault(side, {})
    by_domain = battle.result.setdefault("casualties_by_domain", {}).setdefault(side, {})
    for d in DOMAINS:
        items = battle.deployment[side][d]
        for it in items:
            lost = int(round((it["quantity"] or 0) * frac))
            if lost > 0:
                it["quantity"] -= lost
                it["lost"] = (it.get("lost", 0) or 0) + lost
                battle.result["casualties"][side] += lost
                by_domain[d] = by_domain.get(d, 0) + lost
                dom_losses = losses.setdefault(d, {})
                dom_losses[it["equipment_id"]] = dom_losses.get(it["equipment_id"], 0) + lost
        battle.deployment[side][d] = [it for it in items if it["quantity"] > 0]


def _consume_logistics(battle, tick):
    logistics = battle.logistics or {}
    for side in ("attacker", "defender"):
        pool = logistics.setdefault(side, {"supply": 100.0, "fuel": 100.0, "ammo": 100.0,
                                           "warned": [], "consumed": {"supply": 0.0, "fuel": 0.0, "ammo": 0.0}})
        use = {"supply": 0.0, "fuel": 0.0, "ammo": 0.0}
        for d in DOMAINS:
            for it in _domain_items(battle.deployment, side, d):
                qty = it.get("quantity", 0) or 0
                use["supply"] += qty * SUPPLY_PER_UNIT_TICK
                use["ammo"] += qty * AMMO_USE.get(d, 0.25)
                use["fuel"] += qty * FUEL_USE.get(it.get("category", ""), 0.2)
        opp = "defender" if side == "attacker" else "attacker"
        if (battle.front_state.get("naval", {}).get("superiority") == opp
                and any(_domain_items(battle.deployment, opp, "naval"))):
            use["supply"] += 4.0
            use["ammo"] += 2.0
        for key in ("supply", "fuel", "ammo"):
            pool[key] = max(0.0, (pool.get(key, 100) or 0) - use[key])
            pool["consumed"][key] = (pool["consumed"].get(key, 0.0) or 0.0) + use[key]
            if pool[key] < SHORTAGE_THRESHOLD and key not in (pool.get("warned") or []):
                pool.setdefault("warned", []).append(key)
                label = {"supply": "supply", "fuel": "fuel", "ammo": "ammunition"}[key]
                _push_event(battle, tick,
                            f"{side.title()} {label} shortage "
                            f"({pool[key]:.0f}% remaining).", "info")
    battle.logistics = logistics


def _charge_upkeep(battle, countries):
    catalog = get_equipment_catalog()
    for side in ("attacker", "defender"):
        country = countries[side]
        if country is None:
            continue
        total_cost = 0.0
        for d in DOMAINS:
            for it in _domain_items(battle.deployment, side, d):
                spec = catalog.get(it.get("equipment_id", "")) or {}
                total_cost += (spec.get("cost", 0) or 0) * (it.get("quantity", 0) or 0)
        upkeep = total_cost * UPKEEP_RATE
        if upkeep > 0:
            if (country.treasury or 0) >= upkeep:
                country.treasury -= upkeep
                country.save(update_fields=['treasury'])
            else:
                country.war_exhaustion = min(100, (country.war_exhaustion or 0) + 2)
                country.save(update_fields=['war_exhaustion'])


def _capture_province(battle, countries, tick):
    if not battle.province_id:
        return None
    try:
        province = Province.objects.get(id=battle.province_id)
    except Province.DoesNotExist:
        return None
    if province.owner_id != battle.defender_id:
        return None
    attacker = countries["attacker"]
    previous = province.owner_id
    province.owner = attacker
    province.defense_level = max(1, (province.defense_level or 1) - 1)
    province.save(update_fields=['owner', 'defense_level'])
    transfer = {"province_id": province.id, "province_name": province.name,
                "from_country_id": previous, "to_country_id": attacker.id}
    battle.result["province_transfer"] = transfer
    _push_event(battle, tick,
                f"{attacker.name} captures {province.name}!", "capture")
    return transfer


def _settle_losses(battle, countries):
    """Burn lost equipment against real inventories."""
    catalog = get_equipment_catalog()
    for side in ("attacker", "defender"):
        country = countries[side]
        if country is None or is_ai_country(country):
            continue
        for domain, eq_map in (battle.result.get("equipment_losses", {}).get(side) or {}).items():
            for eq_id, lost in (eq_map or {}).items():
                if not lost:
                    continue
                try:
                    equip = MilitaryEquipment.objects.get(id=int(eq_id))
                    inv = CountryInventory.objects.filter(
                        country=country, equipment=equip
                    ).first()
                    if inv:
                        burned = min(inv.quantity or 0, lost)
                        inv.quantity -= burned
                        if inv.quantity <= 0:
                            inv.delete()
                        else:
                            inv.save()
                        spec = catalog.get(eq_id) or {}
                        country.military_power = max(
                            0, (country.military_power or 0) - (spec.get("power", 0) or 0) * burned)
                        country.save(update_fields=['military_power'])
                except (MilitaryEquipment.DoesNotExist, ValueError):
                    pass


def _award_commander_experience(battle):
    seen = set()
    for d in DOMAINS:
        for side in ("attacker", "defender"):
            cid = battle.front_state[d][side].get("commander_id")
            if cid and cid not in seen:
                seen.add(cid)
                try:
                    cmd = Commander.objects.get(id=cid)
                    cmd.experience = (cmd.experience or 0) + max(1, battle.tick)
                    cmd.save(update_fields=['experience'])
                except Commander.DoesNotExist:
                    pass


def _resolve(battle, countries, att_total, def_total,
             att_morale, def_morale, outcome=None, reason=None):
    from django.utils import timezone as tz

    battle.status = "resolved"
    battle.phase = "resolution"
    battle.ended_at = _utc()
    battle.resolved_at = _utc()
    score_att = att_total * (0.5 + att_morale / 100)
    score_def = def_total * (0.5 + def_morale / 100)
    att_raw = sum(battle.front_state[d]["attacker"]["raw"] for d in DOMAINS)
    def_raw = sum(battle.front_state[d]["defender"]["raw"] for d in DOMAINS)

    if outcome is None:
        if att_raw == 0 and def_raw == 0:
            outcome = "stalemate"
        elif att_raw == 0:
            outcome = "defender_victory"
        elif def_raw == 0:
            outcome = "attacker_victory"
        elif att_morale <= 5 and def_morale <= 5:
            outcome = "stalemate"
        elif att_morale <= 5:
            outcome = "defender_victory"
        elif def_morale <= 5:
            outcome = "attacker_victory"
        elif battle.tick >= (battle.max_ticks or MAX_TICKS):
            gap = abs(score_att - score_def) / max(score_att + score_def, 1)
            outcome = "stalemate" if gap < 0.05 else (
                "attacker_victory" if score_att >= score_def else "defender_victory")
        else:
            outcome = "attacker_victory" if score_att >= score_def else "defender_victory"
    reason = reason or ("time_limit" if battle.tick >= (battle.max_ticks or MAX_TICKS) else "annihilation"
                        if outcome != "stalemate" else "deadlock")

    winner_country = loser_country = None
    winner_side = loser_side = None
    if outcome != "stalemate":
        winner_side = "attacker" if outcome == "attacker_victory" else "defender"
        loser_side = "defender" if winner_side == "attacker" else "attacker"
        winner_country = countries[winner_side]
        loser_country = countries[loser_side]
        winner_country.military_power = (winner_country.military_power or 0) + 8000
        loser_country.military_power = max(0, (loser_country.military_power or 0) - 3000)
        winner_country.at_war = True
        loser_country.at_war = True
        winner_country.war_exhaustion = min(100, (winner_country.war_exhaustion or 0) + 8)
        loser_country.war_exhaustion = min(100, (loser_country.war_exhaustion or 0) + 14)
        spoils = (loser_country.treasury or 0) * 0.05
        loser_country.treasury = (loser_country.treasury or 0) - spoils
        winner_country.treasury = (winner_country.treasury or 0) + spoils
        battle.result["spoils"] = round(spoils, 2)
        battle.winner = winner_country
        winner_country.save(update_fields=['military_power', 'at_war', 'war_exhaustion', 'treasury'])
        loser_country.save(update_fields=['military_power', 'at_war', 'war_exhaustion', 'treasury'])

    if outcome == "attacker_victory":
        _capture_province(battle, countries, battle.tick)

    _settle_losses(battle, countries)
    _award_commander_experience(battle)

    contributions = {}
    for d in DOMAINS:
        for side in ("attacker", "defender"):
            cid = battle.front_state[d][side].get("commander_id")
            if not cid:
                continue
            raw = sum((it.get("power", 0) or 0) * (it.get("quantity", 0) or 0)
                      for it in _domain_items(battle.deployment, side, d))
            try:
                cmd = Commander.objects.get(id=cid)
                contributions[str(cid)] = {
                    "name": cmd.name, "side": side, "domain": d,
                    "raw_power": round(raw, 1), "level": cmd.level, "experience": cmd.experience,
                }
            except Commander.DoesNotExist:
                pass

    battle.result.update({
        "outcome": outcome, "reason": reason,
        "winner": winner_side,
        "winner_id": winner_country.id if winner_country else None,
        "loser_id": loser_country.id if loser_country else None,
        "duration_ticks": battle.tick,
        "attacker_score": round(score_att, 1),
        "defender_score": round(score_def, 1),
        "attacker_morale": round(att_morale, 1),
        "defender_morale": round(def_morale, 1),
        "casualties_by_domain": battle.result.get("casualties_by_domain", {}),
        "logistics_consumed": {
            side: (battle.logistics.get(side, {}) or {}).get("consumed", {})
            for side in ("attacker", "defender")},
        "superiority": {d: battle.front_state[d].get("superiority", "contested") for d in DOMAINS},
        "fronts": {d: {"status": battle.front_state[d].get("status"),
                       "progress": battle.front_state[d].get("progress"),
                       "attacker_power": battle.front_state[d]["attacker"].get("power"),
                       "defender_power": battle.front_state[d]["defender"].get("power")}
                   for d in DOMAINS},
        "commanders": contributions,
    })

    strongest = max(DOMAINS, key=lambda d: battle.front_state[d]["attacker"]["power"] + battle.front_state[d]["defender"]["power"])
    transfer = battle.result.get("province_transfer")
    log = CombatLog.objects.create(
        world_id=battle.world_id, attacker_id=battle.attacker_id,
        defender_id=battle.defender_id,
        winner_id=winner_country.id if winner_country else None,
        domain=strongest,
        summary=f"Battle #{battle.id}: " + (
            f"{winner_country.name} defeated {loser_country.name} "
            f"({winner_side}) in {battle.tick} ticks on {battle.terrain} terrain."
            if winner_country else
            f"{countries['attacker'].name} vs {countries['defender'].name} ended in stalemate "
            f"after {battle.tick} ticks on {battle.terrain} terrain."),
        attacker_losses=dict(battle.result.get("equipment_losses", {}).get("attacker", {})),
        defender_losses=dict(battle.result.get("equipment_losses", {}).get("defender", {})),
    )

    if outcome == "stalemate":
        _push_event(battle, battle.tick,
                    f"Stalemate after {battle.tick} ticks. "
                    f"Casualties — A:{battle.result['casualties']['attacker']} / "
                    f"D:{battle.result['casualties']['defender']}.", "result")
    else:
        _push_event(battle, battle.tick,
                    f"{winner_country.name} wins the battle ({reason})! "
                    f"Casualties — A:{battle.result['casualties']['attacker']} / "
                    f"D:{battle.result['casualties']['defender']}.", "result")


@transaction.atomic
def retreat_battle(battle, country_id):
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if battle.status not in ("deployment", "active"):
        raise ValueError(f"Battle is {battle.status}; cannot retreat")
    other = "defender" if side == "attacker" else "attacker"
    countries = _load_participants(battle)
    _push_event(battle, battle.tick,
                f"{countries[side].name} retreats from the battlefield!", "info")
    if side == "defender":
        _capture_province(battle, countries, battle.tick)
    _recompute_powers(battle, countries)
    att_total = sum(battle.front_state[d]["attacker"]["power"] for d in DOMAINS)
    def_total = sum(battle.front_state[d]["defender"]["power"] for d in DOMAINS)
    att_morale = sum(battle.front_state[d]["attacker"]["morale"] for d in DOMAINS) / 3
    def_morale = sum(battle.front_state[d]["defender"]["morale"] for d in DOMAINS) / 3
    _resolve(battle, countries, att_total, def_total,
             att_morale, def_morale,
             outcome=f"{other}_victory", reason="retreat")
    _snapshot(battle)
    return battle


@transaction.atomic
def cancel_battle(battle):
    if battle.status != "deployment":
        raise ValueError("Only battles in deployment can be cancelled")
    battle.status = "cancelled"
    battle.phase = "cancelled"
    battle.ended_at = _utc()
    battle.result["outcome"] = "cancelled"
    _push_event(battle, battle.tick, "Battle cancelled before engagement.", "info")
    _snapshot(battle)
    return battle


def get_battle_report(battle):
    attacker = Country.objects.filter(id=battle.attacker_id).first()
    defender = Country.objects.filter(id=battle.defender_id).first()
    province = Province.objects.filter(id=battle.province_id).first() if battle.province_id else None
    major = [e for e in (battle.battle_events or [])
             if e.get("kind") in ("result", "capture", "info")][-20:]
    return {
        "id": battle.id,
        "world_id": battle.world_id,
        "attacker": {"id": attacker.id, "name": attacker.name} if attacker else None,
        "defender": {"id": defender.id, "name": defender.name} if defender else None,
        "province": {"id": province.id, "name": province.name,
                     "owner_id": province.owner_id} if province else None,
        "terrain": battle.terrain,
        "status": battle.status,
        "phase": battle.phase,
        "tick": battle.tick,
        "max_ticks": battle.max_ticks,
        "seed": battle.seed,
        "result": battle.result or {},
        "orders": battle.orders or [],
        "major_events": major,
        "event_count": len(battle.battle_events or []),
        "winner_id": battle.winner_id,
        "created_at": battle.started_at.isoformat() if battle.started_at else None,
        "ended_at": battle.ended_at.isoformat() if battle.ended_at else None,
    }
