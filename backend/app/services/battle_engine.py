"""Battle engine for Nationcraft — deterministic grand-strategy combat.

Three fronts (GROUND / AIR / NAVAL) with:
  - unit deployment from a country's real equipment inventory
  - commander assignment with command capacity & specialization bonuses
  - combat-power modifiers: technology, equipment condition, commander,
    terrain (domain + unit-category), morale, organization, supply, fuel,
    ammunition, air/naval superiority, tactics, counters
  - per-stack damage conditions, per-domain casualties, equipment-loss
    settlement against real inventory at resolve
  - war-logistics pools (supply/fuel/ammo) funded by treasury, drained by ticks
  - front progress / breakthrough / province capture, retreat, stalemate
  - persistent battle events, orders history, and a full battle report

Determinism: the engine uses NO randomness. Identical battle state always
produces identical results. `Battle.seed` records the determinism context.
"""
from datetime import datetime, timezone
from typing import Optional
import copy

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified
from app.models.game import (
    Country, Commander, Battle, CombatLog, World, DiplomaticRelation,
    Province, Building,
)
import app.services.game_engine as game_engine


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

# Offensive advantage: category -> categories it is strong against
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

# terrain -> {domain: multiplier}. Documented battlefield effects:
#   mountain: armor suffers, infantry defends well, aircraft spot easily
#   desert:   exposed ground, logistics strain (handled via supply drain)
#   forest:   armor slowed, infantry concealed, air observation reduced
#   urban:    defender's paradise (fortifications), air restricted
#   hills:    mild ground penalty, artillery-friendly (see category table)
#   coastal/island: naval decisive, ground landings harder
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

# terrain -> category -> stack power multiplier (unit-class effects).
# armor penalized in close/restrictive terrain; infantry rewarded on defense;
# artillery thrives with observation (hills) and suffers in cities/mountains.
TERRAIN_CAT_MOD = {
    "mountain": {"armor": 0.7,  "infantry": 1.15, "artillery": 0.85, "defense": 1.2},
    "forest":   {"armor": 0.8,  "infantry": 1.1,  "artillery": 0.9,  "defense": 1.1},
    "urban":    {"armor": 0.85, "infantry": 1.1,  "artillery": 0.9,  "defense": 1.25},
    "hills":    {"armor": 0.9,  "infantry": 1.05, "artillery": 1.1,  "defense": 1.1},
    "desert":   {"armor": 1.05, "infantry": 0.95, "artillery": 1.05, "defense": 0.95},
}

# Player orders. Each order is a real backend state change (front tactic).
# attack/defend/hold/advance/retreat are the core command bar;
# blitz/raid/ambush are maneuver orders; bombard/recon/air_super/blockade/
# escort/patrol are domain doctrines.
ORDERS = [
    "attack", "defend", "hold", "advance", "retreat",
    "blitz", "raid", "ambush",
    "bombard", "recon", "air_super", "blockade", "escort", "patrol",
]

# tactic -> {domain: multiplier}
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

# ── Damage conditions: fraction of stack lost -> (name, power multiplier) ──
# destroyed stacks (quantity 0) are removed from active combat.
DAMAGE_CONDITIONS = [
    (0.10, "normal", 1.0),
    (0.30, "light_damage", 0.9),
    (0.55, "damaged", 0.75),
    (0.80, "heavy_damage", 0.55),
    (1.01, "critical", 0.35),
]

# ── War logistics: per-unit deployment + per-tick consumption ──
# Pools start at 100 per side; multipliers below make shortages bite hard.
SUPPLY_PER_UNIT_DEPLOY = 0.5
SUPPLY_PER_UNIT_TICK = 0.15
AMMO_USE = {"ground": 0.25, "air": 0.4, "naval": 0.4}      # per unit per tick
FUEL_USE = {  # per unit per tick by equipment category
    "infantry": 0.05, "armor": 0.4, "artillery": 0.4, "defense": 0.3,
    "air_force": 0.7, "drones": 0.5, "air_defense": 0.3,
    "navy": 0.9, "missiles": 0.3, "space": 0.2, "cyber": 0.1, "special": 0.2,
}
SHORTAGE_THRESHOLD = 30.0
# Treasury upkeep per tick: sum(qty * unit_cost) * rate. Symbolic at the
# 1e9-treasury scale, but real money moves and is reported.
UPKEEP_RATE = 0.01
MOBILIZATION_FEE = 2_000_000
# Fortified province defense: flat ground power per defense level.
PROVINCE_DEFENSE_POWER = 25.0
# Front progress needed for breakthrough / province capture.
BREAKTHROUGH_PROGRESS = 100.0


def _utc():
    return datetime.now(timezone.utc)


def _snapshot(battle: Battle):
    """Force JSON column change detection (in-place mutations aren't auto-tracked)."""
    for col in ("deployment", "fronts", "events", "result", "logistics", "orders"):
        flag_modified(battle, col)


def era_compatible(eq_era: str, world_era: str) -> bool:
    eq_era = (eq_era or "modern").lower()
    world_era = (world_era or "modern").lower()
    if eq_era in ("any", "common", world_era):
        return True
    return world_era in ("modern", "cold_war")


def counter_bonus(my_cats, opp_cats) -> float:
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
            # Front state machine: stable | contested | advancing |
            # retreating | collapsing | captured. progress is attacker-held
            # ground in [-100, 100]; superiority is attacker | defender | contested.
            "status": "stable",
            "progress": 0.0,
            "superiority": "contested",
        }
    out["totals"] = {"attacker": 0, "defender": 0}
    return out


def init_logistics():
    """War-logistics pools per side. 100 = fully stocked."""
    return {
        side: {"supply": 100.0, "fuel": 100.0, "ammo": 100.0,
               "warned": [],
               "consumed": {"supply": 0.0, "fuel": 0.0, "ammo": 0.0}}
        for side in ("attacker", "defender")
    }


def damage_condition(lost: int, deployed: int):
    """(condition_name, power_multiplier) for a deployed stack."""
    if not deployed:
        return "normal", 1.0
    ratio = max(0.0, min(1.0, (lost or 0) / deployed))
    for threshold, name, mult in DAMAGE_CONDITIONS:
        if ratio < threshold:
            return name, mult
    return "critical", 0.35


def _stack_terrain_mult(category: str, terrain: str, side: str) -> float:
    """Unit-class terrain effect. Infantry/defense bonuses apply on defense."""
    mult = TERRAIN_CAT_MOD.get(terrain, {}).get(category, 1.0)
    if side == "attacker" and mult > 1.0 and category in ("infantry", "defense"):
        # Attackers don't get the defender's concealment/fortification edge.
        mult = 1.0
    return mult


# ─────────────────────────────────────────────────────────────
# Availability / deployment helpers
# ─────────────────────────────────────────────────────────────
async def get_available_forces(db, country_id: int, world_era: str = None):
    inv = await game_engine.get_country_inventory(db, country_id)
    if world_era:
        filtered = [e for e in inv if era_compatible(e.get("category"), world_era)]
        if filtered:
            inv = filtered
    return inv


def front_capacity(country: Country) -> int:
    return 80 + (country.technology_level or 1) * 4


def _side_of(battle: Battle, country_id: int) -> Optional[str]:
    if battle.attacker_id == country_id:
        return "attacker"
    if battle.defender_id == country_id:
        return "defender"
    return None


def _domain_items(deployment: dict, side: str, domain: str):
    return deployment.get(side, {}).get(domain, [])


async def _recompute_powers(db, battle: Battle, countries: dict):
    """Recompute raw + effective power for every front using current state.

    effective_power = base_unit_power x technology x equipment_condition
        x commander x commander_morale x terrain(domain) x terrain(class)
        x morale x organization(supply) x fuel x ammunition
        x air_superiority x tactic x counters [+ strategic assets / 3]
        [+ fortified province defense for the defender on ground]
    Fully deterministic: no randomness anywhere in this path.
    """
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

    # Fortified battlefield: the defender fights from prepared positions.
    prov_defense = 0
    if getattr(battle, "province_id", None):
        province = await db.get(Province, battle.province_id)
        if province is not None:
            prov_defense = (province.defense_level or 0) * PROVINCE_DEFENSE_POWER

    air_sup = battle.fronts.get("air", {}).get("superiority", "contested")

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
            counter = counter_bonus(cats, opp_cats)
            country = countries[side]
            tech = 1 + ((country.technology_level or 1) - 1) * 0.03
            fstate = battle.fronts[domain][side]
            commander_id = fstate.get("commander_id")
            cmd = 1.0
            cmd_morale = 1.0
            if commander_id:
                commander = countries.get(f"_cmd_{commander_id}")
                if commander:
                    if commander.specialization == domain:
                        cmd = commander.attack_bonus if side == "attacker" else commander.defense_bonus
                    else:
                        cmd = 1 + (commander.attack_bonus - 1) * 0.4
                    cmd_morale = 1 + (commander.morale_bonus - 1) * 0.5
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
            # Enemy air superiority suppresses ground operations (CAS pressure).
            air_pressure = 1.0
            if domain == "ground":
                if air_sup == "attacker" and side == "defender":
                    air_pressure = 0.92
                elif air_sup == "defender" and side == "attacker":
                    air_pressure = 0.92
            strategic_flat = strategic[side] / 3.0
            effective = (raw * counter * tech * cmd * cmd_morale * morale * supply
                         * supply_eff * fuel_eff * ammo_eff * tactic * terrain
                         * air_pressure + strategic_flat)
            if domain == "ground" and side == "defender":
                effective += prov_defense
            fstate["raw"] = round(raw, 2)
            fstate["power"] = round(effective, 2)
            fstate["counter"] = round(counter, 2)


# ─────────────────────────────────────────────────────────────
# Defensive AI (passive until attacked — never initiates war)
# ─────────────────────────────────────────────────────────────
# Equipment power band per historical era (older eras -> weaker kit).
ERA_BAND = {"ww1": 60, "ww2": 220, "cold_war": 420, "modern": 1e9}
# Default defensive posture per front.
AI_DEF_TACTIC = {"ground": "defend", "air": "air_super", "naval": "escort"}
# Local counterattack when a front is clearly winning.
AI_COUNTER_TACTIC = {"ground": "attack", "air": "attack", "naval": "attack"}
AI_RETREAT_TACTIC = "retreat"

_AI_GROUND_PLAN = [("infantry", 0.45), ("armor", 0.22), ("artillery", 0.18), ("defense", 0.15)]
_AI_AIR_PLAN = [("air_force", 0.45), ("air_defense", 0.35), ("drones", 0.20)]
_AI_NAVAL_PLAN = [("navy", 1.0)]
_AI_CAT_DOMAIN = {
    "infantry": "ground", "armor": "ground", "artillery": "ground", "defense": "ground",
    "air_force": "air", "drones": "air", "air_defense": "air", "navy": "naval",
}


def is_ai_country(country: Country) -> bool:
    """A country with no human owner is AI controlled and must stay passive."""
    return country.owner_id is None


def _ai_strength(country: Country) -> int:
    """Believable standing strength derived from real country stats (no cheats)."""
    pop = country.population or 1_000_000
    gdp = country.gdp or 0
    tech = country.technology_level or 1
    tre = country.treasury or 0
    s = 120 + (pop / 1_000_000) * 40 + (gdp / 1_000) * 4 + tech * 30 + (tre / 1e8) * 2
    return int(max(120, min(1800, s)))


def _ai_choose(by_cat: dict, category: str, band: float):
    cands = [c for c in (by_cat.get(category) or []) if (c["power"] or 0) <= band]
    if not cands:
        cands = by_cat.get(category) or []
    if not cands:
        return None
    cands = sorted(cands, key=lambda c: c["power"] or 0)
    return cands[len(cands) // 2]


def _ai_item(eq: dict, qty: int) -> dict:
    return {
        "equipment_id": eq["equipment_id"], "name": eq["name"],
        "category": eq["category"], "power": eq["power"],
        "quantity": int(qty), "commander_id": None,
    }


async def mobilize_defense(db, battle: Battle, defender: Country) -> Battle:
    """When attacked, the AI builds a balanced defensive army from real resources,
    assigns commanders, and takes a defensive posture. No aggression."""
    world = await db.get(World, battle.world_id)
    era = (getattr(world, "era", None) or "modern").lower()
    band = ERA_BAND.get(era, 1e9)

    catalog = await game_engine.get_equipment_catalog(db)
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
    coastal = not bool((defender.meta or {}).get("landlocked"))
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

    # Respect the same front capacity a human would have.
    cap = front_capacity(defender)
    for d in DOMAINS:
        items = ddef[d]
        used = sum(it["quantity"] for it in items)
        if used > cap:
            scale = cap / used
            for it in items:
                it["quantity"] = max(1, int(it["quantity"] * scale))

    # Mobilization is real: equipment + commanders are paid from the AI treasury.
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
        _push_event(battle, battle.tick,
                    f"🛡️ {defender.name} mobilizes for defense "
                    f"(war expenditure ${mob_cost:,}).", "info")

    countries = {"attacker": await db.get(Country, battle.attacker_id), "defender": defender}
    for d in DOMAINS:
        if ddef[d]:
            lvl = min(10, max(2, (defender.technology_level or 1) + 1))
            cmd = Commander(country_id=defender.id, name=f"AI {d.title()} Cmd",
                            specialization=d, level=lvl)
            db.add(cmd)
            await db.flush()
            cmd.assigned = True
            battle.fronts[d]["defender"]["commander_id"] = cmd.id
            countries[f"_cmd_{cmd.id}"] = cmd
            battle.fronts[d]["defender"]["tactic"] = AI_DEF_TACTIC.get(d, "defend")

    battle.result["ai_reserve"] = reserve

    await _recompute_powers(db, battle, countries)
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def ai_react(db, battle: Battle, defender: Country, countries: dict):
    """Per-turn defensive reaction: counterattack on winning fronts, hold or
    retreat on losing fronts, commit reserves to the weakest threatened front."""
    for d in DOMAINS:
        a = battle.fronts[d]["attacker"]["power"] or 0
        dv = battle.fronts[d]["defender"]["power"] or 0
        if dv >= a * 1.15:
            tac = AI_COUNTER_TACTIC.get(d, "attack")
        elif dv < a * 0.30:
            tac = AI_RETREAT_TACTIC
        elif dv < a * 0.60:
            tac = "defend" if d != "air" else "air_super"
        else:
            tac = AI_DEF_TACTIC.get(d, "defend")
        battle.fronts[d]["defender"]["tactic"] = tac

    reserve = battle.result.get("ai_reserve")
    if reserve:
        weak = min(DOMAINS, key=lambda dm:
                   (battle.fronts[dm]["defender"]["power"] or 0) -
                   (battle.fronts[dm]["attacker"]["power"] or 0))
        if (battle.fronts[weak]["defender"]["power"] or 0) < (battle.fronts[weak]["attacker"]["power"] or 0):
            items = reserve.get(weak)
            if items:
                battle.deployment["defender"][weak].extend(items)
                reserve[weak] = []
                battle.result["ai_reserve"] = reserve


# ─────────────────────────────────────────────────────────────
# Battle lifecycle
# ─────────────────────────────────────────────────────────────
async def active_battle_between(db, attacker_id: int, defender_id: int):
    """An unresolved battle for the same attacker/defender pair, if any."""
    return (await db.execute(
        select(Battle).where(
            Battle.attacker_id == attacker_id,
            Battle.defender_id == defender_id,
            Battle.status.in_(["deployment", "active"]),
        )
    )).scalar_one_or_none()


async def create_battle(db, attacker: Country, defender: Country, terrain: str = "plains",
                        province: Province = None, max_ticks: int = MAX_TICKS) -> Battle:
    terrain = (terrain or "plains").lower()
    if terrain not in VALID_TERRAINS:
        raise ValueError(f"Unknown terrain '{terrain}'")
    # War linkage: reuse an active war relation in either direction, else declare.
    rel = (await db.execute(
        select(DiplomaticRelation).where(
            DiplomaticRelation.world_id == attacker.world_id,
            DiplomaticRelation.relation_type == "war",
            ((DiplomaticRelation.source_id == attacker.id) &
             (DiplomaticRelation.target_id == defender.id)) |
            ((DiplomaticRelation.source_id == defender.id) &
             (DiplomaticRelation.target_id == attacker.id)),
        )
    )).scalar_one_or_none()
    if not rel:
        rel = DiplomaticRelation(
            world_id=attacker.world_id, source_id=attacker.id,
            target_id=defender.id, relation_type="war",
        )
        db.add(rel)
        await db.flush()

    battle = Battle(
        world_id=attacker.world_id, attacker_id=attacker.id, defender_id=defender.id,
        province_id=province.id if province is not None else None,
        relation_id=rel.id,
        terrain=terrain, status="deployment", phase="deployment",
        tick=0, max_ticks=max_ticks or MAX_TICKS,
        deployment={"attacker": {d: [] for d in DOMAINS}, "defender": {d: [] for d in DOMAINS}},
        fronts=init_fronts(),
        events=[], logistics=init_logistics(), orders=[],
        result={"casualties": {"attacker": 0, "defender": 0},
                "equipment_losses": {"attacker": {}, "defender": {}}},
    )
    db.add(battle)
    await db.flush()
    battle.seed = battle.id
    where = f" over {province.name}" if province is not None else ""
    _push_event(battle, 0,
                f"⚔️ {attacker.name} opened battle against {defender.name}{where} "
                f"({terrain} terrain).", "info")
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def get_battle(db, battle_id: int) -> Battle:
    return await db.get(Battle, battle_id)


async def _deployed_elsewhere(db, country_id: int, equipment_id: str, exclude_battle_id: int) -> int:
    """Units of this equipment already fielded in other active battles."""
    rows = (await db.execute(
        select(Battle).where(
            ((Battle.attacker_id == country_id) | (Battle.defender_id == country_id)),
            Battle.status.in_(["deployment", "active"]),
            Battle.id != exclude_battle_id,
        )
    )).scalars().all()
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


async def get_country_battles(db, country_id: int, status: str = None):
    q = select(Battle).where(
        (Battle.attacker_id == country_id) | (Battle.defender_id == country_id)
    )
    if status:
        q = q.where(Battle.status == status)
    q = q.order_by(Battle.id.desc())
    return (await db.execute(q)).scalars().all()


async def deploy_unit(db, battle: Battle, country_id: int, equipment_id: str,
                      domain: str, quantity: int, commander_id: int = None) -> Battle:
    if battle.status != "deployment":
        raise ValueError("Deployment phase is over for this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    if not quantity or quantity < 1:
        raise ValueError("Quantity must be at least 1")
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    country = await db.get(Country, country_id)
    world = await db.get(World, battle.world_id)
    world_era = getattr(world, "era", None)
    forces = await get_available_forces(db, country_id, world_era)
    spec = next((f for f in forces if f["equipment_id"] == equipment_id), None)
    if not spec:
        raise ValueError("Equipment not available for this country/era")

    deployed_qty = sum(
        it["quantity"] for it in _domain_items(battle.deployment, side, domain)
        if it["equipment_id"] == equipment_id
    )
    # Units committed to OTHER active battles are unavailable (no double-spend).
    committed_elsewhere = await _deployed_elsewhere(db, country_id, equipment_id, battle.id)
    available = spec["quantity"] - deployed_qty - committed_elsewhere
    if quantity > available:
        raise ValueError(f"Only {available} units available to deploy")

    cap = front_capacity(country)
    used = sum(it["quantity"] for it in _domain_items(battle.deployment, side, domain))
    if used + quantity > cap:
        raise ValueError(f"Front capacity reached ({used}/{cap})")

    # Moving units to the front consumes war supply from the side's pool.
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
        commander = await db.get(Commander, commander_id)
        if not commander or commander.country_id != country_id:
            raise ValueError("Invalid commander")
        cmd_used = 0
        for d in DOMAINS:
            for it in _domain_items(battle.deployment, side, d):
                if it.get("commander_id") == commander_id:
                    cmd_used += it["quantity"]
        cmd_used += quantity
        if cmd_used > commander.capacity:
            raise ValueError(
                f"Commander capacity exceeded ({cmd_used}/{commander.capacity})")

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

    countries = await _load_participants(db, battle)
    await _recompute_powers(db, battle, countries)
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def undeploy_unit(db, battle: Battle, country_id: int, domain: str, equipment_id: str) -> Battle:
    if battle.status != "deployment":
        raise ValueError("Units can only be withdrawn during the deployment phase")
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    items = battle.deployment[side][domain]
    battle.deployment[side][domain] = [it for it in items if it["equipment_id"] != equipment_id]
    countries = await _load_participants(db, battle)
    await _recompute_powers(db, battle, countries)
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def assign_commander(db, battle: Battle, country_id: int, domain: str, commander_id: int) -> Battle:
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    commander = await db.get(Commander, commander_id)
    if not commander or commander.country_id != country_id:
        raise ValueError("Invalid commander")
    battle.fronts[domain][side]["commander_id"] = commander_id
    commander.assigned = True
    countries = await _load_participants(db, battle)
    countries[f"_cmd_{commander_id}"] = commander
    await _recompute_powers(db, battle, countries)
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def set_tactic(db, battle: Battle, country_id: int, domain: str, command: str) -> Battle:
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    if domain not in DOMAINS:
        raise ValueError("Invalid domain")
    if command not in TACTIC_MOD:
        raise ValueError("Invalid tactic")
    battle.fronts[domain][side]["tactic"] = command
    orders = battle.orders or []
    orders.append({"tick": battle.tick, "side": side, "domain": domain, "command": command})
    battle.orders = orders[-200:]
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def _load_participants(db, battle: Battle):
    out = {}
    out["attacker"] = await db.get(Country, battle.attacker_id)
    out["defender"] = await db.get(Country, battle.defender_id)
    return out


def _push_event(battle: Battle, tick: int, message: str, kind: str = "info"):
    battle.events.append({
        "tick": tick, "message": message, "kind": kind,
        "ts": _utc().isoformat(),
    })
    if len(battle.events) > 200:
        battle.events = battle.events[-200:]


def _front_status(share: float, progress: float, morale_side: float, power: float) -> str:
    """Deterministic front status from combat share, progress and morale."""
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


def _update_superiority(battle: Battle, tick: int):
    """Persist air/naval superiority holders; emit events only on change."""
    contests = [
        ("air", 1.3, "✈️", "air"),
        ("naval", 1.2, "⚓", "naval"),
    ]
    for domain, ratio, icon, kind in contests:
        att = battle.fronts[domain]["attacker"]["power"] or 0
        dfn = battle.fronts[domain]["defender"]["power"] or 0
        if att > dfn * ratio:
            holder = "attacker"
        elif dfn > att * ratio:
            holder = "defender"
        else:
            holder = "contested"
        prev = battle.fronts[domain].get("superiority", "contested")
        battle.fronts[domain]["superiority"] = holder
        if holder != prev and (att > 0 or dfn > 0):
            if holder == "contested":
                _push_event(battle, tick,
                            f"{icon} {domain.title()} superiority contested — neither side controls the {domain}.", kind)
            else:
                name = "Attacker" if holder == "attacker" else "Defender"
                _push_event(battle, tick,
                            f"{icon} {name} seizes {domain} superiority.", kind)


def _update_fronts(battle: Battle, tick: int) -> bool:
    """Move front progress from per-domain power shares. Returns True on
    ground breakthrough (province-capture trigger)."""
    breakthrough = False
    for d in DOMAINS:
        att_p = battle.fronts[d]["attacker"]["power"] or 0
        dfn_p = battle.fronts[d]["defender"]["power"] or 0
        total = att_p + dfn_p
        share = (att_p / total) if total > 0 else 0.5
        prev_progress = battle.fronts[d].get("progress", 0.0) or 0.0
        progress = max(-100.0, min(100.0, prev_progress + (share - 0.5) * 25))
        battle.fronts[d]["progress"] = round(progress, 1)
        prev_status = battle.fronts[d].get("status", "stable")
        morale_att = battle.fronts[d]["attacker"].get("morale", 100) or 0
        status = _front_status(share, progress, morale_att, total)
        battle.fronts[d]["status"] = status
        if status != prev_status:
            if status == "collapsing":
                _push_event(battle, tick,
                            f"💥 {d.title()} front collapsing — the attacker is breaking through!", "combat")
            elif status == "advancing" and prev_status in ("stable", "contested", "retreating"):
                _push_event(battle, tick,
                            f"➡️ {d.title()} front advancing (progress {progress:.0f}%).", "combat")
            elif status == "retreating" and prev_status in ("advancing", "contested", "stable"):
                _push_event(battle, tick,
                            f"⬅️ {d.title()} front retreating (progress {progress:.0f}%).", "combat")
        if d == "ground" and progress >= BREAKTHROUGH_PROGRESS:
            breakthrough = True
    return breakthrough


async def advance_battle(db, battle: Battle) -> Battle:
    """One deterministic battle tick (transaction-safe, single commit).

    1. validate battle  2. AI reacts  3. tick/phase  4. logistics drain +
    upkeep  5. recompute powers  6. superiority  7. naval/air pressure events
    8. damage  9. casualties  10. morale  11. front movement  12. retreat /
    collapse  13. province capture  14. events  15. victory check  16. persist.
    """
    if battle.status not in ("deployment", "active"):
        raise ValueError(f"Battle is {battle.status} and cannot advance")
    countries = await _load_participants(db, battle)
    if not countries["attacker"] or not countries["defender"]:
        raise ValueError("Battle participants no longer exist")
    cmd_ids = set()
    for d in DOMAINS:
        for side in ("attacker", "defender"):
            cid = battle.fronts[d][side].get("commander_id")
            if cid:
                cmd_ids.add(cid)
    for cid in cmd_ids:
        countries[f"_cmd_{cid}"] = await db.get(Commander, cid)

    # Defensive AI reacts only when the defender is AI controlled (never aggressive).
    if is_ai_country(countries["defender"]):
        await ai_react(db, battle, countries["defender"], countries)

    battle.tick += 1
    tick = battle.tick

    if battle.phase == "deployment":
        battle.phase = "opening"
        _push_event(battle, tick, "📯 Battle joined — opening moves on all fronts.", "info")
    elif battle.phase == "opening":
        battle.phase = "main"
    elif battle.phase == "main" and tick > 6:
        battle.phase = "breakthrough"

    # 4. War logistics: drain pools from real usage, charge treasury upkeep.
    _consume_logistics(battle, tick)
    await _charge_upkeep(db, battle, countries)

    # 5. Front combat power from actual state.
    await _recompute_powers(db, battle, countries)

    att_total = sum(battle.fronts[d]["attacker"]["power"] for d in DOMAINS)
    def_total = sum(battle.fronts[d]["defender"]["power"] for d in DOMAINS)
    total = att_total + def_total
    att_share = (att_total / total) if total > 0 else 0.5

    # 6-7. Superiority (persisted) + pressure effects.
    _update_superiority(battle, tick)
    naval_att = battle.fronts["naval"]["attacker"]["power"]
    naval_def = battle.fronts["naval"]["defender"]["power"]
    if naval_att > naval_def * 1.2:
        battle.fronts["naval"]["defender"]["supply"] = max(0, battle.fronts["naval"]["defender"]["supply"] - 6)
    elif naval_def > naval_att * 1.2:
        battle.fronts["naval"]["attacker"]["supply"] = max(0, battle.fronts["naval"]["attacker"]["supply"] - 6)
    air_att = battle.fronts["air"]["attacker"]["power"]
    air_def = battle.fronts["air"]["defender"]["power"]
    if air_att > air_def * 1.3:
        battle.fronts["ground"]["defender"]["morale"] = max(0, battle.fronts["ground"]["defender"]["morale"] - 3)
    elif air_def > air_att * 1.3:
        battle.fronts["ground"]["attacker"]["morale"] = max(0, battle.fronts["ground"]["attacker"]["morale"] - 3)

    # 8-9. Damage + casualties from power shares (bounded, deterministic).
    att_loss = (1 - att_share) * DAMAGE_INTENSITY * 1.4
    def_loss = att_share * DAMAGE_INTENSITY * 1.4
    await _apply_losses(db, battle, "attacker", att_loss, "defender")
    await _apply_losses(db, battle, "defender", def_loss, "attacker")

    # 10. Morale drift + front supply decay.
    delta = (att_share - 0.5) * 9
    for d in DOMAINS:
        a = battle.fronts[d]["attacker"]
        b = battle.fronts[d]["defender"]
        a["morale"] = max(0, min(100, a["morale"] + delta))
        b["morale"] = max(0, min(100, b["morale"] - delta))
        a["supply"] = max(0, a["supply"] - (4 + (0 if naval_att > naval_def else 2)))
        b["supply"] = max(0, b["supply"] - (4 + (0 if naval_def > naval_att else 2)))

    # 11-12. Front movement / retreat / collapse.
    breakthrough = _update_fronts(battle, tick)

    strongest = max(DOMAINS, key=lambda d: battle.fronts[d]["attacker"]["power"] + battle.fronts[d]["defender"]["power"])
    _push_event(battle, tick,
                f"⚔️ {strongest.title()} front engaged — A:{int(att_total)} vs D:{int(def_total)}.",
                "combat")

    att_morale = sum(battle.fronts[d]["attacker"]["morale"] for d in DOMAINS) / 3
    def_morale = sum(battle.fronts[d]["defender"]["morale"] for d in DOMAINS) / 3
    att_raw = sum(battle.fronts[d]["attacker"]["raw"] for d in DOMAINS)
    def_raw = sum(battle.fronts[d]["defender"]["raw"] for d in DOMAINS)

    # 13. Breakthrough capture ends the battle decisively.
    if breakthrough and getattr(battle, "province_id", None):
        await _capture_province(db, battle, countries, tick)
        await _resolve(db, battle, countries, att_total, def_total,
                       att_morale, def_morale,
                       outcome="attacker_victory", reason="breakthrough")
    elif (battle.tick >= (battle.max_ticks or MAX_TICKS)
            or att_morale <= 5 or def_morale <= 5
            or (att_raw == 0 and def_raw > 0) or (def_raw == 0 and att_raw > 0)
            or (att_raw == 0 and def_raw == 0)):
        await _resolve(db, battle, countries, att_total, def_total,
                       att_morale, def_morale)
    else:
        battle.status = "active"

    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def _apply_losses(db, battle: Battle, side: str, frac: float, _opp: str):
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


def _consume_logistics(battle: Battle, tick: int):
    """Drain supply/fuel/ammo pools from real deployed usage; warn on shortage."""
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
        # Naval blockade strangles enemy logistics.
        opp = "defender" if side == "attacker" else "attacker"
        if (battle.fronts.get("naval", {}).get("superiority") == opp
                and any(_domain_items(battle.deployment, opp, "naval"))):
            use["supply"] += 4.0
            use["ammo"] += 2.0
        for key in ("supply", "fuel", "ammo"):
            pool[key] = max(0.0, (pool.get(key, 100) or 0) - use[key])
            pool["consumed"][key] = (pool["consumed"].get(key, 0.0) or 0.0) + use[key]
            if pool[key] < SHORTAGE_THRESHOLD and key not in (pool.get("warned") or []):
                pool.setdefault("warned", []).append(key)
                label = {"supply": "supply", "fuel": "fuel ⛽", "ammo": "ammunition"}[key]
                _push_event(battle, tick,
                            f"⚠️ {side.title()} {label} shortage "
                            f"({pool[key]:.0f}% remaining) — combat effectiveness falling.", "info")
    battle.logistics = logistics


async def _charge_upkeep(db, battle: Battle, countries: dict):
    """Per-tick treasury upkeep for fielded forces. Never drives negative."""
    catalog = await game_engine.get_equipment_catalog(db)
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
            else:
                # Broke armies fight hungry: exhaustion instead of debt.
                country.war_exhaustion = min(100, (country.war_exhaustion or 0) + 2)


async def _capture_province(db, battle: Battle, countries: dict, tick: int):
    """Transfer the contested province to the attacker (breakthrough)."""
    if not getattr(battle, "province_id", None):
        return None
    province = await db.get(Province, battle.province_id)
    if province is None or province.owner_id != battle.defender_id:
        return None
    attacker = countries["attacker"]
    previous = province.owner_id
    province.owner_id = attacker.id
    province.defense_level = max(1, (province.defense_level or 1) - 1)
    transfer = {"province_id": province.id, "province_name": province.name,
                "from_country_id": previous, "to_country_id": attacker.id}
    battle.result["province_transfer"] = transfer
    _push_event(battle, tick,
                f"🏴 {attacker.name} captures {province.name}! "
                f"The map has changed.", "capture")
    return transfer


async def _settle_losses(db, battle: Battle, countries: dict):
    """Burn lost equipment against real inventories so casualties weaken
    future combat strength. AI forces are theater assets (no stockpile)."""
    catalog = await game_engine.get_equipment_catalog(db)
    for side in ("attacker", "defender"):
        country = countries[side]
        if country is None or is_ai_country(country):
            continue
        for domain, eq_map in (battle.result.get("equipment_losses", {}).get(side) or {}).items():
            for eq_id, lost in (eq_map or {}).items():
                if not lost:
                    continue
                row = (await db.execute(
                    select(Building).where(
                        Building.country_id == country.id,
                        Building.kind == f"equip_{eq_id}",
                    )
                )).scalar_one_or_none()
                if row:
                    burned = min(row.quantity or 0, lost)
                    row.quantity -= burned
                    spec = catalog.get(eq_id) or {}
                    country.military_power = max(
                        0, (country.military_power or 0) - (spec.get("power", 0) or 0) * burned)


async def _award_commander_experience(db, battle: Battle):
    """Commanders learn from real battles: +1 XP per tick commanded."""
    seen = set()
    for d in DOMAINS:
        for side in ("attacker", "defender"):
            cid = battle.fronts[d][side].get("commander_id")
            if cid and cid not in seen:
                seen.add(cid)
                cmd = await db.get(Commander, cid)
                if cmd:
                    cmd.experience = (cmd.experience or 0) + max(1, battle.tick)


async def _resolve(db, battle: Battle, countries: dict, att_total, def_total,
                   att_morale, def_morale, outcome: str = None, reason: str = None):
    battle.status = "resolved"
    battle.phase = "resolution"
    battle.ended_at = _utc()
    score_att = att_total * (0.5 + att_morale / 100)
    score_def = def_total * (0.5 + def_morale / 100)
    att_raw = sum(battle.fronts[d]["attacker"]["raw"] for d in DOMAINS)
    def_raw = sum(battle.fronts[d]["defender"]["raw"] for d in DOMAINS)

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
        # War reparations: 5% of the loser's treasury changes hands.
        spoils = (loser_country.treasury or 0) * 0.05
        loser_country.treasury = (loser_country.treasury or 0) - spoils
        winner_country.treasury = (winner_country.treasury or 0) + spoils
        battle.result["spoils"] = round(spoils, 2)
        battle.winner_id = winner_country.id

    # An attacker victory over a linked province takes it, however won
    # (breakthrough, annihilation, collapse, or retreat).
    if outcome == "attacker_victory":
        await _capture_province(db, battle, countries, battle.tick)

    # Casualties now bite future strength: burn real inventory.
    await _settle_losses(db, battle, countries)
    await _award_commander_experience(db, battle)

    # Commander contribution: raw power fielded under each commander.
    contributions = {}
    for d in DOMAINS:
        for side in ("attacker", "defender"):
            cid = battle.fronts[d][side].get("commander_id")
            if not cid:
                continue
            raw = sum((it.get("power", 0) or 0) * (it.get("quantity", 0) or 0)
                      for it in _domain_items(battle.deployment, side, d))
            cmd = await db.get(Commander, cid)
            contributions[str(cid)] = {
                "name": cmd.name if cmd else f"Commander {cid}",
                "side": side, "domain": d,
                "raw_power": round(raw, 1),
                "level": cmd.level if cmd else 0,
                "experience": cmd.experience if cmd else 0,
            }

    battle.result.update({
        "outcome": outcome,
        "reason": reason,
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
        "superiority": {d: battle.fronts[d].get("superiority", "contested") for d in DOMAINS},
        "fronts": {d: {"status": battle.fronts[d].get("status"),
                       "progress": battle.fronts[d].get("progress"),
                       "attacker_power": battle.fronts[d]["attacker"].get("power"),
                       "defender_power": battle.fronts[d]["defender"].get("power")}
                   for d in DOMAINS},
        "commanders": contributions,
    })

    strongest = max(DOMAINS, key=lambda d: battle.fronts[d]["attacker"]["power"] + battle.fronts[d]["defender"]["power"])
    transfer = battle.result.get("province_transfer")
    log = CombatLog(
        world_id=battle.world_id, attacker_id=battle.attacker_id,
        defender_id=battle.defender_id,
        winner_id=winner_country.id if winner_country else None,
        target_province_id=getattr(battle, "province_id", None),
        captured_province_id=(transfer or {}).get("province_id"),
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
    db.add(log)
    if outcome == "stalemate":
        _push_event(battle, battle.tick,
                    f"🤝 Stalemate after {battle.tick} ticks. "
                    f"Casualties — A:{battle.result['casualties']['attacker']} / "
                    f"D:{battle.result['casualties']['defender']}.", "result")
    else:
        _push_event(battle, battle.tick,
                    f"🏆 {winner_country.name} wins the battle ({reason})! "
                    f"Casualties — A:{battle.result['casualties']['attacker']} / "
                    f"D:{battle.result['casualties']['defender']}.", "result")


async def retreat_battle(db, battle: Battle, country_id: int) -> Battle:
    """A participant withdraws: the other side wins immediately.
    A retreating defender abandons the contested province (capture)."""
    if battle.status not in ("deployment", "active"):
        raise ValueError(f"Battle is {battle.status}; cannot retreat")
    side = _side_of(battle, country_id)
    if not side:
        raise ValueError("Country is not part of this battle")
    other = "defender" if side == "attacker" else "attacker"
    countries = await _load_participants(db, battle)
    _push_event(battle, battle.tick,
                f"🏳️ {countries[side].name} retreats from the battlefield!", "info")
    if side == "defender":
        await _capture_province(db, battle, countries, battle.tick)
    await _recompute_powers(db, battle, countries)
    att_total = sum(battle.fronts[d]["attacker"]["power"] for d in DOMAINS)
    def_total = sum(battle.fronts[d]["defender"]["power"] for d in DOMAINS)
    att_morale = sum(battle.fronts[d]["attacker"]["morale"] for d in DOMAINS) / 3
    def_morale = sum(battle.fronts[d]["defender"]["morale"] for d in DOMAINS) / 3
    await _resolve(db, battle, countries, att_total, def_total,
                   att_morale, def_morale,
                   outcome=f"{other}_victory", reason="retreat")
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def cancel_battle(db, battle: Battle) -> Battle:
    """Abort a battle still in deployment. No settlement, no capture."""
    if battle.status != "deployment":
        raise ValueError("Only battles in deployment can be cancelled")
    battle.status = "cancelled"
    battle.phase = "cancelled"
    battle.ended_at = _utc()
    battle.result["outcome"] = "cancelled"
    _push_event(battle, battle.tick, "🚫 Battle cancelled before engagement.", "info")
    _snapshot(battle)
    await db.commit()
    await db.refresh(battle)
    return battle


async def get_battle_report(db, battle: Battle) -> dict:
    """Full battle report assembled from authoritative backend state."""
    attacker = await db.get(Country, battle.attacker_id)
    defender = await db.get(Country, battle.defender_id)
    province = await db.get(Province, battle.province_id) if getattr(battle, "province_id", None) else None
    major = [e for e in (battle.events or [])
             if e.get("kind") in ("result", "capture", "info")][-20:]
    return {
        "id": battle.id,
        "world_id": battle.world_id,
        "attacker": {"id": attacker.id, "name": attacker.name} if attacker else None,
        "defender": {"id": defender.id, "name": defender.name} if defender else None,
        "province": {"id": province.id, "name": province.name,
                     "owner_id": province.owner_id,
                     "terrain": province.terrain} if province else None,
        "terrain": battle.terrain,
        "status": battle.status,
        "phase": battle.phase,
        "tick": battle.tick,
        "max_ticks": battle.max_ticks,
        "seed": battle.seed,
        "result": battle.result or {},
        "orders": battle.orders or [],
        "major_events": major,
        "event_count": len(battle.events or []),
        "winner_id": battle.winner_id,
        "created_at": battle.created_at.isoformat() if battle.created_at else None,
        "ended_at": battle.ended_at.isoformat() if battle.ended_at else None,
    }
