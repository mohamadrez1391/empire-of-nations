"""Game engine - core business logic for Empire of Nations."""
import random
from django.db import transaction
from django.db import models
from django.db.models import Sum, Q
from .models import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig,
    PowerPlant, Mine, DefenseFactory,
    TradeRoute, Sanction, NuclearProgram, Satellite,
    MilitaryEquipment, CountryInventory, CountryInfrastructure,
)

# ─── Constants ───
BUILDING_CATALOG = {
    "factory": {"cost_treasury": 500, "income": 150, "gdp": 200},
    "power_plant": {"cost_treasury": 800, "cost_energy": 150, "income": 100, "gdp": 150},
    "refinery": {"cost_treasury": 1000, "income": 200, "gdp": 250},
    "barracks": {"cost_treasury": 400, "income": 0, "approval": 5},
    "research_center": {"cost_treasury": 1200, "research_speed": 1.5, "gdp": 100},
    "port": {"cost_treasury": 900, "income": 120, "trade_bonus": 0.1},
    "airport": {"cost_treasury": 1500, "income": 80, "gdp": 300},
}

UNIT_CATALOG = {
    # Ground Units
    "infantry": {"cost_treasury": 100, "cost_manpower": 50, "power": 10, "upkeep_treasury": 5, "type": "land"},
    "armor": {"cost_treasury": 300, "cost_manpower": 20, "power": 30, "upkeep_treasury": 15, "type": "land"},
    "artillery": {"cost_treasury": 250, "cost_manpower": 30, "power": 25, "upkeep_treasury": 10, "type": "land"},
    # Air Units
    "fighter": {"cost_treasury": 500, "cost_manpower": 10, "power": 50, "upkeep_treasury": 25, "type": "air"},
    "bomber": {"cost_treasury": 700, "cost_manpower": 8, "power": 60, "upkeep_treasury": 35, "type": "air"},
    "recon": {"cost_treasury": 350, "cost_manpower": 5, "power": 15, "upkeep_treasury": 15, "type": "air"},
    # Naval Units
    "destroyer": {"cost_treasury": 600, "cost_manpower": 15, "power": 40, "upkeep_treasury": 20, "type": "sea"},
    "carrier": {"cost_treasury": 1200, "cost_manpower": 30, "power": 80, "upkeep_treasury": 50, "type": "sea"},
    "submarine": {"cost_treasury": 800, "cost_manpower": 10, "power": 55, "upkeep_treasury": 30, "type": "sea"},
    # Intelligence Units
    "spy": {"cost_treasury": 200, "cost_manpower": 2, "power": 0, "upkeep_treasury": 10, "type": "intel"},
    "saboteur": {"cost_treasury": 300, "cost_manpower": 3, "power": 0, "upkeep_treasury": 15, "type": "intel"},
}

RESEARCH_FIELDS = ["military", "economy", "energy", "medicine", "communications", "industry", "naval", "air_force", "intelligence", "agriculture"]

GOVERNMENT_MODIFIERS = {
    "republic": {"income": 1.1, "approval": 1.05, "military": 0.9, "research": 1.1, "diplomacy": 1.2},
    "monarchy": {"income": 0.9, "approval": 0.95, "military": 1.1, "research": 0.9, "diplomacy": 0.9},
    "dictatorship": {"income": 0.85, "approval": 0.85, "military": 1.2, "research": 0.8, "diplomacy": 0.7},
    "theocracy": {"income": 0.8, "approval": 1.15, "military": 0.85, "research": 0.7, "diplomacy": 0.6},
}


def create_event(world_id, category, message, payload=None):
    LiveEvent.objects.create(world_id=world_id, category=category, message=message, payload=payload)


def build_structure(country, kind):
    if kind not in BUILDING_CATALOG:
        raise ValueError(f"Unknown building type: {kind}")
    spec = BUILDING_CATALOG[kind]
    if country.treasury < spec.get("cost_treasury", 0):
        raise ValueError("Insufficient treasury")
    if country.energy < spec.get("cost_energy", 0):
        raise ValueError("Insufficient energy")

    country.treasury -= spec.get("cost_treasury", 0)
    country.energy -= spec.get("cost_energy", 0)
    country.save()

    building, created = Building.objects.get_or_create(country=country, kind=kind, defaults={'quantity': 0})
    building.quantity += 1
    building.save()
    create_event(country.world_id, "build", f"{country.name} built a {kind}")


def recruit_unit(country, unit_type, quantity):
    if unit_type not in UNIT_CATALOG:
        raise ValueError(f"Unknown unit type: {unit_type}")
    if quantity < 1:
        raise ValueError("Quantity must be at least 1")
    spec = UNIT_CATALOG[unit_type]
    if country.treasury < spec["cost_treasury"] * quantity:
        raise ValueError("Insufficient treasury")
    if country.manpower < spec["cost_manpower"] * quantity:
        raise ValueError("Insufficient manpower")

    country.treasury -= spec["cost_treasury"] * quantity
    country.manpower -= spec["cost_manpower"] * quantity
    country.save()

    unit, created = Unit.objects.get_or_create(country=country, unit_type=unit_type, defaults={'quantity': 0})
    unit.quantity += quantity
    unit.save()
    create_event(country.world_id, "recruit", f"{country.name} recruited {quantity} {unit_type}")


def start_research(country, field):
    if field not in RESEARCH_FIELDS:
        raise ValueError(f"Unknown research field: {field}")
    if ResearchProject.objects.filter(country=country, is_active=True).exists():
        raise ValueError("Already researching something")

    project, created = ResearchProject.objects.get_or_create(country=country, field=field)
    project.is_active = True
    project.save()
    create_event(country.world_id, "research", f"{country.name} started researching {field}")


def spy_operation(spy_country, target_country, operation_type, current_turn=0):
    """Execute a spy operation against another country."""
    if spy_country.world_id != target_country.world_id:
        raise ValueError("Cannot spy on countries in different worlds")
    if spy_country.id == target_country.id:
        raise ValueError("Cannot spy on yourself")

    spy_count = sum(u.quantity for u in spy_country.units.all() if u.unit_type in ('spy', 'saboteur'))
    if spy_count == 0:
        raise ValueError("No spy units available")

    if operation_type == "intel":
        # Gather intelligence - reveals target's stats
        create_event(spy_country.world_id, "intelligence",
            f"{spy_country.name} gathered intelligence on {target_country.name}")
        return {"type": "intel", "target": target_country.name,
                "military_power": target_country.military_power,
                "treasury": int(target_country.treasury),
                "technology_level": target_country.technology_level}

    elif operation_type == "sabotage":
        # Sabotage - damages target's treasury and approval
        damage = random.randint(50, 200)
        target_country.treasury = max(0, target_country.treasury - damage)
        target_country.public_approval = max(0, target_country.public_approval - 10)
        target_country.save(update_fields=['treasury', 'public_approval'])
        create_event(spy_country.world_id, "intelligence",
            f"{spy_country.name} sabotaged {target_country.name}! Lost {damage} treasury!")
        return {"type": "sabotage", "damage": damage}

    elif operation_type == "assassinate":
        # Assassination attempt - reduces target's approval
        success = random.random() < 0.4
        if success:
            target_country.public_approval = max(0, target_country.public_approval - 15)
            target_country.save(update_fields=['public_approval'])
            create_event(spy_country.world_id, "intelligence",
                f"{spy_country.name} assassinated a key official in {target_country.name}!")
            return {"type": "assassinate", "success": True}
        else:
            create_event(spy_country.world_id, "intelligence",
                f"{spy_country.name}'s assassination attempt in {target_country.name} failed!")
            return {"type": "assassinate", "success": False}

    elif operation_type == "propaganda":
        # Propaganda - increases spy country's approval, decreases target's
        spy_country.public_approval = min(100, spy_country.public_approval + 5)
        target_country.public_approval = max(0, target_country.public_approval - 5)
        spy_country.save(update_fields=['public_approval'])
        target_country.save(update_fields=['public_approval'])
        create_event(spy_country.world_id, "intelligence",
            f"{spy_country.name} launched propaganda campaign against {target_country.name}")
        return {"type": "propaganda"}

    raise ValueError("Unknown operation type")


def launch_attack(attacker, defender, domain, current_turn=0):
    if defender.world_id != attacker.world_id:
        raise ValueError("Cannot attack countries in different worlds")
    if attacker.id == defender.id:
        raise ValueError("Cannot attack yourself")
    if attacker.last_attack_turn >= 0 and (current_turn - attacker.last_attack_turn) < 2:
        raise ValueError("Must wait 2 turns between attacks")

    attacker_power = sum(u.quantity * UNIT_CATALOG.get(u.unit_type, {}).get("power", 10) for u in attacker.units.all())
    defender_power = sum(u.quantity * UNIT_CATALOG.get(u.unit_type, {}).get("power", 10) for u in defender.units.all())

    domain_multiplier = {"land": 1.0, "air": 1.2, "sea": 0.9}.get(domain, 1.0)
    noise = random.uniform(0.8, 1.2)
    winner = attacker if attacker_power * domain_multiplier * noise > defender_power else defender
    loser = defender if winner == attacker else attacker

    attacker_loss_ratio = random.uniform(0.05, 0.15) if winner == attacker else random.uniform(0.15, 0.30)
    defender_loss_ratio = random.uniform(0.15, 0.30) if winner == attacker else random.uniform(0.05, 0.15)

    attacker_losses = {}
    for unit in attacker.units.all():
        loss = max(0, int(unit.quantity * attacker_loss_ratio))
        unit.quantity = max(0, unit.quantity - loss)
        unit.save()
        if loss > 0:
            attacker_losses[unit.unit_type] = loss

    defender_losses = {}
    for unit in defender.units.all():
        loss = max(0, int(unit.quantity * defender_loss_ratio))
        unit.quantity = max(0, unit.quantity - loss)
        unit.save()
        if loss > 0:
            defender_losses[unit.unit_type] = loss

    CombatLog.objects.create(
        world_id=attacker.world_id, attacker=attacker, defender=defender, winner=winner,
        domain=domain, summary=f"{winner.name} won the {domain} battle!",
        attacker_losses=attacker_losses, defender_losses=defender_losses,
    )

    attacker.at_war = True
    defender.at_war = True
    attacker.last_attack_turn = current_turn
    attacker.save(update_fields=['at_war', 'last_attack_turn'])
    defender.save(update_fields=['at_war'])

    # Province capture
    captured = None
    if winner == attacker:
        province = Province.objects.filter(owner=defender).first()
        if province:
            province.owner = attacker
            province.save()
            captured = province.name or f"Province #{province.id}"

    create_event(attacker.world_id, "war",
        f"{attacker.name} attacked {defender.name}! {winner.name} won!" +
        (f" Captured {captured}!" if captured else ""))

    return {"winner_id": winner.id, "winner_name": winner.name, "captured_province": captured}



def create_alliance(country, name, description):
    if AllianceMembership.objects.filter(country=country).exists():
        raise ValueError("Already in an alliance")
    alliance = Alliance.objects.create(world_id=country.world_id, name=name, founder=country, description=description)
    AllianceMembership.objects.create(alliance=alliance, country=country, role="leader")
    create_event(country.world_id, "alliance", f"{country.name} founded alliance '{name}'")
    return alliance


def join_alliance(country, alliance):
    if AllianceMembership.objects.filter(country=country).exists():
        raise ValueError("Already in an alliance")
    AllianceMembership.objects.create(alliance=alliance, country=country, role="member")
    create_event(country.world_id, "alliance", f"{country.name} joined alliance '{alliance.name}'")


def leave_alliance(country):
    membership = AllianceMembership.objects.filter(country=country).first()
    if not membership:
        raise ValueError("Not in any alliance")
    alliance_name = membership.alliance.name
    membership.delete()
    create_event(country.world_id, "alliance", f"{country.name} left alliance '{alliance_name}'")


def disband_alliance(country):
    membership = AllianceMembership.objects.filter(country=country).first()
    if not membership or membership.role != "leader":
        raise ValueError("Only alliance leader can disband")
    alliance = membership.alliance
    AllianceMessage.objects.filter(alliance=alliance).delete()
    AllianceMembership.objects.filter(alliance=alliance).delete()
    alliance.delete()
    create_event(country.world_id, "alliance", f"Alliance '{alliance.name}' was disbanded")


def send_alliance_message(country, message):
    membership = AllianceMembership.objects.filter(country=country).first()
    if not membership:
        raise ValueError("Not in any alliance")
    return AllianceMessage.objects.create(alliance=membership.alliance, country=country, message=message)


def propose_relation(source, target_id, relation_type):
    if source.id == target_id:
        raise ValueError("Cannot create relation with yourself")
    from .models import Country as C
    try:
        target = C.objects.get(id=target_id, world_id=source.world_id)
    except C.DoesNotExist:
        raise ValueError("Target country not found in same world")
    if DiplomaticRelation.objects.filter(source=source, target_id=target_id).exists():
        raise ValueError("Relation already exists")
    DiplomaticRelation.objects.create(world_id=source.world_id, source=source, target_id=target_id, relation_type=relation_type)
    create_event(source.world_id, "diplomacy", f"{source.name} proposed {relation_type} with {target.name}")


def respond_relation(country, relation_id, accept):
    try:
        relation = DiplomaticRelation.objects.get(id=relation_id)
    except DiplomaticRelation.DoesNotExist:
        raise ValueError("Relation not found")
    if relation.target_id != country.id and relation.source_id != country.id:
        raise ValueError("Not your relation")
    if accept:
        relation.status = "active"
        relation.save()
        if relation.relation_type == "war":
            relation.source.at_war = True
            relation.source.save()
            country.at_war = True
            country.save()
        create_event(country.world_id, "diplomacy", f"{country.name} accepted {relation.relation_type}")
    else:
        relation.delete()
        create_event(country.world_id, "diplomacy", f"{country.name} rejected diplomatic proposal")


def deploy_units(country, province_id, unit_type, quantity):
    unit = Unit.objects.filter(country=country, unit_type=unit_type).first()
    if not unit or unit.quantity < quantity:
        raise ValueError("Insufficient units")
    try:
        province = Province.objects.get(id=province_id, owner=country)
    except Province.DoesNotExist:
        raise ValueError("Province not owned")
    unit.quantity -= quantity
    unit.save()
    pf, created = ProvinceForce.objects.get_or_create(
        country=country, province=province, unit_type=unit_type, defaults={'quantity': 0})
    pf.quantity += quantity
    pf.save()


def create_movement(country, from_id, to_id, unit_type, quantity):
    from_p = Province.objects.filter(id=from_id, owner=country).first()
    to_p = Province.objects.filter(id=to_id, owner=country).first()
    if not from_p or not to_p:
        raise ValueError("Invalid provinces")
    ArmyMovement.objects.create(
        world_id=country.world_id, country=country,
        from_province=from_p, to_province=to_p,
        unit_type=unit_type, quantity=quantity, eta_turn=1
    )


# ══════════════════════════════════════════════════════════════════════════════
# TURN ADVANCEMENT
# ══════════════════════════════════════════════════════════════════════════════

UNREST_THRESHOLDS = {
    "revolution": {"approval_max": 20, "chance": 0.25, "severity": 8, "turns": 5, "cost_mult": 3.0, "effect_treasury": -0.25, "effect_approval": -25, "effect_gdp": -0.20},
    "riot": {"approval_max": 35, "chance": 0.18, "severity": 6, "turns": 4, "cost_mult": 2.0, "effect_treasury": -0.12, "effect_approval": -15, "effect_gdp": -0.10},
    "strike": {"approval_max": 50, "chance": 0.12, "severity": 4, "turns": 3, "cost_mult": 1.5, "effect_treasury": -0.06, "effect_approval": -10, "effect_gdp": -0.06},
    "protest": {"approval_max": 65, "chance": 0.06, "severity": 2, "turns": 2, "cost_mult": 1.0, "effect_treasury": -0.03, "effect_approval": -5, "effect_gdp": -0.03},
}

GLOBAL_EVENT_CATALOG = [
    {"event_type": "economic_crisis", "name_en": "Economic Crisis", "name_fa": "بحران اقتصادی", "desc_en": "Global market crash", "desc_fa": "سقوط بازار جهانی", "effect_type": "negative", "effect_treasury_mult": 0.7, "effect_gdp_mult": 0.8, "duration": 3, "weight": 10},
    {"event_type": "pandemic", "name_en": "Pandemic", "name_fa": "همه‌گیری", "desc_en": "Disease outbreak", "desc_fa": "شیوع بیماری", "effect_type": "negative", "effect_manpower_mult": 0.8, "duration": 4, "weight": 8},
    {"event_type": "earthquake", "name_en": "Earthquake", "name_fa": "زلزله", "desc_en": "Natural disaster", "desc_fa": "بلای طبیعی", "effect_type": "negative", "effect_treasury_mult": 0.85, "duration": 2, "weight": 6},
    {"event_type": "new_resources", "name_en": "New Resources", "name_fa": "منابع جدید", "desc_en": "Resource discovery", "desc_fa": "کشف منابع", "effect_type": "positive", "bonus_resources": {"energy": 50}, "duration": 0, "weight": 7},
    {"event_type": "tech_leap", "name_en": "Tech Breakthrough", "name_fa": "جهش فناوری", "desc_en": "Scientific advance", "desc_fa": "پیشرفت علمی", "effect_type": "positive", "effect_research_mult": 2.0, "bonus_tech_level": 1, "duration": 3, "weight": 5},
    {"event_type": "trade_boom", "name_en": "Trade Boom", "name_fa": "رونق تجاری", "desc_en": "Trade surge", "desc_fa": "افزایش تجارت", "effect_type": "positive", "effect_treasury_mult": 1.5, "effect_gdp_mult": 1.3, "duration": 3, "weight": 8},
    {"event_type": "golden_age", "name_en": "Golden Age", "name_fa": "عصر طلایی", "desc_en": "Era of prosperity", "desc_fa": "دوره شکوفایی", "effect_type": "positive", "effect_treasury_mult": 1.2, "effect_gdp_mult": 1.2, "duration": 4, "weight": 3},
    {"event_type": "famine", "name_en": "Famine", "name_fa": "قحطی", "desc_en": "Food shortage worldwide", "desc_fa": "کمبود غذا در سراسر جهان", "effect_type": "negative", "effect_manpower_mult": 0.7, "effect_approval_mult": 0.8, "duration": 3, "weight": 5},
    {"event_type": "cultural_renaissance", "name_en": "Cultural Renaissance", "name_fa": "رنسانس فرهنگی", "desc_en": "Arts and culture flourish", "desc_fa": "شکوفایی هنر و فرهنگ", "effect_type": "positive", "effect_approval_mult": 1.3, "effect_research_mult": 1.2, "duration": 3, "weight": 4},
    {"event_type": "military_coup", "name_en": "Military Coup", "name_fa": "کودتای نظامی", "desc_en": "Government overthrown", "desc_fa": "سقوط دولت", "effect_type": "negative", "effect_approval_mult": 0.5, "duration": 2, "weight": 4},
    {"event_type": "diplomatic_summit", "name_en": "Diplomatic Summit", "name_fa": "اجلاس دیپلماتیک", "desc_en": "World leaders meet", "desc_fa": "رهبران جهان گرد هم می‌آیند", "effect_type": "positive", "effect_approval_mult": 1.2, "effect_treasury_mult": 1.1, "duration": 2, "weight": 6},
    {"event_type": "natural_disaster", "name_en": "Tsunami", "name_fa": "سونامی", "desc_en": "Massive tidal wave", "desc_fa": "امواج عظیم", "effect_type": "negative", "effect_treasury_mult": 0.75, "effect_manpower_mult": 0.9, "duration": 2, "weight": 4},
    {"event_type": "gold_rush", "name_en": "Gold Rush", "name_fa": "هجوم طلا", "desc_en": "Gold discovered", "desc_fa": "کشف طلا", "effect_type": "positive", "bonus_resources": {"energy": 30}, "effect_treasury_mult": 1.4, "duration": 2, "weight": 5},
    {"event_type": "cyber_attack", "name_en": "Cyber Attack", "name_fa": "حمله سایبری", "desc_en": "Infrastructure hacked", "desc_fa": "زیرساخت‌ها هک شد", "effect_type": "negative", "effect_research_mult": 0.6, "effect_gdp_mult": 0.85, "duration": 2, "weight": 4},
    {"event_type": "rebellion", "name_en": "Internal Rebellion", "name_fa": "شورش داخلی", "desc_en": "Civil war breaks out", "desc_fa": "جنگ داخلی آغاز می‌شود", "effect_type": "negative", "effect_approval_mult": 0.6, "effect_military_mult": 0.7, "duration": 3, "weight": 5},
    {"event_type": "alliance_formation", "name_en": "New Alliance", "name_fa": "اتحاد جدید", "desc_en": "Countries form new alliance", "desc_fa": "کشورها اتحاد جدید تشکیل می‌دهند", "effect_type": "positive", "effect_approval_mult": 1.2, "effect_diplomacy_mult": 1.3, "duration": 3, "weight": 4},
    {"event_type": "resource_boom", "name_en": "Resource Boom", "name_fa": "شکوفایی منابع", "desc_en": "Natural resources discovered", "desc_fa": "منابع طبیعی کشف شد", "effect_type": "positive", "bonus_resources": {"energy": 70}, "duration": 0, "weight": 6},
    {"event_type": "energy_crisis", "name_en": "Energy Crisis", "name_fa": "بحران انرژی", "desc_en": "Power shortage", "desc_fa": "کمبود برق", "effect_type": "negative", "effect_energy_mult": 0.6, "effect_gdp_mult": 0.8, "duration": 3, "weight": 5},
    {"event_type": "golden_harvest", "name_en": "Golden Harvest", "name_fa": "برداشت طلایی", "desc_en": "Record harvest", "desc_fa": "رکورد برداشت محصول", "effect_type": "positive", "effect_approval_mult": 1.4, "effect_treasury_mult": 1.2, "duration": 2, "weight": 4},
]


def advance_world(world):
    # Process army movements
    for movement in ArmyMovement.objects.filter(world=world, status='in_transit'):
        movement.eta_turn -= 1
        if movement.eta_turn <= 0:
            movement.status = 'arrived'
            movement.save()
            pf_from = ProvinceForce.objects.filter(
                country=movement.country, province=movement.from_province, unit_type=movement.unit_type).first()
            if pf_from:
                pf_from.quantity = max(0, pf_from.quantity - movement.quantity)
                pf_from.save()
            pf_to, _ = ProvinceForce.objects.get_or_create(
                country=movement.country, province=movement.to_province, unit_type=movement.unit_type, defaults={'quantity': 0})
            pf_to.quantity += movement.quantity
            pf_to.save()

    # Process global events
    _process_global_events(world)

    # Recalculate all countries
    for country in Country.objects.filter(world=world):
        _apply_global_events(country)
        _recalculate_country(country)
        _process_infrastructure(country)
        _process_unrest(country)

    # War exhaustion decay
    Country.objects.filter(world=world, at_war=False).update(
        war_exhaustion=models.F('war_exhaustion') - 1)

    world.turn += 1
    world.save()
    create_event(world.id, "system", f"Turn {world.turn} has begun")

    return _check_victory(world)


def _recalculate_country(country):
    govt = GOVERNMENT_MODIFIERS.get(country.government_type, GOVERNMENT_MODIFIERS["republic"])
    base_income = 200 + (country.tax_rate * 10)
    building_income = sum(BUILDING_CATALOG.get(b.kind, {}).get("income", 0) * b.quantity for b in country.buildings.all())
    province_bonus = sum(p.resource_bonus for p in country.provinces.all())
    research_bonus = 1.0
    for r in country.research_projects.filter(field="economy"):
        research_bonus += r.level * 0.05

    total_income = (base_income + building_income + province_bonus) * govt["income"] * research_bonus

    # Global event multipliers
    income_mult = 1.0
    gdp_mult = 1.0
    research_mult = 1.0
    for ge in GlobalEvent.objects.filter(world=country.world, is_active=True):
        income_mult *= ge.effect_treasury_mult
        gdp_mult *= ge.effect_gdp_mult
        research_mult *= ge.effect_research_mult

    total_income *= income_mult
    country.treasury += total_income
    country.gdp = max(0, country.gdp + total_income * 0.3 * gdp_mult)

    # Army upkeep
    total_upkeep = sum(UNIT_CATALOG.get(u.unit_type, {}).get("upkeep_treasury", 0) * u.quantity for u in country.units.all())
    total_power = sum(UNIT_CATALOG.get(u.unit_type, {}).get("power", 10) * u.quantity for u in country.units.all())
    country.treasury -= total_upkeep
    country.military_power = total_power

    # Approval decay
    country.public_approval = max(0, min(100, country.public_approval + (50 - country.tax_rate) * 0.1))

    # Population growth
    growth_rate = 0.001 * (country.public_approval / 100)
    country.population = int(country.population * (1 + growth_rate))

    # War exhaustion
    if country.at_war:
        country.war_exhaustion = min(100, country.war_exhaustion + 2)
    else:
        country.war_exhaustion = max(0, country.war_exhaustion - 1)

    country.save()

    # Research progress
    for r in country.research_projects.filter(is_active=True):
        r.progress += (10 + (country.technology_level * 2)) * research_mult
        if r.progress >= r.required_points:
            r.level += 1
            r.progress = 0
            r.required_points *= 1.35
            r.is_active = False
            r.save()
            country.technology_level += 1
            country.influence += 5
            country.save(update_fields=['technology_level', 'influence'])


def _process_unrest(country):
    from django.db.models import Count
    for unrest in country.unrests.filter(is_active=True):
        unrest.turns_remaining -= 1
        if unrest.turns_remaining <= 0:
            unrest.is_active = False
            unrest.save()
        else:
            country.treasury = max(0, country.treasury + unrest.effect_treasury)
            country.public_approval = max(0, min(100, country.public_approval + unrest.effect_approval))
            country.gdp = max(0, country.gdp + unrest.effect_gdp)
            country.save(update_fields=['treasury', 'public_approval', 'gdp'])

    active_count = country.unrests.filter(is_active=True).count()
    if active_count >= 2:
        return

    for event_type in ["revolution", "riot", "strike", "protest"]:
        threshold = UNREST_THRESHOLDS[event_type]
        if country.public_approval < threshold["approval_max"] and random.random() < threshold["chance"]:
            suppression_cost = country.treasury * threshold["cost_mult"] * 0.1
            CivilUnrest.objects.create(
                country=country, event_type=event_type, severity=threshold["severity"],
                turns_remaining=threshold["turns"], suppression_cost=round(suppression_cost, 2),
                effect_treasury=round(country.treasury * threshold["effect_treasury"], 2),
                effect_approval=threshold["effect_approval"],
                effect_gdp=round(country.gdp * threshold["effect_gdp"], 2),
            )
            create_event(country.world_id, "unrest", f"{country.name} suffers from {event_type}!")
            if event_type == "revolution":
                govts = ["republic", "monarchy", "dictatorship", "theocracy"]
                country.government_type = random.choice([g for g in govts if g != country.government_type])
                country.save(update_fields=['government_type'])
            break


def suppress_unrest(country, unrest_id):
    try:
        unrest = CivilUnrest.objects.get(id=unrest_id, country=country, is_active=True)
    except CivilUnrest.DoesNotExist:
        raise ValueError("Active unrest not found")
    if country.treasury < unrest.suppression_cost:
        raise ValueError(f"Insufficient treasury. Need ${unrest.suppression_cost:.0f}")
    country.treasury -= unrest.suppression_cost
    country.save(update_fields=['treasury'])
    unrest.is_active = False
    unrest.save()
    country.public_approval = min(100, country.public_approval + 5)
    country.save(update_fields=['public_approval'])
    create_event(country.world_id, "system", f"{country.name} suppressed {unrest.event_type}")
    return {"ok": True, "cost": unrest.suppression_cost}


def _process_global_events(world):
    for ge in GlobalEvent.objects.filter(world=world, is_active=True):
        ge.turns_remaining -= 1
        if ge.turns_remaining <= 0:
            ge.is_active = False
            ge.save()

    if random.random() > 0.15:
        return
    total_weight = sum(e["weight"] for e in GLOBAL_EVENT_CATALOG)
    roll = random.uniform(0, total_weight)
    cumulative = 0
    chosen = GLOBAL_EVENT_CATALOG[0]
    for event in GLOBAL_EVENT_CATALOG:
        cumulative += event["weight"]
        if roll <= cumulative:
            chosen = event
            break
    GlobalEvent.objects.create(
        world=world, event_type=chosen["event_type"],
        name_en=chosen["name_en"], name_fa=chosen["name_fa"],
        description_en=chosen.get("desc_en", ""), description_fa=chosen.get("desc_fa", ""),
        effect_type=chosen["effect_type"],
        effect_treasury_mult=chosen.get("effect_treasury_mult", 1.0),
        effect_gdp_mult=chosen.get("effect_gdp_mult", 1.0),
        effect_research_mult=chosen.get("effect_research_mult", 1.0),
        effect_manpower_mult=chosen.get("effect_manpower_mult", 1.0),
        bonus_resources=chosen.get("bonus_resources"),
        bonus_tech_level=chosen.get("bonus_tech_level", 0),
        duration_turns=chosen["duration"], turns_remaining=chosen["duration"],
    )
    create_event(world.id, "global_event", f"Global Event: {chosen['name_en']} / {chosen['name_fa']}")


def _apply_global_events(country):
    for ge in GlobalEvent.objects.filter(world=country.world, is_active=True):
        if ge.turns_remaining == ge.duration_turns:
            if ge.bonus_resources:
                for resource, amount in ge.bonus_resources.items():
                    if hasattr(country, resource):
                        setattr(country, resource, getattr(country, resource) + amount)
            if ge.bonus_tech_level > 0:
                country.technology_level += ge.bonus_tech_level
            country.save()


def _check_victory(world):
    try:
        config = VictoryConfig.objects.get(world=world, is_active=True)
    except VictoryConfig.DoesNotExist:
        return None
    if config.winner:
        return None

    countries = list(Country.objects.filter(world=world))
    if not countries:
        return None

    if world.turn >= config.max_turns:
        best = max(countries, key=lambda c: c.military_power + c.gdp * 0.01 + c.influence + c.technology_level * 50)
        config.winner = best
        config.winner_type = "timeout"
        config.save()
        create_event(world.id, "victory", f"Game Over! {best.name} wins!")
        return {"winner_id": best.id, "winner_name": best.name, "type": "timeout"}

    checks = [
        ("military", config.military_threshold, lambda c: c.military_power),
        ("economic", config.economic_threshold, lambda c: c.gdp),
        ("tech", config.tech_threshold, lambda c: c.technology_level),
        ("influence", config.influence_threshold, lambda c: c.influence),
    ]
    for vtype, threshold, getter in checks:
        for country in countries:
            if getter(country) >= threshold:
                config.winner = country
                config.winner_type = vtype
                config.save()
                create_event(world.id, "victory", f"{country.name} achieved {vtype} victory!")
                return {"winner_id": country.id, "winner_name": country.name, "type": vtype}

    return None


# ══════════════════════════════════════════════════════════════════════════════
# INFRASTRUCTURE & ECONOMY SERVICES
# ══════════════════════════════════════════════════════════════════════════════

POWER_PLANT_COSTS = {
    "coal": {"treasury": 2000},
    "gas": {"treasury": 3000},
    "nuclear": {"treasury": 10000, "uranium": 50},
    "solar": {"treasury": 4000},
    "hydro": {"treasury": 3500},
    "oil": {"treasury": 2500},
}
POWER_PLANT_OUTPUT = {
    "coal": 80, "gas": 100, "nuclear": 300, "solar": 50, "hydro": 120, "oil": 90,
}
POWER_PLANT_FUEL_COST = {
    "coal": 15, "gas": 20, "nuclear": 5, "solar": 0, "hydro": 0, "oil": 25,
}

MINE_COSTS = {
    "iron": {"treasury": 1500},
    "coal": {"treasury": 1200},
    "copper": {"treasury": 1800},
    "uranium": {"treasury": 8000},
    "rare_earth": {"treasury": 6000},
    "gold": {"treasury": 5000},
}
MINE_OUTPUT = {
    "iron": 40, "coal": 50, "copper": 30, "uranium": 10, "rare_earth": 15, "gold": 8,
}
MINE_UPGRADE_MULT = 1.4

DEFENSE_FACTORY_COSTS = {
    "small_arms": {"treasury": 2000},
    "tanks": {"treasury": 8000},
    "artillery": {"treasury": 5000},
    "aircraft": {"treasury": 12000},
    "ships": {"treasury": 10000},
    "missiles": {"treasury": 15000, "energy": 500},
    "drones": {"treasury": 6000, "energy": 300},
    "electronics": {"treasury": 4000, "energy": 400},
}
DEFENSE_FACTORY_OUTPUT = {
    "small_arms": 20, "tanks": 5, "artillery": 8, "aircraft": 3,
    "ships": 2, "missiles": 4, "drones": 10, "electronics": 15,
}
DEFENSE_FACTORY_UPGRADE_MULT = 1.5

SATELLITE_COST = {"treasury": 20000, "energy": 800}
SATELLITE_LAUNCH_TURNS = 3

NUCLEAR_RESEARCH_COST = 50000
NUCLEAR_WARHEAD_COST = {"treasury": 10000, "uranium": 20}



def build_power_plant(country, plant_type="coal", name=""):
    if plant_type not in POWER_PLANT_COSTS:
        raise ValueError(f"Unknown plant type: {plant_type}")
    cost = POWER_PLANT_COSTS[plant_type]
    if country.treasury < cost["treasury"]:
        raise ValueError(f"Insufficient treasury (need ${cost['treasury']})")

    country.treasury -= cost["treasury"]
    country.save()

    plant = PowerPlant.objects.create(
        country=country, name=name or f"{plant_type.title()}-Plant-{PowerPlant.objects.filter(country=country).count() + 1}",
        plant_type=plant_type, energy_output=POWER_PLANT_OUTPUT[plant_type],
        fuel_cost_per_turn=POWER_PLANT_FUEL_COST[plant_type]
    )
    create_event(country.world_id, "build", f"{country.name} built a {plant_type} power plant")
    return plant


def build_mine(country, resource_type="iron", name=""):
    if resource_type not in MINE_COSTS:
        raise ValueError(f"Unknown resource type: {resource_type}")
    cost = MINE_COSTS[resource_type]
    if country.treasury < cost["treasury"]:
        raise ValueError(f"Insufficient treasury (need ${cost['treasury']})")

    country.treasury -= cost["treasury"]
    country.save()

    mine = Mine.objects.create(
        country=country, name=name or f"{resource_type.title()}-Mine-{Mine.objects.filter(country=country).count() + 1}",
        resource_type=resource_type, daily_output=MINE_OUTPUT[resource_type], maintenance_cost=80.0
    )
    create_event(country.world_id, "build", f"{country.name} built a {resource_type} mine")
    return mine


def upgrade_mine(mine):
    cost = int(MINE_COSTS.get(mine.resource_type, MINE_COSTS["iron"])["treasury"] * (MINE_UPGRADE_MULT ** mine.level))
    if mine.country.treasury < cost:
        raise ValueError(f"Insufficient treasury (need ${cost})")

    mine.country.treasury -= cost
    mine.country.save()
    mine.level += 1
    mine.daily_output = round(mine.daily_output * 1.35, 1)
    mine.maintenance_cost = round(mine.maintenance_cost * 1.15, 1)
    mine.save()
    create_event(mine.country.world_id, "build", f"{mine.country.name} upgraded {mine.resource_type} mine to level {mine.level}")


def build_defense_factory(country, product_type="small_arms", name=""):
    if product_type not in DEFENSE_FACTORY_COSTS:
        raise ValueError(f"Unknown product type: {product_type}")
    cost = DEFENSE_FACTORY_COSTS[product_type]
    if country.treasury < cost["treasury"]:
        raise ValueError(f"Insufficient treasury (need ${cost['treasury']})")
    if country.energy < cost.get("energy", 0):
        raise ValueError(f"Insufficient energy (need {cost.get('energy', 0)})")

    country.treasury -= cost["treasury"]
    country.energy -= cost.get("energy", 0)
    country.save()

    factory = DefenseFactory.objects.create(
        country=country, name=name or f"{product_type.title()}-Factory-{DefenseFactory.objects.filter(country=country).count() + 1}",
        product_type=product_type, production_rate=DEFENSE_FACTORY_OUTPUT[product_type],
        maintenance_cost=200.0
    )
    create_event(country.world_id, "build", f"{country.name} built a {product_type} defense factory")
    return factory


def upgrade_defense_factory(factory):
    cost = int(DEFENSE_FACTORY_COSTS.get(factory.product_type, DEFENSE_FACTORY_COSTS["small_arms"])["treasury"] * (DEFENSE_FACTORY_UPGRADE_MULT ** factory.level))
    if factory.country.treasury < cost:
        raise ValueError(f"Insufficient treasury (need ${cost})")

    factory.country.treasury -= cost
    factory.country.save()
    factory.level += 1
    factory.production_rate = round(factory.production_rate * 1.3, 1)
    factory.maintenance_cost = round(factory.maintenance_cost * 1.2, 1)
    factory.save()
    create_event(factory.country.world_id, "build", f"{factory.country.name} upgraded {factory.product_type} factory to level {factory.level}")


def create_trade_route(source, destination_id, resource_type, quantity_per_turn, price_per_unit, duration_turns):
    if source.id == destination_id:
        raise ValueError("Cannot trade with yourself")
    try:
        destination = Country.objects.get(id=destination_id, world=source.world)
    except Country.DoesNotExist:
        raise ValueError("Destination not found in same world")

    valid_resources = ["energy", "iron", "coal", "copper", "uranium", "gold"]
    if resource_type not in valid_resources:
        raise ValueError(f"Invalid resource type: {resource_type}")

    if resource_type == "energy" and source.energy < quantity_per_turn:
        raise ValueError(f"Insufficient {resource_type}")

    route = TradeRoute.objects.create(
        world=source.world, source=source, destination=destination,
        resource_type=resource_type, quantity_per_turn=quantity_per_turn,
        price_per_unit=price_per_unit, duration_turns=duration_turns,
        turns_remaining=duration_turns
    )
    create_event(source.world_id, "trade", f"{source.name} established trade route with {destination.name} for {resource_type}")
    return route


def impose_sanction(source, target_id, sanction_type, description, duration_turns):
    if source.id == target_id:
        raise ValueError("Cannot sanction yourself")
    try:
        target = Country.objects.get(id=target_id, world=source.world)
    except Country.DoesNotExist:
        raise ValueError("Target not found in same world")

    if Sanction.objects.filter(source=source, target=target, is_active=True).exists():
        raise ValueError("Sanction already active")

    sanction = Sanction.objects.create(
        world=source.world, source=source, target=target,
        sanction_type=sanction_type, description=description,
        duration_turns=duration_turns, turns_remaining=duration_turns
    )
    create_event(source.world_id, "diplomacy", f"{source.name} imposed {sanction_type} sanctions on {target.name}")
    return sanction


def start_nuclear_program(country):
    if NuclearProgram.objects.filter(country=country).exists():
        raise ValueError("Nuclear program already exists")
    program = NuclearProgram.objects.create(country=country, stage="research")
    create_event(country.world_id, "research", f"{country.name} started a nuclear weapons program")
    return program


def launch_nuclear(attacker, target):
    try:
        program = NuclearProgram.objects.get(country=attacker, is_active=True)
    except NuclearProgram.DoesNotExist:
        raise ValueError("No active nuclear program")
    if program.stage != "armed" or program.warhead_count < 1:
        raise ValueError("No nuclear warheads available")

    program.warhead_count -= 1
    if program.warhead_count <= 0:
        program.stage = "depleted"
    program.save()

    damage_mult = 3.0
    target.military_power = max(0, int(target.military_power * 0.3))
    target.treasury = max(0, target.treasury * 0.2)
    target.gdp = max(0, target.gdp * 0.25)
    target.public_approval = max(0, target.public_approval - 50)
    target.population = int(target.population * 0.7)
    target.save()

    CombatLog.objects.create(
        world_id=attacker.world_id, attacker=attacker, defender=target, winner=attacker,
        domain="nuclear", summary=f"{attacker.name} launched a nuclear strike on {target.name}!",
        attacker_losses={}, defender_losses={"military": "devastated", "population": "30% losses"},
    )

    create_event(attacker.world_id, "war", f"NUCLEAR STRIKE: {attacker.name} launched nuclear weapons on {target.name}!")
    return {"success": True, "damage": "devastating", "warheads_remaining": program.warhead_count}


def launch_satellite(country, name, satellite_type):
    cost = SATELLITE_COST
    if country.treasury < cost["treasury"]:
        raise ValueError(f"Insufficient treasury (need ${cost['treasury']})")
    if country.energy < cost["energy"]:
        raise ValueError(f"Insufficient energy (need {cost['energy']})")

    country.treasury -= cost["treasury"]
    country.energy -= cost["energy"]
    country.save()

    satellite = Satellite.objects.create(
        country=country, name=name, satellite_type=satellite_type,
        orbit_turn=country.world.turn + SATELLITE_LAUNCH_TURNS
    )
    create_event(country.world_id, "research", f"{country.name} launched satellite '{name}' ({satellite_type})")
    return satellite


# ─── Enhanced Turn Processing for Infrastructure ───

def _process_infrastructure(country):
    """Process all infrastructure production per turn."""
    # Power plants generate energy
    for plant in country.power_plants.filter(is_active=True):
        if plant.plant_type in ("coal", "oil") and country.energy < plant.fuel_cost_per_turn:
            plant.is_active = False
            plant.save()
            continue
        if plant.plant_type in ("coal", "oil"):
            country.energy -= plant.fuel_cost_per_turn
        country.energy += int(plant.energy_output)

    # Mines produce resources
    for mine in country.mines.filter(is_active=True):
        resource_map = {"iron": "treasury", "coal": "energy", "copper": "treasury", "uranium": "treasury",
                        "rare_earth": "energy", "gold": "treasury"}
        field = resource_map.get(mine.resource_type, "treasury")
        if field == "treasury":
            country.treasury += int(mine.daily_output * 10)
        else:
            setattr(country, field, getattr(country, field) + int(mine.daily_output))
        country.treasury -= mine.maintenance_cost

    # Defense factories produce military units
    for factory in country.defense_factories.filter(is_active=True):
        unit_map = {
            "small_arms": "infantry", "tanks": "armor", "artillery": "artillery",
            "aircraft": "fighter", "ships": "destroyer", "missiles": "artillery",
            "drones": "recon", "electronics": "infantry",
        }
        unit_type = unit_map.get(factory.product_type, "infantry")
        unit, _ = Unit.objects.get_or_create(country=country, unit_type=unit_type, defaults={"quantity": 0})
        unit.quantity += int(factory.production_rate)
        unit.save()
        country.treasury -= factory.maintenance_cost

    # Process trade routes
    for route in TradeRoute.objects.filter(source=country, is_active=True):
        if route.resource_type == "energy" and country.energy >= route.quantity_per_turn:
            country.energy -= route.quantity_per_turn
            country.treasury += route.quantity_per_turn * route.price_per_unit
            route.turns_remaining -= 1
            if route.turns_remaining <= 0:
                route.is_active = False
            route.save()

    # Process incoming trade
    for route in TradeRoute.objects.filter(destination=country, is_active=True):
        if route.resource_type == "energy":
            country.energy += route.quantity_per_turn

    # Process sanctions
    for sanction in Sanction.objects.filter(target=country, is_active=True):
        country.treasury = int(country.treasury * sanction.effect_treasury_mult)
        sanction.turns_remaining -= 1
        if sanction.turns_remaining <= 0:
            sanction.is_active = False
            sanction.save()


    # Process economic infrastructure (daily income)
    from .infra_catalog import get_infra_item, get_infra_income
    for infra in CountryInfrastructure.objects.filter(country=country):
        daily_income = get_infra_income(infra.infra_type, infra.level)
        country.treasury += daily_income
        infra.daily_income = daily_income
        infra.save(update_fields=['daily_income'])
    country.save(update_fields=['treasury'])

    # Process nuclear program research


    try:
        program = NuclearProgram.objects.get(country=country, stage="research")
        program.research_progress += country.technology_level * 5
        if program.research_progress >= program.required_research:
            program.stage = "development"
            program.required_research *= 2
            program.research_progress = 0
        program.save()
    except NuclearProgram.DoesNotExist:
        pass

    try:
        program = NuclearProgram.objects.get(country=country, stage="development")
        program.research_progress += country.technology_level * 3
        if program.research_progress >= program.required_research:
            program.stage = "armed"
            program.warhead_count += 1
            program.is_active = True
            program.research_progress = 0
            program.required_research *= 2.5
        program.save()
    except NuclearProgram.DoesNotExist:
        pass

    # Launch satellites
    for sat in country.satellites.filter(is_operational=False):
        if country.world.turn >= sat.orbit_turn:
            sat.is_operational = True
            sat.save()
            create_event(country.world_id, "research", f"Satellite '{sat.name}' is now operational")

    country.save()


# ══════════════════════════════════════════════════════════════════════════════
# MILITARY EQUIPMENT SHOP
# ══════════════════════════════════════════════════════════════════════════════

def buy_equipment(country, equipment_id, quantity=1):
    try:
        equipment = MilitaryEquipment.objects.get(id=equipment_id, is_active=True)
    except MilitaryEquipment.DoesNotExist:
        raise ValueError("Equipment not found")

    if quantity < 1:
        raise ValueError("Quantity must be at least 1")

    total_price = equipment.price * quantity
    total_energy = equipment.energy_cost * quantity
    total_manpower = equipment.manpower_cost * quantity

    if country.treasury < total_price:
        raise ValueError(f"Insufficient treasury (need ${total_price:,.0f}, have ${country.treasury:,.0f})")
    if country.energy < total_energy:
        raise ValueError(f"Insufficient energy (need {total_energy:,.0f})")
    if country.manpower < total_manpower:
        raise ValueError(f"Insufficient manpower (need {total_manpower})")

    country.treasury -= total_price
    country.energy -= total_energy
    country.manpower -= total_manpower
    country.military_power += equipment.power * quantity
    country.save()

    inventory, created = CountryInventory.objects.get_or_create(
        country=country, equipment=equipment, defaults={'quantity': 0}
    )
    inventory.quantity += quantity
    inventory.save()

    create_event(country.world_id, "military",
        f"{country.name} purchased {quantity}x {equipment.name} for ${total_price:,.0f}")

    return {
        'ok': True,
        'equipment': equipment.name,
        'quantity': quantity,
        'total_cost': total_price,
        'new_treasury': country.treasury,
        'new_military_power': country.military_power,
    }


def sell_equipment(country, equipment_id, quantity=1):
    try:
        equipment = MilitaryEquipment.objects.get(id=equipment_id)
    except MilitaryEquipment.DoesNotExist:
        raise ValueError("Equipment not found")

    try:
        inventory = CountryInventory.objects.get(country=country, equipment=equipment)
    except CountryInventory.DoesNotExist:
        raise ValueError("You don't own this equipment")

    if inventory.quantity < quantity:
        raise ValueError(f"Insufficient quantity (have {inventory.quantity})")

    sell_price = int(equipment.price * 0.5 * quantity)

    inventory.quantity -= quantity
    if inventory.quantity <= 0:
        inventory.delete()
    else:
        inventory.save()

    country.treasury += sell_price
    country.military_power = max(0, country.military_power - equipment.power * quantity)
    country.save()

    create_event(country.world_id, "military",
        f"{country.name} sold {quantity}x {equipment.name} for ${sell_price:,.0f}")

    return {
        'ok': True,
        'equipment': equipment.name,
        'quantity': quantity,
        'sell_price': sell_price,
        'new_treasury': country.treasury,
        'new_military_power': country.military_power,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# BATTLE ENGINE — see game/battle_engine.py for the full implementation
# ═══════════════════════════════════════════════════════════════════════════════

# Legacy stubs removed. Use game/battle_engine.py instead:
#   from . import battle_engine
#   battle = battle_engine.create_battle(attacker, defender, terrain, province)
#   battle = battle_engine.advance_battle(battle)

def _legacy_calculate_combat_effectiveness(unit, terrain_modifier=1.0, air_superiority=0.0, naval_superiority=0.0,
                                   commander=None, supply=100.0, fuel=100.0, ammunition=100.0):
    """
    Calculate combat effectiveness for a battle unit using real game state.
    
    Effectiveness = base_power * terrain * commander * technology * equipment_quality * 
                    supply * fuel * ammunition * air_factor * naval_factor
    
    All factors are derived from actual game state, not random.
    """
    from .models import MilitaryEquipment, CountryInventory
    
    # Base power from unit catalog
    unit_catalog = {
        'infantry': 10, 'armor': 30, 'artillery': 25,
        'fighter': 50, 'bomber': 60, 'recon': 15,
        'destroyer': 40, 'carrier': 80, 'submarine': 55,
    }
    
    base_power = unit_catalog.get(unit.unit_type, 10) * unit.quantity
    
    # Terrain modifier
    terrain_factor = terrain_modifier
    
    # Commander bonus
    commander_bonus = 1.0
    if commander and hasattr(commander, 'level'):
        commander_bonus = 1.0 + (commander.level - 1) * 0.05  # +5% per level
    
    # Air superiority factor
    air_factor = 1.0 + air_superiority * 0.2  # +20% per 10% air superiority
    
    # Naval superiority factor
    naval_factor = 1.0 + naval_superiority * 0.2
    
    # Supply factor
    supply_factor = min(1.0, supply / 100.0)
    
    # Fuel factor
    fuel_factor = min(1.0, fuel / 100.0)
    
    # Ammunition factor
    ammo_factor = min(1.0, ammunition / 100.0)
    
    # Final effectiveness
    effectiveness = base_power * terrain_factor * commander_bonus * air_factor * naval_factor * \
                    supply_factor * fuel_factor * ammo_factor
    
    return max(0, effectiveness)


def _legacy_process_battle_tick(battle):
    """
    Process one tick of battle progression.
    Returns dict with battle state, events, and resolution status.
    """
    from .models import Battle, BattleFront, BattleUnit, BattleEvent, BattleDamage
    
    # Get active fronts
    fronts = BattleFront.objects.filter(battle=battle)
    
    events = []
    total_attacker_casualties = 0
    total_defender_casualties = 0
    
    for front in fronts:
        # Get units for each side using the side field
        attacker_units = BattleUnit.objects.filter(front=front, battle=battle, side='attacker')
        defender_units = BattleUnit.objects.filter(front=front, battle=battle, side='defender')
        
        # Calculate effectiveness for each side
        attacker_effectiveness = 0.0
        defender_effectiveness = 0.0
        
        # Process each attacker unit
        for unit in attacker_units:
            # Get supporting modifiers
            air_sup = front.air_support / 100.0
            nav_sup = front.artillery_support / 100.0  # reuse artillery field for naval/naval support
            supply = unit.supply
            fuel = unit.fuel
            ammo = unit.ammunition
            
            eff = calculate_combat_effectiveness(
                unit,
                terrain_modifier=front.terrain_modifier,
                air_superiority=air_sup,
                naval_superiority=nav_sup,
                supply=supply,
                fuel=fuel,
                ammunition=ammo,
            )
            attacker_effectiveness += eff
            
            # Consume resources proportional to effectiveness
            fuel_consumption = max(0.1, eff / 1000.0)
            ammo_consumption = max(0.1, eff / 500.0)
            
            unit.fuel = max(0, unit.fuel - fuel_consumption)
            unit.ammunition = max(0, unit.ammunition - ammo_consumption)
            
            # Check for damage states affecting morale
            if unit.fuel <= 20:
                unit.morale = max(0, unit.morale - 5)
            if unit.ammunition <= 20:
                unit.morale = max(0, unit.morale - 3)
            
            unit.save()
            total_attacker_casualties += max(0, int(eff * 0.01))  # 1% casualty ratio per effectiveness
        
        # Process each defender unit
        for unit in defender_units:
            air_sup = front.air_support / 100.0
            nav_sup = front.artillery_support / 100.0
            supply = unit.supply
            fuel = unit.fuel
            ammo = unit.ammunition
            
            eff = calculate_combat_effectiveness(
                unit,
                terrain_modifier=front.terrain_modifier,
                air_superiority=air_sup,
                naval_superiority=nav_sup,
                supply=supply,
                fuel=fuel,
                ammunition=ammo,
            )
            defender_effectiveness += eff
            
            # Consume resources
            fuel_consumption = max(0.1, eff / 1000.0)
            ammo_consumption = max(0.1, eff / 500.0)
            
            unit.fuel = max(0, unit.fuel - fuel_consumption)
            unit.ammunition = max(0, unit.ammunition - ammo_consumption)
            
            if unit.fuel <= 20:
                unit.morale = max(0, unit.morale - 5)
            if unit.ammunition <= 20:
                unit.morale = max(0, unit.morale - 3)
            
            unit.save()
            total_defender_casualties += max(0, int(eff * 0.01))
        
        # Update front progress based on relative effectiveness
        total_eff = attacker_effectiveness + defender_effectiveness
        if total_eff > 0:
            progress = (attacker_effectiveness - defender_effectiveness) / total_eff
        else:
            progress = 0.0
        
        # Clamp progress to -1 to 1 range
        progress = max(-1.0, min(1.0, progress))
        front.progress = progress
        
        # Determine front status based on progress and morale
        if progress > 0.6 and front.morale > 50:
            front.status = 'advancing'
        elif progress < -0.6 and front.morale < 30:
            front.status = 'collapsing'
        elif abs(progress) < 0.3:
            front.status = 'stable'
        elif progress > 0:
            front.status = 'advancing'
        elif progress < 0:
            front.status = 'retreating'
        else:
            front.status = 'contested'
        
        front.casualties = (total_attacker_casualties + total_defender_casualties) / 2
        front.save()
        
        # Generate events based on front status change
        if progress > 0.3:
            BattleEvent.objects.create(
                battle=battle,
                front=front,
                event_type='front_advance',
                tick=battle.tick,
                message=f"{front.front_name} front advancing ({front.get_status_display()})",
            )
        elif progress < -0.3:
            BattleEvent.objects.create(
                battle=battle,
                front=front,
                event_type='front_advance',
                tick=battle.tick,
                message=f"{front.front_name} front retreating ({front.get_status_display()})",
            )
        
        # Check for battle resolution - if one side has no remaining units
        remaining_attacker = BattleUnit.objects.filter(front=front, battle=battle, side='attacker').aggregate(
            total=Sum('quantity'))['total'] or 0
        remaining_defender = BattleUnit.objects.filter(front=front, battle=battle, side='defender').aggregate(
            total=Sum('quantity'))['total'] or 0
        
        # Check morale depletion across all fronts
        all_fronts = BattleFront.objects.filter(battle=battle)
        all_eliminated = True
        for f in all_fronts:
            ra = BattleUnit.objects.filter(front=f, battle=battle, side='attacker').aggregate(
                total=Sum('quantity'))['total'] or 0
            rd = BattleUnit.objects.filter(front=f, battle=battle, side='defender').aggregate(
                total=Sum('quantity'))['total'] or 0
            if ra > 0 and rd > 0:
                all_eliminated = False
                break
        
        if all_eliminated or front.morale <= 0:
            # Battle resolved
            battle.phase = 'resolved'
            battle.resolved_at = timezone.now()
            battle.save()
            
            # Determine winner based on remaining strength across all fronts
            total_attacker_remaining = 0
            total_defender_remaining = 0
            for f in all_fronts:
                total_attacker_remaining += BattleUnit.objects.filter(front=f, battle=battle, side='attacker').aggregate(
                    total=Sum('quantity'))['total'] or 0
                total_defender_remaining += BattleUnit.objects.filter(front=f, battle=battle, side='defender').aggregate(
                    total=Sum('quantity'))['total'] or 0
            
            if total_attacker_remaining > total_defender_remaining:
                winner = battle.war.attacker
            else:
                winner = battle.war.defender
            
            # Create casualty records
            BattleCasualty.objects.create(
                battle=battle,
                country=winner,
                unit_type='mixed',
                quantity_lost=total_defender_remaining,
                damage_state_before='NORMAL',
            )
            BattleCasualty.objects.create(
                battle=battle,
                country=battle.war.attacker if winner == battle.war.defender else battle.war.defender,
                unit_type='mixed',
                quantity_lost=total_attacker_remaining,
                damage_state_before='NORMAL',
            )
            
            # Log war outcome
            create_event(battle.war.world_id, "war",
                f"{battle.war.attacker.name} vs {battle.war.defender.name}: {winner.name} wins the war!")
        
    return {
        'battle': {'id': battle.id, 'phase': battle.phase, 'tick': battle.tick},
        'events': [],
        'fronts': [],
    }
