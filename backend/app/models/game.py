"""Game models - World, Country, Province and more."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from app.core.database import Base


class World(Base):
    __tablename__ = "worlds"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    era = Column(String(20), default="modern")  # ww1/ww2/cold_war/modern
    turn = Column(Integer, default=0)
    speed = Column(Integer, default=1)
    is_private = Column(Boolean, default=False)
    # Historical / scenario configuration
    description = Column(Text, default="")
    start_year = Column(Integer, nullable=True)
    end_year = Column(Integer, nullable=True)
    major_powers = Column(JSON, nullable=True)  # list of country ids flagged as major powers
    theme = Column(JSON, nullable=True)  # {primary, accent, background} for UI differentiation
    # Game schedule (Iran time)
    game_start_hour = Column(Integer, default=8)   # hour game starts (0-23)
    game_end_hour = Column(Integer, default=23)     # hour game ends (0-23)
    hours_per_day = Column(Integer, default=8)      # how many hours per day
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    countries = relationship("Country", back_populates="world", cascade="all, delete-orphan")
    provinces = relationship("Province", back_populates="world", cascade="all, delete-orphan")
    events = relationship("LiveEvent", back_populates="world", cascade="all, delete-orphan")
    alliances = relationship("Alliance", cascade="all, delete-orphan")
    combat_logs = relationship("CombatLog", cascade="all, delete-orphan")
    army_movements = relationship("ArmyMovement", cascade="all, delete-orphan")
    diplomatic_relations = relationship("DiplomaticRelation", cascade="all, delete-orphan")
    global_events = relationship("GlobalEvent", cascade="all, delete-orphan")
    victory_configs = relationship("VictoryConfig", cascade="all, delete-orphan")
    market_offers = relationship("MarketOffer", cascade="all, delete-orphan")


class Country(Base):
    __tablename__ = "countries"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(100), nullable=False)
    code = Column(String(10), nullable=True)
    flag = Column(String(10), nullable=True)
    capital = Column(String(100), nullable=True)
    leader_name = Column(String(100), nullable=True)
    government_type = Column(String(20), default="republic")
    stability = Column(Float, default=75.0)
    meta = Column(JSON, nullable=True)  # resources, starting alliances, historical status, starting position
    population = Column(Integer, default=1000000)
    treasury = Column(Float, default=1000000000.0)
    manpower = Column(Integer, default=1000000000)
    gdp = Column(Float, default=50000.0)
    technology_level = Column(Integer, default=1)
    public_approval = Column(Float, default=75.0)
    military_power = Column(Integer, default=0)
    influence = Column(Integer, default=50)
    tax_rate = Column(Float, default=10.0)
    at_war = Column(Boolean, default=False)
    war_exhaustion = Column(Float, default=0.0)
    last_attack_turn = Column(Integer, default=0)
    last_income_collected = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    world = relationship("World", back_populates="countries")
    buildings = relationship("Building", back_populates="country", cascade="all, delete-orphan")
    units = relationship("Unit", back_populates="country", cascade="all, delete-orphan")
    province_forces = relationship("ProvinceForce", back_populates="country", cascade="all, delete-orphan")
    research_projects = relationship("ResearchProject", back_populates="country", cascade="all, delete-orphan")
    official_statements = relationship("OfficialStatement", back_populates="country", cascade="all, delete-orphan")
    civil_unrest = relationship("CivilUnrest", cascade="all, delete-orphan")


class Province(Base):
    __tablename__ = "provinces"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    owner_id = Column(Integer, ForeignKey("countries.id"), nullable=True)
    name = Column(String(100), nullable=False)
    x = Column(Integer, default=0)
    y = Column(Integer, default=0)
    width = Column(Integer, default=80)
    height = Column(Integer, default=60)
    defense_level = Column(Integer, default=1)
    resource_bonus = Column(Float, default=0.0)
    # Battlefield terrain: plains | mountain | desert | forest | urban | coastal | island.
    # Battles fought over this province derive terrain (and its combat effects) from here.
    terrain = Column(String(20), default="plains")

    world = relationship("World", back_populates="provinces")
    forces = relationship("ProvinceForce", back_populates="province", cascade="all, delete-orphan")


# Association table for province neighbors
from sqlalchemy import Table
province_neighbors = Table(
    "province_neighbors",
    Base.metadata,
    Column("from_id", Integer, ForeignKey("provinces.id"), primary_key=True),
    Column("to_id", Integer, ForeignKey("provinces.id"), primary_key=True),
)

Province.neighbors = relationship(
    "Province", secondary=province_neighbors,
    primaryjoin=Province.id == province_neighbors.c.from_id,
    secondaryjoin=Province.id == province_neighbors.c.to_id,
    back_populates="adjacent",
    foreign_keys=[province_neighbors.c.from_id, province_neighbors.c.to_id]
)

Province.adjacent = relationship(
    "Province", secondary=province_neighbors,
    primaryjoin=Province.id == province_neighbors.c.to_id,
    secondaryjoin=Province.id == province_neighbors.c.from_id,
    back_populates="neighbors",
    foreign_keys=[province_neighbors.c.to_id, province_neighbors.c.from_id]
)


class Building(Base):
    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    kind = Column(String(50), nullable=False)  # factory/power_plant/refinery/barracks/research_center/port/airport + equip_* + infra types
    quantity = Column(Integer, default=1)

    country = relationship("Country", back_populates="buildings")


class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    unit_type = Column(String(20), nullable=False)  # infantry/armor/artillery/fighter/naval
    quantity = Column(Integer, default=0)

    country = relationship("Country", back_populates="units")


class ProvinceForce(Base):
    __tablename__ = "province_forces"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    province_id = Column(Integer, ForeignKey("provinces.id"), nullable=False)
    unit_type = Column(String(20), nullable=False)
    quantity = Column(Integer, default=0)

    country = relationship("Country", back_populates="province_forces")
    province = relationship("Province", back_populates="forces")


class DiplomaticRelation(Base):
    __tablename__ = "diplomatic_relations"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    source_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    target_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    relation_type = Column(String(20), default="neutral")
    status = Column(String(20), default="active")
    trust_score = Column(Float, default=0.0)

    source = relationship("Country", foreign_keys=[source_id])
    target = relationship("Country", foreign_keys=[target_id])


class Alliance(Base):
    __tablename__ = "alliances"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    name = Column(String(100), nullable=False)
    founder_country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    description = Column(Text, default="")

    founder = relationship("Country", foreign_keys=[founder_country_id])
    memberships = relationship("AllianceMembership", back_populates="alliance", cascade="all, delete-orphan")
    messages = relationship("AllianceMessage", back_populates="alliance", cascade="all, delete-orphan")


class AllianceMembership(Base):
    __tablename__ = "alliance_memberships"

    id = Column(Integer, primary_key=True, index=True)
    alliance_id = Column(Integer, ForeignKey("alliances.id"), nullable=False)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    role = Column(String(20), default="member")

    alliance = relationship("Alliance", back_populates="memberships")
    country = relationship("Country")


class AllianceMessage(Base):
    __tablename__ = "alliance_messages"

    id = Column(Integer, primary_key=True, index=True)
    alliance_id = Column(Integer, ForeignKey("alliances.id"), nullable=False)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    alliance = relationship("Alliance", back_populates="messages")
    country = relationship("Country")


class OfficialStatement(Base):
    __tablename__ = "official_statements"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    is_public = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    country = relationship("Country", back_populates="official_statements")


class ResearchProject(Base):
    __tablename__ = "research_projects"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    field = Column(String(20), nullable=False)  # military/economy/energy/medicine/communications/industry
    level = Column(Integer, default=1)
    progress = Column(Float, default=0.0)
    required_points = Column(Float, default=100.0)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    country = relationship("Country", back_populates="research_projects")


class LiveEvent(Base):
    __tablename__ = "live_events"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    category = Column(String(20), default="info")
    message = Column(Text, nullable=False)
    payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    world = relationship("World", back_populates="events")


class CombatLog(Base):
    __tablename__ = "combat_logs"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    attacker_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    defender_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    winner_id = Column(Integer, ForeignKey("countries.id"), nullable=True)
    origin_province_id = Column(Integer, ForeignKey("provinces.id"), nullable=True)
    target_province_id = Column(Integer, ForeignKey("provinces.id"), nullable=True)
    captured_province_id = Column(Integer, ForeignKey("provinces.id"), nullable=True)
    domain = Column(String(10), default="land")  # land/air/sea
    summary = Column(Text, nullable=True)
    attacker_losses = Column(JSON, nullable=True)
    defender_losses = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    attacker = relationship("Country", foreign_keys=[attacker_id])
    defender = relationship("Country", foreign_keys=[defender_id])
    winner = relationship("Country", foreign_keys=[winner_id])


class ArmyMovement(Base):
    __tablename__ = "army_movements"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    from_province_id = Column(Integer, ForeignKey("provinces.id"), nullable=False)
    to_province_id = Column(Integer, ForeignKey("provinces.id"), nullable=False)
    unit_type = Column(String(20), nullable=False)
    quantity = Column(Integer, nullable=False)
    eta_turn = Column(Integer, nullable=False)
    status = Column(String(20), default="in_transit")
    # Ordered province-id route from origin to destination (multi-hop).
    # One hop is traversed per world turn; eta_turn = remaining hops.
    path = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    from_province = relationship("Province", foreign_keys=[from_province_id])
    to_province = relationship("Province", foreign_keys=[to_province_id])
    country = relationship("Country")


class CivilUnrest(Base):
    __tablename__ = "civil_unrest"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    event_type = Column(String(20), nullable=False)  # protest/strike/riot/revolution
    severity = Column(Integer, default=1)  # 1-10
    turns_remaining = Column(Integer, default=3)
    suppression_cost = Column(Float, default=0.0)
    effect_treasury = Column(Float, default=0.0)
    effect_approval = Column(Float, default=0.0)
    effect_manpower = Column(Integer, default=0)
    effect_gdp = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    country = relationship("Country", overlaps="civil_unrest")


class GlobalEvent(Base):
    __tablename__ = "global_events"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    event_type = Column(String(30), nullable=False)
    name_en = Column(String(100), nullable=False)
    name_fa = Column(String(100), nullable=False)
    description_en = Column(Text, nullable=True)
    description_fa = Column(Text, nullable=True)
    effect_type = Column(String(10), default="neutral")  # positive/negative/neutral
    effect_treasury_mult = Column(Float, default=1.0)
    effect_approval_mult = Column(Float, default=0.0)
    effect_gdp_mult = Column(Float, default=1.0)
    effect_military_mult = Column(Float, default=1.0)
    effect_research_mult = Column(Float, default=1.0)
    effect_manpower_mult = Column(Float, default=1.0)
    bonus_tech_level = Column(Integer, default=0)
    affected_countries = Column(JSON, nullable=True)
    duration_turns = Column(Integer, default=1)
    turns_remaining = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    world = relationship("World", overlaps="global_events")


class MarketOffer(Base):
    __tablename__ = "market_offers"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    seller_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    resource_type = Column(String(20), default="energy")  # energy/steel/oil
    quantity = Column(Integer, default=0)
    quantity_available = Column(Integer, default=0)
    price_per_unit = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    world = relationship("World", overlaps="market_offers")
    seller = relationship("Country")


class VictoryConfig(Base):
    __tablename__ = "victory_configs"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    military_threshold = Column(Float, default=500.0)
    economic_threshold = Column(Float, default=100000.0)
    alliance_threshold = Column(Integer, default=5)
    tech_threshold = Column(Integer, default=10)
    influence_threshold = Column(Integer, default=500)
    max_turns = Column(Integer, default=200)
    is_active = Column(Boolean, default=True)
    winner_country_id = Column(Integer, ForeignKey("countries.id"), nullable=True)
    winner_type = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    world = relationship("World", overlaps="victory_configs")
    winner = relationship("Country", foreign_keys=[winner_country_id])


class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    name_fa = Column(String(120), default="")
    category = Column(String(40), default="infantry")
    price = Column(Float, default=0.0)
    power = Column(Float, default=0.0)
    defense = Column(Float, default=0.0)
    speed = Column(Float, default=0.0)
    range_km = Column(Float, default=0.0)
    quantity_per_purchase = Column(Integer, default=1)
    energy_cost = Column(Float, default=0.0)
    manpower_cost = Column(Float, default=0.0)
    description = Column(Text, default="")
    description_fa = Column(Text, default="")
    era = Column(String(20), default="modern")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


# ─────────────────────────────────────────────────────────────
# Commanders
# ─────────────────────────────────────────────────────────────
class Commander(Base):
    __tablename__ = "commanders"

    id = Column(Integer, primary_key=True, index=True)
    country_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    name = Column(String(100), nullable=False)
    level = Column(Integer, default=1)
    specialization = Column(String(20), default="ground")  # ground | air | naval
    experience = Column(Integer, default=0)
    assigned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    country = relationship("Country")

    @property
    def capacity(self):
        """How many units this commander can lead."""
        return self.level * 10

    @property
    def attack_bonus(self):
        return 1 + 0.04 * self.level

    @property
    def defense_bonus(self):
        return 1 + 0.03 * self.level

    @property
    def morale_bonus(self):
        return 1 + 0.02 * self.level


# ─────────────────────────────────────────────────────────────
# Battles (full battle state persisted as JSON for simplicity)
# ─────────────────────────────────────────────────────────────
class Battle(Base):
    __tablename__ = "battles"

    id = Column(Integer, primary_key=True, index=True)
    world_id = Column(Integer, ForeignKey("worlds.id"), nullable=False)
    attacker_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    defender_id = Column(Integer, ForeignKey("countries.id"), nullable=False)
    # Battlefield + war linkage. province_id is the contested territory
    # (terrain is derived from it); relation_id is the DiplomaticRelation war row.
    province_id = Column(Integer, ForeignKey("provinces.id"), nullable=True)
    relation_id = Column(Integer, ForeignKey("diplomatic_relations.id"), nullable=True)
    status = Column(String(20), default="deployment")  # deployment | active | resolved | cancelled
    phase = Column(String(30), default="deployment")
    tick = Column(Integer, default=0)
    max_ticks = Column(Integer, default=12)
    # Determinism context: derived from the battle id; the engine itself is
    # RNG-free, so identical state always yields identical results.
    seed = Column(Integer, nullable=True)
    terrain = Column(String(20), default="plains")
    deployment = Column(JSON, default=dict)   # {attacker:{}, defender:{}}
    fronts = Column(JSON, default=dict)        # per-domain combat state
    events = Column(JSON, default=list)       # battle log feed
    # War logistics pools per side: {attacker:{supply,fuel,ammo,consumed:{...}}, defender:{...}}.
    # Funded by treasury at creation/deployment, drained every tick.
    logistics = Column(JSON, default=dict)
    orders = Column(JSON, default=list)       # tactic/order history
    result = Column(JSON, nullable=True)
    winner_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    ended_at = Column(DateTime, nullable=True)

    attacker = relationship("Country", foreign_keys=[attacker_id])
    defender = relationship("Country", foreign_keys=[defender_id])
