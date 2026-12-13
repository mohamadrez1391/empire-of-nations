"""Game engine - core business logic for Empire of Nations."""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException

import random
from app.models.user import User
from app.models.game import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig, Equipment
)

# ─── Constants ───
BUILDING_CATALOG = {
    "factory": {"cost_treasury": 500, "income": 150, "gdp": 200},
    "power_plant": {"cost_treasury": 800, "income": 100, "gdp": 150},
    "refinery": {"cost_treasury": 1000, "income": 200, "gdp": 250},
    "barracks": {"cost_treasury": 400, "income": 0, "approval": 5},
    "research_center": {"cost_treasury": 1200, "research_speed": 1.5, "gdp": 100},
    "port": {"cost_treasury": 900, "income": 120, "trade_bonus": 0.1},
    "airport": {"cost_treasury": 1500, "income": 80, "gdp": 300},
}

# ─── Infrastructure Catalog (daily income + approval) ───
INFRA_CATALOG = {
    # Investment & Income
    "agriculture":     {"cost_treasury": 30000, "daily_income": 20000, "approval": 3, "category": "income"},
    "road_transit":    {"cost_treasury": 20000, "daily_income": 10000, "approval": 2, "category": "income"},
    "solar_farm":      {"cost_treasury": 15000, "daily_income": 7000,  "approval": 4, "category": "income"},
    "hydro_dam":       {"cost_treasury": 10000, "daily_income": 5000,  "approval": 3, "category": "income"},
    "nuclear_plant":   {"cost_treasury": 70000, "daily_income": 10000, "approval": 2, "category": "income"},
    "uranium_mine":    {"cost_treasury": 40000, "daily_income": 20000, "approval": 5, "category": "income"},
    "ammo_factory":    {"cost_treasury": 10000, "daily_income": 3000,  "approval": 1, "category": "income"},
    "military_equipment_factory": {"cost_treasury": 25000, "daily_income": 8000, "approval": 2, "category": "income"},
    "oil_refinery":    {"cost_treasury": 6000,  "daily_income": 3000,  "approval": 1, "category": "income"},
    "gold_mine":       {"cost_treasury": 10000, "daily_income": 5000,  "approval": 1, "category": "income"},
    "diamond_mine":    {"cost_treasury": 5000,  "daily_income": 2500,  "approval": 1, "category": "income"},
    "game_company":     {"cost_treasury": 12000, "daily_income": 4000,  "approval": 4, "category": "income"},
    "electronics_factory": {"cost_treasury": 18000, "daily_income": 6000, "approval": 2, "category": "income"},
    "ai_company":      {"cost_treasury": 50000, "daily_income": 15000, "approval": 6, "category": "income"},
    "ai_research_center": {"cost_treasury": 100000, "daily_income": 30000, "approval": 8, "category": "income"},
    "data_center":     {"cost_treasury": 75000, "daily_income": 20000, "approval": 2, "category": "income"},
    # Welfare (no income, only approval)
    "hospital":        {"cost_treasury": 15000, "daily_income": 0,     "approval": 8,  "category": "welfare"},
    "school":          {"cost_treasury": 8000,  "daily_income": 0,     "approval": 5,  "category": "welfare"},
    "university":      {"cost_treasury": 25000, "daily_income": 0,     "approval": 8,  "category": "welfare"},
    "housing_complex": {"cost_treasury": 10000, "daily_income": 0,     "approval": 4,  "category": "welfare"},
    "city_park":       {"cost_treasury": 4000,  "daily_income": 0,     "approval": 3,  "category": "welfare"},
    "highway":         {"cost_treasury": 20000, "daily_income": 0,     "approval": 4,  "category": "welfare"},
    "railway":         {"cost_treasury": 50000, "daily_income": 0,     "approval": 6,  "category": "welfare"},
    "metro":           {"cost_treasury": 100000, "daily_income": 0,    "approval": 10, "category": "welfare"},
    "power_station":   {"cost_treasury": 30000, "daily_income": 0,     "approval": 5,  "category": "welfare"},
    "water_network":   {"cost_treasury": 10000, "daily_income": 0,     "approval": 6,  "category": "welfare"},
    "fast_internet":   {"cost_treasury": 20000, "daily_income": 0,     "approval": 7,  "category": "welfare"},
    "stadium":         {"cost_treasury": 40000, "daily_income": 0,     "approval": 5,  "category": "welfare"},
    "amusement_park":  {"cost_treasury": 15000, "daily_income": 0,     "approval": 5,  "category": "welfare"},
    "cinema":          {"cost_treasury": 5000,  "daily_income": 0,     "approval": 2,  "category": "welfare"},
    "luxury_hotel":    {"cost_treasury": 25000, "daily_income": 0,     "approval": 4,  "category": "welfare"},
}

UNIT_CATALOG = {
    "infantry": {"cost_treasury": 100, "cost_manpower": 50, "power": 10, "upkeep_treasury": 5},
    "armor": {"cost_treasury": 300, "cost_manpower": 20, "power": 30, "upkeep_treasury": 15},
    "artillery": {"cost_treasury": 250, "cost_manpower": 30, "power": 25, "upkeep_treasury": 10},
    "fighter": {"cost_treasury": 500, "cost_manpower": 10, "power": 50, "upkeep_treasury": 25},
    "naval": {"cost_treasury": 600, "cost_manpower": 15, "power": 40, "upkeep_treasury": 20},
}

RESEARCH_FIELDS = ["military", "economy", "energy", "medicine", "communications", "industry"]

# ═══ War System Constants ═══

# Equipment categories that participate in each attack domain
DOMAIN_ATTACK_CATEGORIES = {
    "land": ["infantry", "armor", "defense"],
    "air": ["air_force", "drones"],
    "sea": ["navy"],
    "missile": ["missiles"],
    "cyber": ["cyber"],
}

# Equipment categories that provide defense in each domain
DOMAIN_DEFENSE_CATEGORIES = {
    "land": ["infantry", "armor", "defense"],
    "air": ["air_defense"],
    "sea": ["navy"],
    "missile": ["air_defense"],
    "cyber": ["cyber"],
}

# Domain multipliers: attacker bonus / defender advantage
DOMAIN_MULTIPLIERS = {
    "land":    {"attack": 1.0,  "defense": 1.2},
    "air":     {"attack": 1.1,  "defense": 0.85},
    "sea":     {"attack": 0.95, "defense": 1.15},
    "missile": {"attack": 1.25, "defense": 0.75},
    "cyber":   {"attack": 0.9,  "defense": 1.0},
}

# Province names template for countries
PROVINCE_TEMPLATES = [
    {"name_suffix": "_capital", "defense": 3, "resource": 100},
    {"name_suffix": "_north",   "defense": 1, "resource": 50},
    {"name_suffix": "_south",   "defense": 1, "resource": 50},
    {"name_suffix": "_east",    "defense": 1, "resource": 40},
    {"name_suffix": "_west",    "defense": 1, "resource": 40},
]

# ═══ Military Equipment Catalog ═══
EQUIPMENT_CATALOG = {
    # 👥 Infantry
    "infantry_100": {"cost": 200, "power": 15, "category": "infantry", "name": "100 Infantry"},
    "commander_2": {"cost": 300, "power": 25, "category": "infantry", "name": "2 Field Commanders"},
    "rpg_10": {"cost": 500, "power": 35, "category": "infantry", "name": "10 RPG Gunners"},
    "patrol_100": {"cost": 400, "power": 10, "category": "infantry", "name": "100 Urban Patrol"},
    "border_100": {"cost": 300, "power": 12, "category": "infantry", "name": "100 Border Guards"},
    "intel_50": {"cost": 1500, "power": 40, "category": "infantry", "name": "50 Field Intelligence"},
    "commando_50": {"cost": 3000, "power": 80, "category": "infantry", "name": "50 Airborne Commandos"},
    "mountain_30": {"cost": 2000, "power": 55, "category": "infantry", "name": "30 Mountain Warfare"},
    "diver_30": {"cost": 4000, "power": 70, "category": "infantry", "name": "30 Combat Divers"},
    "robot_op_20": {"cost": 5000, "power": 90, "category": "infantry", "name": "20 Robotic Operators"},
    "scientist_10": {"cost": 8000, "power": 50, "category": "infantry", "name": "10 Military Scientists"},
    "medic_20": {"cost": 1000, "power": 20, "category": "infantry", "name": "20 Combat Medics"},
    # 🚜 Armor & Artillery
    "tank_light": {"cost": 6000, "power": 120, "category": "armor", "name": "10 Light Tanks"},
    "tank_medium": {"cost": 15000, "power": 200, "category": "armor", "name": "10 Medium Tanks"},
    "tank_heavy": {"cost": 40000, "power": 350, "category": "armor", "name": "10 Heavy Tanks"},
    "apc_light": {"cost": 10000, "power": 60, "category": "armor", "name": "10 Light APCs"},
    "apc_heavy": {"cost": 30000, "power": 100, "category": "armor", "name": "10 Heavy APCs"},
    "ifv": {"cost": 60000, "power": 45, "category": "armor", "name": "10 Light Armored"},
    "mortar_120": {"cost": 1000, "power": 80, "category": "armor", "name": "10 Mortars 120mm"},
    "howitzer_155": {"cost": 3000, "power": 150, "category": "armor", "name": "10 Howitzers 155mm"},
    "rocket_launcher": {"cost": 2000, "power": 200, "category": "armor", "name": "10 MLRS"},
    # 🛡️ Ground Defense
    "bunker": {"cost": 15000, "power": 100, "category": "defense", "name": "10 Mobile Bunkers"},
    "radar": {"cost": 50000, "power": 60, "category": "defense", "name": "5 Long-Range Radars"},
    "mine_antipersonnel": {"cost": 20000, "power": 40, "category": "defense", "name": "10 AP Mines"},
    "mine_antitank": {"cost": 50000, "power": 80, "category": "defense", "name": "10 AT Mines"},
    "flamethrower": {"cost": 30000, "power": 70, "category": "defense", "name": "10 Flamethrowers"},
    "jammer": {"cost": 40000, "power": 50, "category": "defense", "name": "5 Signal Jammers"},
    # ✈️ Air Force
    "f4_phantom": {"cost": 2000, "power": 100, "category": "air_force", "name": "10 F-4 Phantom"},
    "mig29": {"cost": 4000, "power": 150, "category": "air_force", "name": "10 MiG-29"},
    "f14": {"cost": 6000, "power": 180, "category": "air_force", "name": "10 F-14 Tomcat"},
    "f16": {"cost": 10000, "power": 220, "category": "air_force", "name": "10 F-16 Falcon"},
    "f15": {"cost": 15000, "power": 280, "category": "air_force", "name": "10 F-15 Eagle"},
    "rafale": {"cost": 20000, "power": 300, "category": "air_force", "name": "10 Rafale"},
    "typhoon": {"cost": 25000, "power": 320, "category": "air_force", "name": "10 Eurofighter Typhoon"},
    "f35": {"cost": 40000, "power": 400, "category": "air_force", "name": "10 F-35 Lightning II"},
    "su57": {"cost": 60000, "power": 450, "category": "air_force", "name": "10 Su-57 Felon"},
    "j20": {"cost": 50000, "power": 420, "category": "air_force", "name": "10 J-20"},
    "b1": {"cost": 10000, "power": 350, "category": "air_force", "name": "10 B-1 Lancer"},
    "b2": {"cost": 20000, "power": 500, "category": "air_force", "name": "10 B-2 Spirit"},
    "b21": {"cost": 40000, "power": 600, "category": "air_force", "name": "10 B-21 Raider"},
    "heli_light": {"cost": 8000, "power": 100, "category": "air_force", "name": "20 AH-1 Cobra"},
    "heli_medium": {"cost": 20000, "power": 200, "category": "air_force", "name": "20 Apache/Blackhawk"},
    "heli_heavy": {"cost": 35000, "power": 150, "category": "air_force", "name": "20 CH-47 Chinook"},
    # 🛸 Drones
    "drone_recon": {"cost": 10000, "power": 50, "category": "drones", "name": "50 Recon Drones"},
    "drone_kamikaze": {"cost": 20000, "power": 120, "category": "drones", "name": "30 Shahed-136"},
    "drone_predator": {"cost": 30000, "power": 180, "category": "drones", "name": "20 MQ-1 Predator"},
    "drone_reaper": {"cost": 60000, "power": 300, "category": "drones", "name": "10 MQ-9 Reaper"},
    "drone_heavy": {"cost": 100000, "power": 400, "category": "drones", "name": "10 Heavy Combat Drones"},
    "drone_stealth": {"cost": 150000, "power": 500, "category": "drones", "name": "5 Stealth Drones"},
    # 🛡️ Air Defense
    "iron_dome": {"cost": 2000, "power": 150, "category": "air_defense", "name": "2 Iron Dome"},
    "pantsir": {"cost": 3000, "power": 180, "category": "air_defense", "name": "2 Pantsir-S1"},
    "bavar373": {"cost": 60000, "power": 350, "category": "air_defense", "name": "2 Bavar-373"},
    "thaad": {"cost": 40000, "power": 400, "category": "air_defense", "name": "2 THAAD"},
    "s400": {"cost": 80000, "power": 600, "category": "air_defense", "name": "2 S-400"},
    "s500": {"cost": 150000, "power": 800, "category": "air_defense", "name": "1 S-500"},
    "laser_ad": {"cost": 120000, "power": 700, "category": "air_defense", "name": "1 Laser Air Defense"},
    "hypersonic_ad": {"cost": 200000, "power": 900, "category": "air_defense", "name": "1 Hypersonic Defense"},
    # 🌊 Navy
    "boat_fast": {"cost": 30000, "power": 80, "category": "navy", "name": "10 Fast Attack Boats"},
    "corvette": {"cost": 50000, "power": 200, "category": "navy", "name": "1 Corvette"},
    "destroyer": {"cost": 100000, "power": 500, "category": "navy", "name": "1 Aegis Destroyer"},
    "carrier": {"cost": 200000, "power": 800, "category": "navy", "name": "1 Aircraft Carrier"},
    "tanker": {"cost": 300000, "power": 50, "category": "navy", "name": "1 Oil Tanker"},
    "sub_diesel": {"cost": 7000, "power": 300, "category": "navy", "name": "1 Diesel Submarine"},
    "sub_nuclear": {"cost": 20000, "power": 600, "category": "navy", "name": "1 Nuclear Submarine"},
    "navy_seals": {"cost": 5000, "power": 150, "category": "navy", "name": "20 Naval Commandos"},
    "auv": {"cost": 10000, "power": 100, "category": "navy", "name": "5 Underwater Drones"},
    # 🚀 Missiles
    "cruise_missile": {"cost": 2000, "power": 500, "category": "missiles", "name": "1000 Cruise Missiles"},
    "ballistic_short": {"cost": 4000, "power": 600, "category": "missiles", "name": "1000 Short-Range Ballistic"},
    "sam_medium": {"cost": 3000, "power": 400, "category": "missiles", "name": "1000 SAM Missiles"},
    "ballistic_medium": {"cost": 8000, "power": 800, "category": "missiles", "name": "1000 Medium-Range Ballistic"},
    "hypersonic": {"cost": 15000, "power": 1000, "category": "missiles", "name": "1000 Hypersonic Missiles"},
    "icbm": {"cost": 25000, "power": 1500, "category": "missiles", "name": "1000 ICBMs"},
    "nuke_tactical": {"cost": 20000, "power": 3000, "category": "missiles", "name": "1 Tactical Nuke"},
    "nuke_strategic": {"cost": 30000, "power": 5000, "category": "missiles", "name": "1 Strategic Nuke"},
    "chem_weapon": {"cost": 20000, "power": 2500, "category": "missiles", "name": "1 Chemical Weapon"},
    # 🌌 Space
    "sat_spy": {"cost": 15000, "power": 200, "category": "space", "name": "1 Spy Satellite"},
    "sat_com": {"cost": 10000, "power": 150, "category": "space", "name": "1 Comms Satellite"},
    "asat": {"cost": 20000, "power": 300, "category": "space", "name": "5 Anti-Satellite Missiles"},
    # 💻 Cyber
    "hacker_off": {"cost": 8000, "power": 200, "category": "cyber", "name": "10 Offensive Hackers"},
    "hacker_def": {"cost": 5000, "power": 150, "category": "cyber", "name": "10 Defensive Hackers"},
    "botnet": {"cost": 15000, "power": 400, "category": "cyber", "name": "1 Botnet"},
    "malware": {"cost": 25000, "power": 500, "category": "cyber", "name": "1 Advanced Malware"},
    "cryptanalyst": {"cost": 10000, "power": 250, "category": "cyber", "name": "10 Cryptanalysts"},
    # 🔥 Special Ops
    "assassin_pill": {"cost": 500000, "power": 500, "category": "special", "name": "1 Assassination Pill"},
    "assassin_team": {"cost": 800000, "power": 800, "category": "special", "name": "1 Elite Assassin Team"},
    "bribe": {"cost": 1200000, "power": 1000, "category": "special", "name": "1 Cabinet Bribe"},
    "president_decoy": {"cost": 1000000, "power": 300, "category": "special", "name": "1 Presidential Decoy"},
    "commander_decoy": {"cost": 800000, "power": 250, "category": "special", "name": "1 Commander Decoy"},
    "bodyguard": {"cost": 1200000, "power": 400, "category": "special", "name": "1 Presidential Bodyguard"},
    "double_agent": {"cost": 600000, "power": 600, "category": "special", "name": "1 Double Agent"},
}


async def get_equipment_catalog(db: AsyncSession) -> dict:
    """Static EQUIPMENT_CATALOG merged with admin-defined DB equipment (keyed db_<id>)."""
    catalog = dict(EQUIPMENT_CATALOG)
    result = await db.execute(select(Equipment))
    for e in result.scalars().all():
        catalog[f"db_{e.id}"] = {
            "cost": e.price,
            "power": e.power,
            "category": e.category,
            "name": e.name,
            "defense": e.defense,
            "speed": e.speed,
            "range_km": e.range_km,
            "quantity_per_purchase": e.quantity_per_purchase or 1,
        }
    return catalog


# Maps backend equipment categories -> frontend shop category tabs
SHOP_CATEGORY_MAP = {
    "infantry": "human",
    "armor": "armor",
    "artillery": "armor",
    "defense": "defense",
    "air_force": "air",
    "drones": "drone",
    "air_defense": "airdefense",
    "navy": "navy",
    "missiles": "missile",
    "space": "space",
    "cyber": "cyber",
    "special": "special",
}


async def get_shop_catalog(db: AsyncSession) -> list:
    """Merged catalog (static + DB) shaped for the player Equipment Shop.

    Returns a list of items with: id, category (frontend tab key), name_en,
    name_fa, cost, power — so admin-created equipment surfaces in the shop.
    """
    catalog = await get_equipment_catalog(db)
    items = []
    for eq_id, spec in catalog.items():
        backend_cat = spec.get("category", "special")
        shop_cat = SHOP_CATEGORY_MAP.get(backend_cat, "special")
        items.append({
            "id": eq_id,
            "category": shop_cat,
            "name_en": spec.get("name", eq_id),
            "name_fa": spec.get("name_fa") or spec.get("name", eq_id),
            "cost": spec.get("cost", 0),
            "power": spec.get("power", 0),
        })
    return items

GOVERNMENT_MODIFIERS = {
    "republic": {"income": 1.1, "approval": 1.05, "military": 0.9},
    "monarchy": {"income": 0.9, "approval": 0.95, "military": 1.1},
    "dictatorship": {"income": 0.85, "approval": 0.85, "military": 1.2},
    "theocracy": {"income": 0.8, "approval": 1.15, "military": 0.85},
}


async def ensure_ownership(db: AsyncSession, country_id: int, user: User):
    country = await db.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    if country.owner_id != user.id and not user.is_superuser:
        raise HTTPException(status_code=403, detail="Not your country")
    return country


async def create_event(db: AsyncSession, world_id: int, category: str, message: str, payload: dict = None):
    event = LiveEvent(world_id=world_id, category=category, message=message, payload=payload)
    db.add(event)
    await db.flush()


# Deterministic terrain per province slot. The capital is urban ground,
# the rest vary so wars are fought on real, differing battlefields.
PROVINCE_TERRAIN_BY_SUFFIX = {
    "_capital": "urban",
    "_north": "plains",
    "_south": "forest",
    "_east": "hills",
    "_west": "plains",
}


async def create_country_provinces(db: AsyncSession, country: Country):
    """Create 5 provinces for a new country"""
    for i, tmpl in enumerate(PROVINCE_TEMPLATES):
        province = Province(
            world_id=country.world_id,
            owner_id=country.id,
            name=f"{country.name}{tmpl['name_suffix']}",
            x=100 + i * 120,
            y=100 + (i % 2) * 80,
            defense_level=tmpl["defense"],
            resource_bonus=tmpl["resource"],
            terrain=PROVINCE_TERRAIN_BY_SUFFIX.get(tmpl["name_suffix"], "plains"),
        )
        db.add(province)
    await db.flush()


async def get_equipment_power_by_category(db: AsyncSession, country_id: int) -> dict:
    """Calculate total equipment power grouped by category"""
    catalog = await get_equipment_catalog(db)
    result = await db.execute(
        select(Building).where(
            Building.country_id == country_id,
            Building.kind.like("equip_%")
        )
    )
    category_power = {}
    for b in result.scalars():
        equipment_id = b.kind.replace("equip_", "")
        spec = catalog.get(equipment_id)
        if spec:
            cat = spec["category"]
            category_power[cat] = category_power.get(cat, 0) + spec["power"] * b.quantity
    return category_power


async def get_domain_power(db: AsyncSession, country_id: int, domain: str, is_attack: bool = True) -> int:
    """Calculate total power for a specific attack/defense domain"""
    cat_power = await get_equipment_power_by_category(db, country_id)
    if is_attack:
        categories = DOMAIN_ATTACK_CATEGORIES.get(domain, [])
    else:
        categories = DOMAIN_DEFENSE_CATEGORIES.get(domain, [])
    return sum(cat_power.get(cat, 0) for cat in categories)


async def build_structure(db: AsyncSession, country: Country, kind: str):
    if kind not in BUILDING_CATALOG:
        raise HTTPException(status_code=400, detail=f"Unknown building type: {kind}")
    spec = BUILDING_CATALOG[kind]
    if country.treasury < spec.get("cost_treasury", 0):
        raise HTTPException(status_code=400, detail="Insufficient treasury")

    country.treasury -= spec.get("cost_treasury", 0)

    existing = await db.execute(select(Building).where(Building.country_id == country.id, Building.kind == kind))
    building = existing.scalar_one_or_none()
    if building:
        building.quantity += 1
    else:
        building = Building(country_id=country.id, kind=kind, quantity=1)
        db.add(building)

    await create_event(db, country.world_id, "build", f"{country.name} built a {kind}")


async def build_infrastructure(db: AsyncSession, country: Country, kind: str):
    if kind not in INFRA_CATALOG:
        raise HTTPException(status_code=400, detail=f"Unknown infrastructure type: {kind}")
    spec = INFRA_CATALOG[kind]
    cost = spec.get("cost_treasury", 0)
    if country.treasury < cost:
        raise HTTPException(status_code=400, detail=f"Insufficient treasury. Need ${cost:,}")

    country.treasury -= cost

    existing = await db.execute(select(Building).where(Building.country_id == country.id, Building.kind == kind))
    building = existing.scalar_one_or_none()
    if building:
        building.quantity += 1
    else:
        building = Building(country_id=country.id, kind=kind, quantity=1)
        db.add(building)

    # Apply immediate approval bonus
    approval_bonus = spec.get("approval", 0)
    if approval_bonus > 0:
        country.public_approval = min(100, country.public_approval + approval_bonus)

    await create_event(db, country.world_id, "build", f"{country.name} built {kind} for ${cost:,}")
    return {"ok": True, "daily_income": spec.get("daily_income", 0), "approval_bonus": approval_bonus}


async def buy_equipment(db: AsyncSession, country: Country, equipment_id: str):
    """Buy military equipment for a country"""
    catalog = await get_equipment_catalog(db)
    if equipment_id not in catalog:
        raise HTTPException(status_code=400, detail=f"Unknown equipment: {equipment_id}")
    spec = catalog[equipment_id]
    cost = spec["cost"]
    if country.treasury < cost:
        raise HTTPException(status_code=400, detail=f"Insufficient treasury. Need ${cost:,}")

    qty = int(spec.get("quantity_per_purchase", 1) or 1)
    country.treasury -= cost
    country.military_power = (country.military_power or 0) + spec["power"] * qty

    # Store in Building table with kind=equipment_id
    existing = await db.execute(
        select(Building).where(
            Building.country_id == country.id,
            Building.kind == f"equip_{equipment_id}"
        )
    )
    building = existing.scalar_one_or_none()
    if building:
        building.quantity += qty
    else:
        building = Building(country_id=country.id, kind=f"equip_{equipment_id}", quantity=qty)
        db.add(building)

    await create_event(db, country.world_id, "build",
        f"{country.name} purchased {spec['name']} for ${cost:,}")

    return {
        "ok": True,
        "equipment_id": equipment_id,
        "name": spec["name"],
        "cost": cost,
        "power_added": spec["power"] * qty,
        "treasury_remaining": country.treasury,
        "military_power": country.military_power
    }


async def get_country_inventory(db: AsyncSession, country_id: int):
    """Get all equipment owned by a country"""
    catalog = await get_equipment_catalog(db)
    result = await db.execute(
        select(Building).where(
            Building.country_id == country_id,
            Building.kind.like("equip_%")
        )
    )
    buildings = result.scalars().all()
    inventory = []
    for b in buildings:
        equipment_id = b.kind.replace("equip_", "")
        spec = catalog.get(equipment_id)
        if spec:
            inventory.append({
                "id": b.id,
                "equipment_id": equipment_id,
                "name": spec["name"],
                "category": spec["category"],
                "power": spec["power"],
                "quantity": b.quantity,
                "total_power": spec["power"] * b.quantity,
            })
    return inventory


async def collect_offline_income(db: AsyncSession, country: Country):
    """Calculate and collect offline income since last turn"""
    from datetime import datetime, timezone
    
    # Calculate days since last collection (minimum 1 day, maximum 7 days)
    last_advance = country.last_income_collected or country.created_at
    now = datetime.now(timezone.utc)
    if last_advance.tzinfo is None:
        last_advance = last_advance.replace(tzinfo=timezone.utc)
    days_offline = min(7, max(1, int((now - last_advance).total_seconds() / 86400)))
    
    # Calculate daily income
    govt = GOVERNMENT_MODIFIERS.get(country.government_type, GOVERNMENT_MODIFIERS["republic"])
    tax_income_mult = 0.8 + (country.tax_rate / 100) * 0.4
    base_income = 200 * tax_income_mult
    
    # Building income
    buildings = await db.execute(select(Building).where(Building.country_id == country.id))
    building_income = 0
    infra_daily_income = 0
    for b in buildings.scalars():
        spec = BUILDING_CATALOG.get(b.kind, {})
        building_income += spec.get("income", 0) * b.quantity
        infra_spec = INFRA_CATALOG.get(b.kind, {})
        infra_daily_income += infra_spec.get("daily_income", 0) * b.quantity
    
    # Province bonuses
    provinces = await db.execute(select(Province).where(Province.owner_id == country.id))
    province_bonus = sum(p.resource_bonus for p in provinces.scalars())
    
    # Research bonus
    economy_research = await db.execute(select(ResearchProject).where(
        ResearchProject.country_id == country.id, ResearchProject.field == "economy"
    ))
    research_bonus = 1.0
    for r in economy_research.scalars():
        research_bonus += r.level * 0.05
    
    daily_income = (base_income + building_income + infra_daily_income + province_bonus) * govt["income"] * research_bonus
    
    # Apply global event multipliers
    active_events = await db.execute(select(GlobalEvent).where(
        GlobalEvent.world_id == country.world_id, GlobalEvent.is_active == True
    ))
    income_mult = 1.0
    for ge in active_events.scalars():
        income_mult *= ge.effect_treasury_mult
    daily_income *= income_mult
    
    # Total offline income
    total_offline_income = int(daily_income * days_offline)
    
    # Apply income
    country.treasury += total_offline_income
    country.gdp = max(0, country.gdp + total_offline_income * 0.3)
    country.last_income_collected = now
    
    return {
        "ok": True,
        "days_offline": days_offline,
        "daily_income": int(daily_income),
        "total_collected": total_offline_income,
        "treasury_after": country.treasury,
    }


async def recruit_unit(db: AsyncSession, country: Country, unit_type: str, quantity: int):
    if unit_type not in UNIT_CATALOG:
        raise HTTPException(status_code=400, detail=f"Unknown unit type: {unit_type}")
    if quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be at least 1")
    spec = UNIT_CATALOG[unit_type]
    total_treasury = spec["cost_treasury"] * quantity
    total_manpower = spec["cost_manpower"] * quantity
    if country.treasury < total_treasury:
        raise HTTPException(status_code=400, detail="Insufficient treasury")
    if country.manpower < total_manpower:
        raise HTTPException(status_code=400, detail="Insufficient manpower")

    country.treasury -= total_treasury
    country.manpower -= total_manpower

    existing = await db.execute(select(Unit).where(Unit.country_id == country.id, Unit.unit_type == unit_type))
    unit = existing.scalar_one_or_none()
    if unit:
        unit.quantity += quantity
    else:
        unit = Unit(country_id=country.id, unit_type=unit_type, quantity=quantity)
        db.add(unit)

    await create_event(db, country.world_id, "recruit", f"{country.name} recruited {quantity} {unit_type}")


async def start_research(db: AsyncSession, country: Country, field: str):
    if field not in RESEARCH_FIELDS:
        raise HTTPException(status_code=400, detail=f"Unknown research field: {field}")
    active = await db.execute(select(ResearchProject).where(ResearchProject.country_id == country.id, ResearchProject.is_active == True))
    if active.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already researching something")

    existing = await db.execute(select(ResearchProject).where(ResearchProject.country_id == country.id, ResearchProject.field == field))
    project = existing.scalar_one_or_none()
    if project:
        project.is_active = True
    else:
        project = ResearchProject(country_id=country.id, field=field, is_active=True)
        db.add(project)

    await create_event(db, country.world_id, "research", f"{country.name} started researching {field}")


async def launch_attack(db: AsyncSession, attacker: Country, defender: Country, domain: str, target_province_id: int = None, current_turn: int = 0):
    """Launch a multi-domain attack on a specific province"""
    if defender.world_id != attacker.world_id:
        raise HTTPException(status_code=400, detail="Cannot attack countries in different worlds")
    if attacker.id == defender.id:
        raise HTTPException(status_code=400, detail="Cannot attack yourself")
    if current_turn > 0 and attacker.last_attack_turn > 0 and (current_turn - attacker.last_attack_turn) < 2:
        raise HTTPException(status_code=400, detail="Must wait 2 turns between attacks")
    if domain not in DOMAIN_MULTIPLIERS:
        raise HTTPException(status_code=400, detail=f"Invalid domain: {domain}")

    # Get target province
    if target_province_id:
        target_province = await db.get(Province, target_province_id)
        if not target_province or target_province.owner_id != defender.id:
            raise HTTPException(status_code=400, detail="Target province not owned by defender")
    else:
        # Default to first defender province
        result = await db.execute(
            select(Province).where(Province.owner_id == defender.id).limit(1)
        )
        target_province = result.scalar_one_or_none()
        if not target_province:
            raise HTTPException(status_code=400, detail="Defender has no provinces")

    # Calculate attacker power (equipment-based)
    attacker_power = await get_domain_power(db, attacker.id, domain, is_attack=True)
    if attacker_power == 0:
        raise HTTPException(status_code=400, detail=f"No equipment for {domain} attacks")

    # Calculate defender power (equipment + province defense)
    defender_power = await get_domain_power(db, defender.id, domain, is_attack=False)
    province_defense = target_province.defense_level * 50  # Province defense bonus
    defender_power += province_defense

    # Apply domain multipliers
    dm = DOMAIN_MULTIPLIERS[domain]
    attacker_strength = attacker_power * dm["attack"]
    defender_strength = defender_power * dm["defense"]

    # Random factor (0.85 - 1.15)
    noise = random.uniform(0.85, 1.15)
    attacker_final = attacker_strength * noise
    defender_final = defender_strength

    # Determine winner
    result_margin = attacker_final - defender_final
    winner = attacker if result_margin > 0 else defender
    loser = defender if winner == attacker else attacker

    # Calculate losses based on equipment
    attacker_loss_ratio = random.uniform(0.05, 0.12) if winner == attacker else random.uniform(0.15, 0.25)
    defender_loss_ratio = random.uniform(0.15, 0.25) if winner == attacker else random.uniform(0.05, 0.12)

    # Apply losses to attacker equipment
    attacker_losses = {}
    catalog = await get_equipment_catalog(db)
    attacker_equip = await db.execute(
        select(Building).where(Building.country_id == attacker.id, Building.kind.like("equip_%"))
    )
    for b in attacker_equip.scalars():
        equipment_id = b.kind.replace("equip_", "")
        spec = catalog.get(equipment_id)
        if spec and spec["category"] in DOMAIN_ATTACK_CATEGORIES.get(domain, []):
            loss = max(0, int(b.quantity * attacker_loss_ratio))
            if loss > 0:
                b.quantity = max(0, b.quantity - loss)
                attacker.military_power = max(0, attacker.military_power - spec["power"] * loss)
                attacker_losses[equipment_id] = loss

    # Apply losses to defender equipment
    defender_losses = {}
    defender_equip = await db.execute(
        select(Building).where(Building.country_id == defender.id, Building.kind.like("equip_%"))
    )
    for b in defender_equip.scalars():
        equipment_id = b.kind.replace("equip_", "")
        spec = catalog.get(equipment_id)
        if spec and spec["category"] in DOMAIN_DEFENSE_CATEGORIES.get(domain, []):
            loss = max(0, int(b.quantity * defender_loss_ratio))
            if loss > 0:
                b.quantity = max(0, b.quantity - loss)
                defender.military_power = max(0, defender.military_power - spec["power"] * loss)
                defender_losses[equipment_id] = loss

    # Province capture on attacker victory
    captured_province = None
    if winner == attacker:
        target_province.owner_id = attacker.id
        target_province.defense_level = max(1, target_province.defense_level - 1)
        captured_province = target_province.name

    # Update war status
    attacker.at_war = True
    defender.at_war = True
    attacker.last_attack_turn = current_turn

    # War exhaustion
    attacker.war_exhaustion = min(100, attacker.war_exhaustion + 3)
    defender.war_exhaustion = min(100, defender.war_exhaustion + 5)

    # Count remaining provinces
    att_prov_result = await db.execute(select(func.count()).select_from(Province).where(Province.owner_id == attacker.id))
    def_prov_result = await db.execute(select(func.count()).select_from(Province).where(Province.owner_id == defender.id))
    att_provinces = att_prov_result.scalar() or 0
    def_provinces = def_prov_result.scalar() or 0

    # Check if defender lost all provinces (total defeat)
    is_total_defeat = def_provinces == 0

    # Create combat log
    summary = (
        f"{domain.upper()} BATTLE: {attacker.name} vs {defender.name} at {target_province.name}\n"
        f"Attacker power: {attacker_power} (×{dm['attack']}) = {attacker_final:.0f}\n"
        f"Defender power: {defender_power} (×{dm['defense']}) = {defender_final:.0f}\n"
        f"Winner: {winner.name} (margin: {result_margin:+.0f})\n"
        f"Captured: {captured_province or 'None'}\n"
        f"Attacker losses: {attacker_losses}\n"
        f"Defender losses: {defender_losses}"
    )

    combat_log = CombatLog(
        world_id=attacker.world_id,
        attacker_id=attacker.id,
        defender_id=defender.id,
        winner_id=winner.id,
        origin_province_id=None,
        target_province_id=target_province.id,
        captured_province_id=target_province.id if captured_province else None,
        domain=domain,
        summary=summary,
        attacker_losses=attacker_losses,
        defender_losses=defender_losses,
    )
    db.add(combat_log)

    # Create event
    msg = f"{attacker.name} launched {domain} attack on {defender.name}'s {target_province.name}! "
    msg += f"{winner.name} won!"
    if captured_province:
        msg += f" Captured {captured_province}!"
    if is_total_defeat:
        msg += f" {defender.name} has lost all provinces - TOTAL DEFEAT!"
    await create_event(db, attacker.world_id, "war", msg)

    return {
        "ok": True,
        "winner_id": winner.id,
        "winner_name": winner.name,
        "domain": domain,
        "target_province": target_province.name,
        "captured_province": captured_province,
        "attacker_power": attacker_power,
        "defender_power": defender_power,
        "attacker_strength": attacker_final,
        "defender_strength": defender_final,
        "result_margin": result_margin,
        "attacker_losses": attacker_losses,
        "defender_losses": defender_losses,
        "attacker_provinces": att_provinces,
        "defender_provinces": def_provinces,
        "is_total_defeat": is_total_defeat,
    }


async def create_alliance(db: AsyncSession, country: Country, name: str, description: str):
    existing = await db.execute(select(AllianceMembership).where(AllianceMembership.country_id == country.id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already in an alliance")

    alliance = Alliance(world_id=country.world_id, name=name, founder_country_id=country.id, description=description)
    db.add(alliance)
    await db.flush()
    membership = AllianceMembership(alliance_id=alliance.id, country_id=country.id, role="leader")
    db.add(membership)
    await create_event(db, country.world_id, "alliance", f"{country.name} founded alliance '{name}'")
    return alliance


async def join_alliance(db: AsyncSession, country: Country, alliance: Alliance):
    existing = await db.execute(select(AllianceMembership).where(AllianceMembership.country_id == country.id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already in an alliance")
    membership = AllianceMembership(alliance_id=alliance.id, country_id=country.id, role="member")
    db.add(membership)
    await create_event(db, country.world_id, "alliance", f"{country.name} joined alliance '{alliance.name}'")


async def leave_alliance(db: AsyncSession, country: Country):
    membership_result = await db.execute(select(AllianceMembership).where(AllianceMembership.country_id == country.id))
    membership = membership_result.scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=400, detail="Not in any alliance")
    alliance = await db.get(Alliance, membership.alliance_id)
    alliance_name = alliance.name if alliance else "unknown"
    await db.delete(membership)
    await create_event(db, country.world_id, "alliance", f"{country.name} left alliance '{alliance_name}'")
    return {"ok": True}


async def disband_alliance(db: AsyncSession, country: Country):
    membership_result = await db.execute(select(AllianceMembership).where(AllianceMembership.country_id == country.id))
    membership = membership_result.scalar_one_or_none()
    if not membership or membership.role != "leader":
        raise HTTPException(status_code=400, detail="Only alliance leader can disband")
    alliance = await db.get(Alliance, membership.alliance_id)
    if not alliance:
        raise HTTPException(status_code=404, detail="Alliance not found")
    # Remove all members
    all_members = await db.execute(select(AllianceMembership).where(AllianceMembership.alliance_id == alliance.id))
    for m in all_members.scalars():
        await db.delete(m)
    # Remove messages
    msgs = await db.execute(select(AllianceMessage).where(AllianceMessage.alliance_id == alliance.id))
    for msg in msgs.scalars():
        await db.delete(msg)
    await db.delete(alliance)
    await create_event(db, country.world_id, "alliance", f"Alliance '{alliance.name}' was disbanded by {country.name}")
    return {"ok": True}


async def send_alliance_message(db: AsyncSession, country: Country, message: str):
    membership_result = await db.execute(select(AllianceMembership).where(AllianceMembership.country_id == country.id))
    membership = membership_result.scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=400, detail="Not in any alliance")
    msg = AllianceMessage(alliance_id=membership.alliance_id, country_id=country.id, message=message)
    db.add(msg)
    return msg


async def propose_relation(db: AsyncSession, source: Country, target_id: int, relation_type: str):
    if source.id == target_id:
        raise HTTPException(status_code=400, detail="Cannot create relation with yourself")
    target = await db.get(Country, target_id)
    if not target or target.world_id != source.world_id:
        raise HTTPException(status_code=404, detail="Target country not found in same world")

    valid_types = ("peace", "war", "alliance", "trade", "non_aggression")
    if relation_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid relation type. Valid: {', '.join(valid_types)}")

    existing = await db.execute(select(DiplomaticRelation).where(
        DiplomaticRelation.source_id == source.id, DiplomaticRelation.target_id == target_id
    ))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Relation already exists")

    relation = DiplomaticRelation(
        world_id=source.world_id, source_id=source.id, target_id=target_id,
        relation_type=relation_type, status="active"
    )
    db.add(relation)
    await create_event(db, source.world_id, "diplomacy",
        f"{source.name} proposed {relation_type} with {target.name}")
    return relation


async def respond_relation(db: AsyncSession, country: Country, relation_id: int, accept: bool):
    relation = await db.get(DiplomaticRelation, relation_id)
    if not relation:
        raise HTTPException(status_code=404, detail="Relation not found")
    if relation.target_id != country.id and relation.source_id != country.id:
        raise HTTPException(status_code=403, detail="Not your relation")

    if accept:
        relation.status = "active"
        if relation.relation_type == "war":
            source = await db.get(Country, relation.source_id)
            if source:
                source.at_war = True
                country.at_war = True
        await create_event(db, country.world_id, "diplomacy",
            f"{country.name} accepted {relation.relation_type}")
    else:
        await db.delete(relation)
        await create_event(db, country.world_id, "diplomacy",
            f"{country.name} rejected diplomatic proposal")

    return {"ok": True, "accepted": accept}


async def deploy_units(db: AsyncSession, country: Country, province_id: int, unit_type: str, quantity: int):
    unit_result = await db.execute(select(Unit).where(Unit.country_id == country.id, Unit.unit_type == unit_type))
    unit = unit_result.scalar_one_or_none()
    if not unit or unit.quantity < quantity:
        raise HTTPException(status_code=400, detail="Insufficient units")

    province = await db.get(Province, province_id)
    if not province or province.owner_id != country.id:
        raise HTTPException(status_code=400, detail="Province not owned")

    unit.quantity -= quantity
    pf_result = await db.execute(select(ProvinceForce).where(
        ProvinceForce.country_id == country.id, ProvinceForce.province_id == province_id, ProvinceForce.unit_type == unit_type
    ))
    pf = pf_result.scalar_one_or_none()
    if pf:
        pf.quantity += quantity
    else:
        db.add(ProvinceForce(country_id=country.id, province_id=province_id, unit_type=unit_type, quantity=quantity))


# ─── Province graph: strategic adjacency from canonical grid ───
# Provinces live on a deterministic grid (x=100+i*120). Edges link
# same-world provinces whose centers are within GRAPH_EDGE_MAX_DIST,
# excluding identical slots (distance 0 = different nations sharing one
# abstract grid slot, NOT real adjacency). Politics are enforced at
# movement time, not in topology: the graph is terrain, not permission.
GRAPH_EDGE_MAX_DIST = 260.0


def _province_center(p):
    return (p.x + (p.width or 80) / 2, p.y + (p.height or 60) / 2)


async def ensure_province_graph(db: AsyncSession, world_id: int) -> int:
    """Idempotently build adjacency edges for a world. Returns edges added."""
    from app.models.game import province_neighbors
    provinces = (await db.execute(
        select(Province).where(Province.world_id == world_id))).scalars().all()
    existing = {(r[0], r[1]) for r in (await db.execute(
        select(province_neighbors.c.from_id, province_neighbors.c.to_id))).all()}
    added = 0
    for i, a in enumerate(provinces):
        ax, ay = _province_center(a)
        for b in provinces[i + 1:]:
            bx, by = _province_center(b)
            dist = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
            if dist <= 0 or dist > GRAPH_EDGE_MAX_DIST:
                continue
            for f, t in ((a.id, b.id), (b.id, a.id)):
                if (f, t) not in existing:
                    await db.execute(province_neighbors.insert().values(from_id=f, to_id=t))
                    existing.add((f, t))
                    added += 1
    return added


async def find_province_path(db: AsyncSession, world_id: int, from_id: int,
                             to_id: int, passable=None):
    """BFS shortest path over the province graph. passable(province)->bool
    filters nodes (e.g. enemy-held provinces block supply columns).
    Returns [province ids] origin..destination, or None if unreachable."""
    from app.models.game import province_neighbors
    if from_id == to_id:
        return [from_id]
    rows = (await db.execute(select(Province).where(Province.world_id == world_id))).scalars().all()
    by_id = {p.id: p for p in rows}
    if from_id not in by_id or to_id not in by_id:
        return None
    adj = {p.id: set() for p in rows}
    for f, t in (await db.execute(
            select(province_neighbors.c.from_id, province_neighbors.c.to_id))).all():
        if f in adj and t in by_id:
            adj[f].add(t)
    from collections import deque
    prev = {from_id: None}
    queue = deque([from_id])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt in prev:
                continue
            node = by_id[nxt]
            if passable is not None and nxt != to_id and not passable(node):
                continue
            prev[nxt] = cur
            if nxt == to_id:
                path = [nxt]
                while prev[path[-1]] is not None:
                    path.append(prev[path[-1]])
                return path[::-1]
            queue.append(nxt)
    return None


async def create_movement(db: AsyncSession, country: Country, from_id: int, to_id: int, unit_type: str, quantity: int):
    from_p = await db.get(Province, from_id)
    to_p = await db.get(Province, to_id)
    if not from_p or not to_p or from_p.owner_id != country.id or to_p.owner_id != country.id:
        raise HTTPException(status_code=400, detail="Invalid provinces")
    if from_p.world_id != country.world_id or to_p.world_id != country.world_id:
        raise HTTPException(status_code=400, detail="Provinces are in another world")
    if from_id == to_id:
        raise HTTPException(status_code=400, detail="Army is already in this province")
    # Source garrison must hold the troops being ordered to march.
    pf = (await db.execute(select(ProvinceForce).where(
        ProvinceForce.country_id == country.id,
        ProvinceForce.province_id == from_id,
        ProvinceForce.unit_type == unit_type))).scalar_one_or_none()
    if not pf or (pf.quantity or 0) < quantity:
        raise HTTPException(status_code=400, detail="Not enough stationed forces to move")
    await ensure_province_graph(db, country.world_id)

    def traversable(p):
        # Own and neutral ground can be marched through; enemy-held blocks.
        return p.owner_id is None or p.owner_id == country.id

    path = await find_province_path(db, country.world_id, from_id, to_id, traversable)
    if not path:
        raise HTTPException(status_code=400, detail="No valid land route (enemy territory blocks the way)")

    movement = ArmyMovement(
        world_id=country.world_id, country_id=country.id,
        from_province_id=from_id, to_province_id=to_id,
        unit_type=unit_type, quantity=quantity,
        eta_turn=max(len(path) - 1, 0),
        status="arrived" if len(path) <= 1 else "in_transit",
        path=path,
    )
    db.add(movement)
    await db.flush()
    await db.refresh(movement)
    return movement


async def advance_world(db: AsyncSession, world: World):
    # Process army movements: one graph hop per turn along the stored route.
    movements = await db.execute(select(ArmyMovement).where(ArmyMovement.world_id == world.id, ArmyMovement.status == "in_transit"))
    for movement in movements.scalars():
        path = list(movement.path or [movement.from_province_id, movement.to_province_id])
        if len(path) < 2:
            movement.status = "arrived"
            movement.eta_turn = 0
            movement.path = path
            continue
        current, nxt = path[0], path[1]
        pf_from = await db.execute(select(ProvinceForce).where(
            ProvinceForce.country_id == movement.country_id,
            ProvinceForce.province_id == current,
            ProvinceForce.unit_type == movement.unit_type
        ))
        pf = pf_from.scalar_one_or_none()
        if pf:
            # Cap arrived quantity at available amount
            arrived = min(movement.quantity, pf.quantity)
            pf.quantity = max(0, pf.quantity - movement.quantity)
        else:
            arrived = 0

        pf_to = await db.execute(select(ProvinceForce).where(
            ProvinceForce.country_id == movement.country_id,
            ProvinceForce.province_id == nxt,
            ProvinceForce.unit_type == movement.unit_type
        ))
        pf_dest = pf_to.scalar_one_or_none()
        if pf_dest:
            pf_dest.quantity += arrived
        elif arrived > 0:
            db.add(ProvinceForce(
                country_id=movement.country_id, province_id=nxt,
                unit_type=movement.unit_type, quantity=arrived
            ))
        movement.from_province_id = nxt
        movement.path = path[1:]
        movement.eta_turn = max(len(path) - 2, 0)
        if len(movement.path) <= 1:
            movement.status = "arrived"

    # Process global events
    await process_global_events(db, world, world.turn)

    # Recalculate all countries
    countries = await db.execute(select(Country).where(Country.world_id == world.id))
    for country in countries.scalars():
        await apply_global_events_to_country(db, country)
        await recalculate_country(db, country)
        await process_unrest(db, country)

    world.turn += 1
    await create_event(db, world.id, "system", f"Turn {world.turn} has begun")

    # Check victory
    victory = await check_victory(db, world)
    return victory


async def recalculate_country(db: AsyncSession, country: Country):
    govt = GOVERNMENT_MODIFIERS.get(country.government_type, GOVERNMENT_MODIFIERS["republic"])

    # Base income (tax has small effect)
    # At 5% tax: 0.8x, at 40% tax: 1.2x
    tax_income_mult = 0.8 + (country.tax_rate / 40) * 0.4
    base_income = 200 * tax_income_mult

    # Building income
    buildings = await db.execute(select(Building).where(Building.country_id == country.id))
    building_income = 0
    infra_daily_income = 0
    for b in buildings.scalars():
        spec = BUILDING_CATALOG.get(b.kind, {})
        building_income += spec.get("income", 0) * b.quantity
        # Infrastructure daily income
        infra_spec = INFRA_CATALOG.get(b.kind, {})
        infra_daily_income += infra_spec.get("daily_income", 0) * b.quantity

    # Province bonuses
    provinces = await db.execute(select(Province).where(Province.owner_id == country.id))
    province_bonus = sum(p.resource_bonus for p in provinces.scalars())

    # Research bonus
    economy_research = await db.execute(select(ResearchProject).where(
        ResearchProject.country_id == country.id, ResearchProject.field == "economy"
    ))
    research_bonus = 1.0
    for r in economy_research.scalars():
        research_bonus += r.level * 0.05

    total_income = (base_income + building_income + infra_daily_income + province_bonus) * govt["income"] * research_bonus

    # Apply global event multipliers to income
    active_events = await db.execute(select(GlobalEvent).where(
        GlobalEvent.world_id == country.world_id, GlobalEvent.is_active == True
    ))
    income_mult = 1.0
    gdp_mult = 1.0
    research_mult = 1.0
    for ge in active_events.scalars():
        income_mult *= ge.effect_treasury_mult
        gdp_mult *= ge.effect_gdp_mult
        research_mult *= ge.effect_research_mult

    total_income *= income_mult
    country.treasury += total_income
    country.gdp = max(0, country.gdp + total_income * 0.3 * gdp_mult)

    # Army upkeep + equipment power
    units = await db.execute(select(Unit).where(Unit.country_id == country.id))
    total_upkeep = 0
    total_power = 0
    for u in units.scalars():
        spec = UNIT_CATALOG.get(u.unit_type, {})
        total_upkeep += spec.get("upkeep_treasury", 0) * u.quantity
        total_power += spec.get("power", 10) * u.quantity

    # Add equipment power
    eq_catalog = await get_equipment_catalog(db)
    equipment = await db.execute(
        select(Building).where(Building.country_id == country.id, Building.kind.like("equip_%"))
    )
    for b in equipment.scalars():
        equipment_id = b.kind.replace("equip_", "")
        spec = eq_catalog.get(equipment_id)
        if spec:
            total_power += spec["power"] * b.quantity

    country.treasury -= total_upkeep
    country.military_power = total_power

    # Tax rate effect on approval (big effect)
    # Low tax (5%) = +3 approval, High tax (40%) = -10 approval
    tax_approval_effect = 3 - ((country.tax_rate - 5) / 35) * 13
    country.public_approval = max(0, min(100, country.public_approval + tax_approval_effect))

    # Population growth based on approval
    growth_rate = 0.001 * (country.public_approval / 100)
    country.population = int(country.population * (1 + growth_rate))

    # Check if country still has active wars
    active_wars = await db.execute(
        select(DiplomaticRelation).where(
            DiplomaticRelation.relation_type == "war",
            DiplomaticRelation.status == "active",
            (DiplomaticRelation.source_id == country.id) | (DiplomaticRelation.target_id == country.id)
        )
    )
    has_active_war = active_wars.scalar_one_or_none() is not None
    country.at_war = has_active_war

    # War exhaustion decay
    if country.at_war:
        country.war_exhaustion = min(100, country.war_exhaustion + 2)
    else:
        country.war_exhaustion = max(0, country.war_exhaustion - 1)

    # Research progress
    active_research = await db.execute(select(ResearchProject).where(
        ResearchProject.country_id == country.id, ResearchProject.is_active == True
    ))
    for r in active_research.scalars():
        r.progress += (10 + (country.technology_level * 2)) * research_mult
        if r.progress >= r.required_points:
            r.level += 1
            r.progress = 0
            r.required_points *= 1.35
            r.is_active = False
            country.technology_level += 1
            country.influence += 5


# ══════════════════════════════════════════════════════════════════════════════
# UNREST SYSTEM
# ══════════════════════════════════════════════════════════════════════════════

UNREST_THRESHOLDS = {
    "revolution": {"approval_max": 20, "chance": 0.20, "severity": 8, "turns": 5,
                   "cost_mult": 3.0, "effect_treasury": -0.20, "effect_approval": -20, "effect_gdp": -0.15},
    "riot":       {"approval_max": 35, "chance": 0.15, "severity": 6, "turns": 4,
                   "cost_mult": 2.0, "effect_treasury": -0.10, "effect_approval": -12, "effect_gdp": -0.08},
    "strike":     {"approval_max": 50, "chance": 0.10, "severity": 4, "turns": 3,
                   "cost_mult": 1.5, "effect_treasury": -0.05, "effect_approval": -8, "effect_gdp": -0.05},
    "protest":    {"approval_max": 65, "chance": 0.05, "severity": 2, "turns": 2,
                   "cost_mult": 1.0, "effect_treasury": -0.02, "effect_approval": -3, "effect_gdp": -0.02},
}


async def process_unrest(db: AsyncSession, country: Country):
    # Decay existing unrest
    existing = await db.execute(select(CivilUnrest).where(
        CivilUnrest.country_id == country.id, CivilUnrest.is_active == True
    ))
    for unrest in existing.scalars():
        unrest.turns_remaining -= 1
        if unrest.turns_remaining <= 0:
            unrest.is_active = False
        else:
            # Apply ongoing effects
            country.treasury = max(0, country.treasury + unrest.effect_treasury)
            country.public_approval = max(0, min(100, country.public_approval + unrest.effect_approval))
            country.gdp = max(0, country.gdp + unrest.effect_gdp)

    # Check for new unrest based on approval (max one new event per turn)
    active_count_result = await db.execute(
        select(func.count()).select_from(CivilUnrest).where(
            CivilUnrest.country_id == country.id, CivilUnrest.is_active == True
        )
    )
    active_count = active_count_result.scalar() or 0
    if active_count >= 2:
        return  # Max 2 concurrent unrest events

    for event_type in ["revolution", "riot", "strike", "protest"]:
        threshold = UNREST_THRESHOLDS[event_type]
        if country.public_approval < threshold["approval_max"]:
            if random.random() < threshold["chance"]:
                severity = threshold["severity"]
                suppression_cost = country.treasury * threshold["cost_mult"] * 0.1
                unrest = CivilUnrest(
                    country_id=country.id,
                    event_type=event_type,
                    severity=severity,
                    turns_remaining=threshold["turns"],
                    suppression_cost=round(suppression_cost, 2),
                    effect_treasury=round(country.treasury * threshold["effect_treasury"], 2),
                    effect_approval=threshold["effect_approval"],
                    effect_gdp=round(country.gdp * threshold["effect_gdp"], 2),
                    is_active=True,
                )
                db.add(unrest)
                await create_event(db, country.world_id, "unrest",
                    f"{country.name} suffers from {event_type}! Severity: {severity}/10")

                # Revolution changes government type
                if event_type == "revolution":
                    govts = ["republic", "monarchy", "dictatorship", "theocracy"]
                    country.government_type = random.choice([g for g in govts if g != country.government_type])
                    await create_event(db, country.world_id, "unrest",
                        f"Revolution in {country.name}! Government changed to {country.government_type}")
                break  # Only one unrest event per turn


async def suppress_unrest(db: AsyncSession, country: Country, unrest_id: int):
    unrest = await db.get(CivilUnrest, unrest_id)
    if not unrest or unrest.country_id != country.id or not unrest.is_active:
        raise HTTPException(status_code=404, detail="Active unrest not found")
    if country.treasury < unrest.suppression_cost:
        raise HTTPException(status_code=400, detail=f"Insufficient treasury. Need ${unrest.suppression_cost:.0f}")

    country.treasury -= unrest.suppression_cost
    unrest.is_active = False
    country.public_approval = min(100, country.public_approval + 5)
    await create_event(db, country.world_id, "system",
        f"{country.name} suppressed {unrest.event_type} for ${unrest.suppression_cost:.0f}")
    return {"ok": True, "cost": unrest.suppression_cost}


# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL EVENTS SYSTEM
# ══════════════════════════════════════════════════════════════════════════════

GLOBAL_EVENT_CATALOG = [
    {
        "event_type": "economic_crisis",
        "name_en": "Economic Crisis", "name_fa": "بحران اقتصادی",
        "desc_en": "Global market crash reduces trade income",
        "desc_fa": "سقوط بازار جهانی درآمد تجارت را کاهش می‌دهد",
        "effect_type": "negative",
        "effect_treasury_mult": 0.7, "effect_gdp_mult": 0.8,
        "duration": 3, "weight": 10,
    },
    {
        "event_type": "pandemic",
        "name_en": "Pandemic", "name_fa": "همه‌گیری بیماری",
        "desc_en": "Disease outbreak reduces manpower and approval",
        "desc_fa": "شیوع بیماری نیروی انسانی و محبوبیت را کاهش می‌دهد",
        "effect_type": "negative",
        "effect_manpower_mult": 0.8, "effect_approval_mult": -10,
        "duration": 4, "weight": 8,
    },
    {
        "event_type": "earthquake",
        "name_en": "Earthquake", "name_fa": "زلزله",
        "desc_en": "Natural disaster damages infrastructure",
        "desc_fa": "بلای طبیعی زیرساخت‌ها را تخریب می‌کند",
        "effect_type": "negative",
        "effect_treasury_mult": 0.85, "duration": 2, "weight": 6,
    },
    {
        "event_type": "tech_leap",
        "name_en": "Technology Breakthrough", "name_fa": "جهش فناوری",
        "desc_en": "Scientific breakthrough accelerates research",
        "desc_fa": "پیشرفت علمی تحقیقات را تسریع می‌کند",
        "effect_type": "positive",
        "effect_research_mult": 2.0, "bonus_tech_level": 1,
        "duration": 3, "weight": 5,
    },
    {
        "event_type": "trade_boom",
        "name_en": "Trade Boom", "name_fa": "رونق تجاری",
        "desc_en": "Global trade surge increases income",
        "desc_fa": "افزایش تجارت جهانی درآمد را افزایش می‌دهد",
        "effect_type": "positive",
        "effect_treasury_mult": 1.5, "effect_gdp_mult": 1.3,
        "duration": 3, "weight": 8,
    },
    {
        "event_type": "golden_age",
        "name_en": "Golden Age", "name_fa": "عصر طلایی",
        "desc_en": "Era of prosperity and cultural flourishing",
        "desc_fa": "دوره شکوفایی و رونق فرهنگی",
        "effect_type": "positive",
        "effect_treasury_mult": 1.2, "effect_gdp_mult": 1.2, "effect_approval_mult": 15,
        "duration": 4, "weight": 3,
    },
]


async def process_global_events(db: AsyncSession, world: World, current_turn: int):
    # Decay existing global events
    active = await db.execute(select(GlobalEvent).where(
        GlobalEvent.world_id == world.id, GlobalEvent.is_active == True
    ))
    for ge in active.scalars():
        ge.turns_remaining -= 1
        if ge.turns_remaining <= 0:
            ge.is_active = False

    # 15% chance of new event each turn
    if random.random() > 0.15:
        return None

    # Check for existing active event of the same type
    existing_types = await db.execute(
        select(GlobalEvent.event_type).where(
            GlobalEvent.world_id == world.id,
            GlobalEvent.is_active == True
        )
    )
    active_types = set(existing_types.scalars())

    # Weighted random selection (exclude already active event types)
    available_events = [e for e in GLOBAL_EVENT_CATALOG if e["event_type"] not in active_types]
    if not available_events:
        return None

    total_weight = sum(e["weight"] for e in available_events)
    roll = random.uniform(0, total_weight)
    cumulative = 0
    chosen = available_events[0]
    for event in available_events:
        cumulative += event["weight"]
        if roll <= cumulative:
            chosen = event
            break

    ge = GlobalEvent(
        world_id=world.id,
        event_type=chosen["event_type"],
        name_en=chosen["name_en"], name_fa=chosen["name_fa"],
        description_en=chosen.get("desc_en", ""), description_fa=chosen.get("desc_fa", ""),
        effect_type=chosen["effect_type"],
        effect_treasury_mult=chosen.get("effect_treasury_mult", 1.0),
        effect_approval_mult=chosen.get("effect_approval_mult", 0),
        effect_gdp_mult=chosen.get("effect_gdp_mult", 1.0),
        effect_research_mult=chosen.get("effect_research_mult", 1.0),
        effect_manpower_mult=chosen.get("effect_manpower_mult", 1.0),
        bonus_tech_level=chosen.get("bonus_tech_level", 0),
        duration_turns=chosen["duration"],
        turns_remaining=chosen["duration"],
        is_active=True,
    )
    db.add(ge)
    await create_event(db, world.id, "global_event",
        f"Global Event: {chosen['name_en']} / {chosen['name_fa']}",
        {"event_type": chosen["event_type"], "effect_type": chosen["effect_type"]})

    return ge


async def apply_global_events_to_country(db: AsyncSession, country: Country):
    active = await db.execute(select(GlobalEvent).where(
        GlobalEvent.world_id == country.world_id, GlobalEvent.is_active == True
    ))
    for ge in active.scalars():
        # Apply one-time bonuses only on the first turn of the event
        if ge.turns_remaining == ge.duration_turns:
            if ge.bonus_tech_level > 0:
                country.technology_level += ge.bonus_tech_level
            country.public_approval = max(0, min(100,
                country.public_approval + getattr(ge, 'effect_approval_mult', 0)))


# ══════════════════════════════════════════════════════════════════════════════
# VICTORY CONDITIONS
# ══════════════════════════════════════════════════════════════════════════════

VICTORY_TYPES = {
    "military": {
        "name_en": "Military Supremacy", "name_fa": "برتری نظامی",
        "desc_en": "Highest military power in the world",
        "desc_fa": "بالاترین قدرت نظامی در جهان",
        "metric": "military_power",
    },
    "economic": {
        "name_en": "Economic Dominance", "name_fa": "سلطه اقتصادی",
        "desc_en": "Highest GDP in the world",
        "desc_fa": "بالاترین تولید ناخالص در جهان",
        "metric": "gdp",
    },
    "alliance": {
        "name_en": "Political Alliance", "name_fa": "اتحاد سیاسی",
        "desc_en": "Largest alliance by member count",
        "desc_fa": "بزرگ‌ترین ائتلاف بر اساس تعداد اعضا",
        "metric": "alliance_members",
    },
    "technology": {
        "name_en": "Technological Supremacy", "name_fa": "برتری فناوری",
        "desc_en": "Highest technology level",
        "desc_fa": "بالاترین سطح فناوری",
        "metric": "technology_level",
    },
    "influence": {
        "name_en": "Global Influence", "name_fa": "نفوذ جهانی",
        "desc_en": "Highest influence score",
        "desc_fa": "بالاترین امتیاز نفوذ",
        "metric": "influence",
    },
}


async def check_victory(db: AsyncSession, world: World):
    config_result = await db.execute(select(VictoryConfig).where(VictoryConfig.world_id == world.id))
    config = config_result.scalar_one_or_none()
    if not config or not config.is_active or config.winner_country_id:
        return None

    countries = await db.execute(select(Country).where(Country.world_id == world.id))
    country_list = list(countries.scalars())
    if not country_list:
        return None

    # Check max turns
    if world.turn >= config.max_turns:
        best = max(country_list, key=lambda c: c.military_power + c.gdp * 0.01 + c.influence + c.technology_level * 50)
        config.winner_country_id = best.id
        config.winner_type = "timeout"
        await create_event(db, world.id, "victory",
            f"Game Over! {best.name} wins by timeout after {world.turn} turns!")
        return {"winner_id": best.id, "winner_name": best.name, "type": "timeout"}

    # Check each victory type
    checks = [
        ("military", config.military_threshold, lambda c: c.military_power),
        ("economic", config.economic_threshold, lambda c: c.gdp),
        ("tech", config.tech_threshold, lambda c: c.technology_level),
        ("influence", config.influence_threshold, lambda c: c.influence),
    ]

    for vtype, threshold, getter in checks:
        for country in country_list:
            if getter(country) >= threshold:
                config.winner_country_id = country.id
                config.winner_type = vtype
                vinfo = VICTORY_TYPES.get(vtype, VICTORY_TYPES["military"])
                await create_event(db, world.id, "victory",
                    f"{country.name} achieved {vinfo['name_en']} victory!")
                return {"winner_id": country.id, "winner_name": country.name, "type": vtype}

    # Check alliance victory (scoped to current world)
    world_alliances = await db.execute(select(Alliance.id).where(Alliance.world_id == world.id))
    world_alliance_ids = list(world_alliances.scalars())
    if world_alliance_ids:
        alliance_result = await db.execute(
            select(AllianceMembership).where(AllianceMembership.alliance_id.in_(world_alliance_ids))
        )
        member_counts = {}
        for m in alliance_result.scalars():
            member_counts[m.alliance_id] = member_counts.get(m.alliance_id, 0) + 1

        for alliance_id, count in member_counts.items():
            if count >= config.alliance_threshold:
                alliance = await db.get(Alliance, alliance_id)
                if alliance:
                    config.winner_country_id = alliance.founder_country_id
                    config.winner_type = "alliance"
                    await create_event(db, world.id, "victory",
                        f"Alliance '{alliance.name}' achieved Political Alliance victory!")
                    return {"winner_id": alliance.founder_country_id, "winner_name": alliance.name, "type": "alliance"}

    return None
