"""Pydantic schemas for API request/response validation."""
import re
from datetime import datetime
from typing import Optional, Generic, TypeVar, Any
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict

T = TypeVar("T")


# ─── Auth ───
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    display_name: Optional[str] = Field(None, max_length=100)
    language: str = "en"

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if v != info.data.get("password"):
            raise ValueError("Passwords do not match")
        return v


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access: str
    refresh: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    display_name: Optional[str] = None
    is_superuser: bool = False
    language: str = "en"
    created_at: datetime


class UserProfileUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=100)
    language: Optional[str] = Field(None, pattern=r"^(en|fa)$")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserCountryStats(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    treasury: float
    military_power: int
    population: int
    public_approval: float
    at_war: bool


class InfraBreakdownItem(BaseModel):
    category: str
    name: str
    icon: str
    count: int
    daily_income: float
    approval: float


class UserStatsOut(BaseModel):
    total_countries: int = 0
    total_worlds: int = 0
    total_wars: int = 0
    total_research: int = 0
    total_infra: int = 0
    total_treasury: float = 0
    infra_daily_income: float = 0
    total_military: int = 0
    total_population: int = 0
    total_gdp: float = 0
    avg_approval: float = 0
    infra_breakdown: list[InfraBreakdownItem] = []
    countries: list[UserCountryStats] = []


# ─── Paginated Response ───
class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    skip: int
    limit: int


# ─── World ───
class WorldCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    era: str = "modern"
    is_private: bool = False


class WorldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    era: str
    turn: int
    speed: int
    is_private: bool
    description: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    major_powers: Optional[Any] = None
    theme: Optional[Any] = None
    created_at: Optional[datetime] = None
    country_count: Optional[int] = 0
    game_start_hour: int = 8
    game_end_hour: int = 23
    hours_per_day: int = 8


# ─── Country ───
class CountryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    world_id: int
    leader_name: Optional[str] = Field(None, max_length=100)
    government_type: str = "republic"


class CountryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    leader_name: Optional[str] = None
    government_type: str
    population: int
    treasury: float
    manpower: int
    gdp: float
    technology_level: int
    public_approval: float
    military_power: int
    influence: int
    tax_rate: float
    at_war: bool
    war_exhaustion: float
    code: Optional[str] = None
    flag: Optional[str] = None
    capital: Optional[str] = None
    stability: Optional[float] = None
    meta: Optional[dict] = None
    owner_id: Optional[int] = None
    world_id: int
    province_count: int = 0


class CountryPublicOut(CountryOut):
    """Fog-of-war country view. Exact internals (treasury, manpower, tax,
    exhaustion, military strength) are present only for the owning player
    or an admin; everyone else gets public headlines plus a real
    strength band derived from the true value (no fake precision)."""
    treasury: Optional[float] = None
    manpower: Optional[int] = None
    tax_rate: Optional[float] = None
    war_exhaustion: Optional[float] = None
    military_power: Optional[int] = None
    visible: bool = True
    power_band: Optional[str] = None


# ─── Province ───
class ProvinceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: Optional[str] = None
    owner_id: Optional[int] = None
    x: int
    y: int
    width: int
    height: int
    defense_level: Optional[int] = None
    resource_bonus: float
    terrain: Optional[str] = "plains"


# ─── Building ───
class BuildingCreate(BaseModel):
    kind: str


class BuildingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: str
    quantity: int


# ─── Unit ───
class UnitCreate(BaseModel):
    unit_type: str
    quantity: int = 1


class UnitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    unit_type: str
    quantity: int


# ─── Research ───
class ResearchCreate(BaseModel):
    field: str


class ResearchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    field: str
    level: int
    progress: float
    required_points: float
    is_active: bool


# ─── Diplomacy ───
class RelationCreate(BaseModel):
    target_country_id: int
    relation_type: str = "peace"


class RelationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    world_id: int
    source_id: int
    target_id: int
    relation_type: str
    status: str
    trust_score: float
    source_name: Optional[str] = None
    target_name: Optional[str] = None


class AllianceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=500)


class AllianceJoin(BaseModel):
    alliance_id: int


class AllianceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    founder_country_id: int
    description: str
    member_count: Optional[int] = 0


class AllianceMessageCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class AllianceMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alliance_id: int
    country_id: int
    message: str
    created_at: datetime
    country_name: Optional[str] = None


# ─── Combat ───
class AttackRequest(BaseModel):
    target_country_id: int
    domain: str = "land"
    target_province_id: Optional[int] = None


class ProvinceAttackRequest(BaseModel):
    target_province_id: int
    domain: str = "land"


class WarOverview(BaseModel):
    attacker_name: str
    defender_name: str
    attacker_provinces: int
    defender_provinces: int
    attacker_total_power: int
    defender_total_power: int
    is_at_war: bool


# ─── Event ───
class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category: str
    message: str
    payload: Optional[dict] = None
    created_at: datetime


# ─── Combat Log ───
class CombatLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    attacker_id: int
    defender_id: int
    winner_id: Optional[int] = None
    domain: str
    summary: Optional[str] = None
    attacker_losses: Optional[dict] = None
    defender_losses: Optional[dict] = None
    created_at: datetime


# ─── Army Movement ───
class MovementCreate(BaseModel):
    from_province_id: int
    to_province_id: int
    unit_type: str
    quantity: int


class MovementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    from_province_id: int
    to_province_id: int
    unit_type: str
    quantity: int
    eta_turn: int
    status: str
    path: Optional[list] = None


# ─── Civil Unrest ───
class UnrestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_type: str
    severity: int
    turns_remaining: int
    suppression_cost: float
    effect_treasury: float
    effect_approval: float
    effect_gdp: float
    is_active: bool


# ─── Global Events ───
class GlobalEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_type: str
    name_en: str
    name_fa: str
    description_en: Optional[str] = None
    description_fa: Optional[str] = None
    effect_type: str
    turns_remaining: int


# ─── Victory Config ───
class VictoryConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    military_threshold: float
    economic_threshold: float
    alliance_threshold: int
    tech_threshold: int
    influence_threshold: int
    max_turns: int
    winner_country_id: Optional[int] = None
    winner_type: Optional[str] = None


# ─── Market ───
class MarketOfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    world_id: int
    seller_id: int
    resource_type: str
    quantity: int
    quantity_available: int
    price_per_unit: float
    created_at: datetime
    seller_name: Optional[str] = None


class EquipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    name_fa: str = ""
    category: str = "infantry"
    price: float = 0.0
    power: float = 0.0
    defense: float = 0.0
    speed: float = 0.0
    range_km: float = 0.0
    quantity_per_purchase: int = 1
    energy_cost: float = 0.0
    manpower_cost: float = 0.0
    description: str = ""
    description_fa: str = ""
    era: str = "modern"
    created_at: datetime


class EquipmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    name_fa: str = ""
    category: str = "infantry"
    price: float = 0.0
    power: float = 0.0
    defense: float = 0.0
    speed: float = 0.0
    range_km: float = 0.0
    quantity_per_purchase: int = 1
    energy_cost: float = 0.0
    manpower_cost: float = 0.0
    description: str = ""
    description_fa: str = ""
    era: str = "modern"


class EquipmentUpdate(BaseModel):
    name: Optional[str] = None
    name_fa: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    power: Optional[float] = None
    defense: Optional[float] = None
    speed: Optional[float] = None
    range_km: Optional[float] = None
    quantity_per_purchase: Optional[int] = None
    energy_cost: Optional[float] = None
    manpower_cost: Optional[float] = None
    description: Optional[str] = None
    description_fa: Optional[str] = None
    era: Optional[str] = None


# ─── Admin ───
class UserAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    display_name: Optional[str] = None
    is_superuser: bool
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
