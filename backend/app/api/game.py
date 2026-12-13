"""Game API routes - Worlds, Countries, Provinces, etc."""
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.security import get_current_user, get_current_superuser, get_optional_user
from app.models.user import User
from app.models.game import (
    World, Country, Province, Building, Unit, ProvinceForce,
    ResearchProject, Alliance, AllianceMembership,
    AllianceMessage, DiplomaticRelation, LiveEvent, CombatLog, ArmyMovement,
    CivilUnrest, GlobalEvent, VictoryConfig, MarketOffer
)
from app.schemas.schemas import (
    WorldCreate, WorldOut, CountryCreate, CountryOut, CountryPublicOut, ProvinceOut,
    BuildingCreate, BuildingOut, UnitCreate, UnitOut,
    ResearchCreate, ResearchOut,
    RelationCreate, AllianceCreate, AllianceJoin, AllianceMessageCreate, AllianceOut,
    AllianceMessageOut, RelationOut,
    AttackRequest, ProvinceAttackRequest, EventOut, CombatLogOut,
    MovementCreate, MovementOut, UnrestOut, GlobalEventOut,
    VictoryConfigOut, PaginatedResponse, MarketOfferOut,
)
from app.services import game_engine

router = APIRouter(prefix="/api/v1", tags=["game"])


# ─── Fog of war: server-side visibility ───
# PUBLIC headlines (anyone): identity, population, gdp, government, at_war.
# OWNER/ADMIN internals: treasury, manpower, tax, exhaustion, exact strength,
# buildings, units, inventory, forces, movements, research, unrest, summary.
# Everyone else gets a real strength band instead of fake precision.
def power_band(military_power: int) -> str:
    mp = military_power or 0
    if mp < 5_000:
        return "Weak"
    if mp < 50_000:
        return "Modest"
    if mp < 500_000:
        return "Strong"
    return "Superpower"


def mask_country(country: Country, viewer: User = None) -> dict:
    """Serialize a country through fog-of-war rules."""
    data = CountryPublicOut.model_validate(country, from_attributes=True).model_dump()
    is_owner = viewer is not None and (
        (viewer.is_superuser or False) or country.owner_id == viewer.id)
    data["power_band"] = power_band(country.military_power)
    if is_owner:
        data["visible"] = True
        return data
    data["visible"] = False
    data["treasury"] = None
    data["manpower"] = None
    data["tax_rate"] = None
    data["war_exhaustion"] = None
    data["military_power"] = None
    return data


async def require_country_insider(db: AsyncSession, country_id: int, user: User):
    """Internals endpoints: owner or admin only (403 otherwise)."""
    country = await db.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    if country.owner_id != user.id and not user.is_superuser:
        raise HTTPException(status_code=403, detail="Intelligence restricted to the owning nation")
    return country


# ─── Worlds ───
@router.get("/worlds/", response_model=PaginatedResponse[WorldOut])
async def list_worlds(skip: int = 0, limit: int = 50, search: str = "", db: AsyncSession = Depends(get_db)):
    q = select(World)
    count_q = select(func.count()).select_from(World)
    if search:
        like = f"%{search}%"
        q = q.where(World.name.ilike(like))
        count_q = count_q.where(World.name.ilike(like))
    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(q.order_by(World.id.desc()).offset(skip).limit(limit))
    worlds = result.scalars().all()
    items = []
    for w in worlds:
        wc = await db.execute(select(func.count()).select_from(Country).where(Country.world_id == w.id))
        count = wc.scalar() or 0
        items.append(WorldOut.model_validate(w, from_attributes=True).model_copy(update={"country_count": count}))
    return PaginatedResponse(items=items, total=total, skip=skip, limit=limit)


@router.post("/worlds/", response_model=WorldOut, status_code=201)
async def create_world(data: WorldCreate, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = World(**data.model_dump())
    db.add(world)
    await db.flush()
    await db.refresh(world)
    return world


@router.get("/worlds/{world_id}/", response_model=WorldOut)
async def get_world(world_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(World).where(World.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    wc = await db.execute(select(func.count()).select_from(Country).where(Country.world_id == world_id))
    count = wc.scalar() or 0
    return WorldOut.model_validate(world, from_attributes=True).model_copy(update={"country_count": count})


@router.get("/worlds/{world_id}/events/", response_model=list[EventOut])
async def get_world_events(world_id: int, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LiveEvent).where(LiveEvent.world_id == world_id)
        .order_by(LiveEvent.created_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.get("/worlds/{world_id}/combat-logs/", response_model=list[CombatLogOut])
async def get_world_combat_logs(world_id: int, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(CombatLog).where(CombatLog.world_id == world_id)
        .order_by(CombatLog.created_at.desc()).limit(limit)
    )
    return result.scalars().all()


@router.post("/worlds/{world_id}/advance/")
async def advance_world(world_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    await game_engine.advance_world(db, world)
    return {"ok": True, "new_turn": world.turn}


# ─── Countries ───
@router.get("/countries/", response_model=PaginatedResponse[CountryPublicOut])
async def list_countries(
    world_id: Optional[int] = Query(None),
    owner_id: Optional[int] = Query(None),
    skip: int = 0, limit: int = 50, search: str = "",
    db: AsyncSession = Depends(get_db),
    viewer: User = Depends(get_optional_user),
):
    q = select(Country)
    count_q = select(func.count()).select_from(Country)
    if world_id:
        q = q.where(Country.world_id == world_id)
        count_q = count_q.where(Country.world_id == world_id)
    if owner_id:
        q = q.where(Country.owner_id == owner_id)
        count_q = count_q.where(Country.owner_id == owner_id)
    if search:
        like = f"%{search}%"
        q = q.where(Country.name.ilike(like))
        count_q = count_q.where(Country.name.ilike(like))
    total = (await db.execute(count_q)).scalar() or 0
    rows = (await db.execute(q.order_by(Country.id.desc()).offset(skip).limit(limit))).scalars().all()
    counts = (await db.execute(
        select(Province.owner_id, func.count()).group_by(Province.owner_id)
    )).all()
    province_counts = {cid: c for cid, c in counts}
    items = []
    for c in rows:
        data = mask_country(c, viewer)
        data["province_count"] = province_counts.get(c.id, 0)
        items.append(data)
    return PaginatedResponse(items=items, total=total, skip=skip, limit=limit)


@router.post("/countries/", response_model=CountryOut, status_code=201)
async def create_country(data: CountryCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Country).where(Country.owner_id == user.id, Country.world_id == data.world_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You already have a country in this world")
    world = await db.get(World, data.world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    country = Country(**data.model_dump(), owner_id=user.id)
    db.add(country)
    await db.flush()
    await db.refresh(country)
    # Create 5 provinces for the new country
    await game_engine.create_country_provinces(db, country)
    await db.commit()
    return country


@router.post("/countries/{country_id}/claim/", response_model=CountryOut)
async def claim_country(country_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await db.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    if country.owner_id is not None:
        raise HTTPException(status_code=400, detail="Country already has an owner")
    existing = await db.execute(select(Country).where(Country.owner_id == user.id, Country.world_id == country.world_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You already have a country in this world")
    country.owner_id = user.id
    await db.flush()
    await db.refresh(country)
    return country


@router.post("/countries/{country_id}/release/")
async def release_country(country_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await db.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    if country.owner_id != user.id and not user.is_superuser:
        raise HTTPException(status_code=403, detail="Not your country")
    country.owner_id = None
    await db.flush()
    return {"ok": True}


@router.get("/countries/{country_id}/", response_model=CountryPublicOut)
async def get_country(country_id: int, db: AsyncSession = Depends(get_db),
                      viewer: User = Depends(get_optional_user)):
    result = await db.execute(select(Country).where(Country.id == country_id))
    country = result.scalar_one_or_none()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    return mask_country(country, viewer)


@router.get("/countries/{country_id}/buildings/", response_model=list[BuildingOut])
async def get_country_buildings(country_id: int, user: User = Depends(get_current_user),
                                db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(Building).where(Building.country_id == country_id))
    return result.scalars().all()


@router.post("/countries/{country_id}/build/")
async def build(country_id: int, data: BuildingCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.build_structure(db, country, data.kind)
    return {"ok": True}


@router.get("/countries/{country_id}/units/", response_model=list[UnitOut])
async def get_country_units(country_id: int, user: User = Depends(get_current_user),
                            db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(Unit).where(Unit.country_id == country_id))
    return result.scalars().all()


@router.post("/countries/{country_id}/recruit/")
async def recruit(country_id: int, data: UnitCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.recruit_unit(db, country, data.unit_type, data.quantity)
    return {"ok": True}


@router.post("/countries/{country_id}/tax/")
async def set_tax(country_id: int, rate: float = Query(..., ge=5, le=40), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    country.tax_rate = rate
    return {"ok": True, "tax_rate": rate}


@router.get("/countries/{country_id}/research/", response_model=list[ResearchOut])
async def get_research(country_id: int, user: User = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(ResearchProject).where(ResearchProject.country_id == country_id))
    return result.scalars().all()


@router.post("/countries/{country_id}/research/start/")
async def start_research(country_id: int, data: ResearchCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.start_research(db, country, data.field)
    return {"ok": True}


@router.get("/countries/{country_id}/provinces/", response_model=list[ProvinceOut])
async def get_country_provinces(country_id: int, db: AsyncSession = Depends(get_db),
                                viewer: User = Depends(get_optional_user)):
    result = await db.execute(select(Province).where(Province.owner_id == country_id))
    provinces = result.scalars().all()
    country = await db.get(Country, country_id)
    insider = viewer is not None and country is not None and (
        viewer.is_superuser or country.owner_id == viewer.id)
    out = []
    for p in provinces:
        data = ProvinceOut.model_validate(p, from_attributes=True).model_dump()
        # Fortification levels are military intelligence: owners see exact
        # values, everyone else sees them as unknown.
        if not insider:
            data["defense_level"] = None
        out.append(data)
    return out


@router.get("/worlds/{world_id}/map/")
async def world_map_data(world_id: int, db: AsyncSession = Depends(get_db),
                         viewer: User = Depends(get_optional_user)):
    """Normalized map-data adapter for the playable world map.

    One call powers countries, provinces (+graph neighbors), authorized
    armies, active battles/fronts and supply routes. Hierarchy:
    World -> Country -> Province (+neighbors, terrain, forces if authorized).
    Fog-of-war masking matches the country/province endpoints; future real
    GeoJSON plugs in by replacing center/bounds projection only.
    """
    from app.models.game import Battle
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    viewer_id = viewer.id if viewer else None
    is_admin = bool(viewer and viewer.is_superuser)

    await game_engine.ensure_province_graph(db, world_id)
    await db.commit()

    countries = (await db.execute(
        select(Country).where(Country.world_id == world_id))).scalars().all()
    provinces = (await db.execute(
        select(Province).where(Province.world_id == world_id))).scalars().all()
    # owner_id on provinces/countries is a COUNTRY id — resolve the viewer's
    # own country ids first; never compare them against the user id.
    my_country_ids = {c.id for c in countries
                      if viewer_id is not None and c.owner_id == viewer_id}

    from app.models.game import province_neighbors
    adj = {}
    for f, t in (await db.execute(
            select(province_neighbors.c.from_id, province_neighbors.c.to_id))).all():
        adj.setdefault(f, []).append(t)
    prov_world = {p.id for p in provinces}

    def can_see_forces(owner_id):
        return is_admin or owner_id in my_country_ids

    forces_by_province = {}
    if viewer_id is not None or is_admin:
        forces = (await db.execute(select(ProvinceForce))).scalars().all()
        for f in forces:
            prov = next((p for p in provinces if p.id == f.province_id), None)
            if not prov or not can_see_forces(prov.owner_id):
                continue
            forces_by_province.setdefault(f.province_id, []).append(
                {"unit_type": f.unit_type, "quantity": f.quantity})

    prov_items = []
    for p in provinces:
        insider = is_admin or p.owner_id in my_country_ids
        prov_items.append({
            "id": p.id, "name": p.name, "owner_id": p.owner_id,
            "x": p.x, "y": p.y, "width": p.width, "height": p.height,
            "terrain": (p.terrain or "plains").lower(),
            "defense_level": p.defense_level if insider else None,
            "resource_bonus": p.resource_bonus,
            "capital": (p.name or "").endswith("_capital"),
            "coastal": None,  # not tracked per province; see country meta
            "neighbors": sorted(n for n in adj.get(p.id, []) if n in prov_world),
            "forces": forces_by_province.get(p.id, []),
        })

    country_items = []
    for c in countries:
        data = mask_country(c, viewer)
        data["province_count"] = sum(1 for p in provinces if p.owner_id == c.id)
        country_items.append(data)

    my_movements = []
    if viewer_id is not None:
        movs = (await db.execute(select(ArmyMovement).where(
            ArmyMovement.world_id == world_id,
            ArmyMovement.country_id.in_(
                [c.id for c in countries if c.owner_id == viewer_id]),
            ArmyMovement.status == "in_transit"))).scalars().all()
        my_movements = [{
            "id": m.id, "country_id": m.country_id, "unit_type": m.unit_type,
            "quantity": m.quantity, "from_province_id": m.from_province_id,
            "to_province_id": m.to_province_id, "eta_turn": m.eta_turn,
            "path": m.path or [m.from_province_id, m.to_province_id],
        } for m in movs]

    battles = (await db.execute(select(Battle).where(
        Battle.world_id == world_id,
        Battle.status.in_(["deployment", "active"])))).scalars().all()
    battle_items = []
    for b in battles:
        fronts = b.fronts or {}
        battle_items.append({
            "id": b.id, "attacker_id": b.attacker_id, "defender_id": b.defender_id,
            "province_id": b.province_id, "status": b.status, "phase": b.phase,
            "tick": b.tick, "terrain": b.terrain,
            "fronts": {d: {
                "status": (fronts.get(d) or {}).get("status", "stable"),
                "progress": (fronts.get(d) or {}).get("progress", 0),
                "superiority": (fronts.get(d) or {}).get("superiority", "contested"),
                "attacker_power": ((fronts.get(d) or {}).get("attacker") or {}).get("power", 0),
                "defender_power": ((fronts.get(d) or {}).get("defender") or {}).get("power", 0),
            } for d in ("ground", "air", "naval")},
        })

    # Supply routes: capital -> garrisoned provinces (viewer-owned only).
    supply_routes = []
    if my_country_ids:
        mine = [p for p in provinces if p.owner_id in my_country_ids]
        # capitals per owned country
        caps = {}
        for p in mine:
            if p.name.endswith("_capital"):
                caps[p.owner_id] = p.id
        garrisons = {pid for pid, fl in forces_by_province.items() if fl}
        for p in mine:
            if p.id in garrisons and p.owner_id in caps and caps[p.owner_id] != p.id:
                supply_routes.append({"from_province_id": caps[p.owner_id],
                                      "to_province_id": p.id})

    return {
        "world_id": world_id, "turn": world.turn,
        "countries": country_items,
        "provinces": prov_items,
        "movements": my_movements,
        "battles": battle_items,
        "supply_routes": supply_routes,
    }


@router.post("/countries/{country_id}/attack/")
async def attack(country_id: int, data: AttackRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    attacker = await game_engine.ensure_ownership(db, country_id, user)
    defender = await db.get(Country, data.target_country_id)
    if not defender:
        raise HTTPException(status_code=404, detail="Target country not found")
    world = await db.get(World, attacker.world_id)
    result = await game_engine.launch_attack(
        db, attacker, defender, data.domain,
        target_province_id=data.target_province_id,
        current_turn=world.turn if world else 0
    )
    return result


@router.post("/countries/{country_id}/province-attack/")
async def province_attack(country_id: int, data: ProvinceAttackRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Attack a specific province"""
    attacker = await game_engine.ensure_ownership(db, country_id, user)
    target_province = await db.get(Province, data.target_province_id)
    if not target_province:
        raise HTTPException(status_code=404, detail="Province not found")
    if target_province.owner_id == country_id:
        raise HTTPException(status_code=400, detail="Cannot attack your own province")
    defender = await db.get(Country, target_province.owner_id)
    if not defender:
        raise HTTPException(status_code=404, detail="Province owner not found")
    world = await db.get(World, attacker.world_id)
    result = await game_engine.launch_attack(
        db, attacker, defender, data.domain,
        target_province_id=data.target_province_id,
        current_turn=world.turn if world else 0
    )
    return result


@router.get("/countries/{country_id}/war-overview/")
async def get_war_overview(country_id: int, db: AsyncSession = Depends(get_db)):
    """Get war overview for a country"""
    country = await db.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")

    # Get all provinces owned
    provinces_result = await db.execute(select(Province).where(Province.owner_id == country_id))
    my_provinces = provinces_result.scalars().all()

    # Get equipment power by category
    cat_power = await game_engine.get_equipment_power_by_category(db, country_id)

    # Get all active wars
    wars_result = await db.execute(
        select(DiplomaticRelation).where(
            DiplomaticRelation.relation_type == "war",
            DiplomaticRelation.status == "active",
            (DiplomaticRelation.source_id == country_id) | (DiplomaticRelation.target_id == country_id)
        )
    )
    active_wars = []
    for r in wars_result.scalars():
        enemy_id = r.target_id if r.source_id == country_id else r.source_id
        enemy = await db.get(Country, enemy_id)
        if enemy:
            enemy_provinces_result = await db.execute(select(Province).where(Province.owner_id == enemy_id))
            enemy_provinces = enemy_provinces_result.scalars().all()
            enemy_cat_power = await game_engine.get_equipment_power_by_category(db, enemy_id)
            active_wars.append({
                "enemy_id": enemy.id,
                "enemy_name": enemy.name,
                "enemy_provinces": len(enemy_provinces),
                "enemy_total_power": sum(enemy_cat_power.values()),
            })

    return {
        "country_id": country.id,
        "country_name": country.name,
        "is_at_war": country.at_war,
        "war_exhaustion": country.war_exhaustion,
        "provinces_count": len(my_provinces),
        "provinces": [{"id": p.id, "name": p.name, "defense_level": p.defense_level, "resource_bonus": p.resource_bonus} for p in my_provinces],
        "equipment_power": cat_power,
        "total_power": sum(cat_power.values()),
        "active_wars": active_wars,
    }


@router.get("/countries/{country_id}/enemy-provinces/{enemy_id}/")
async def get_enemy_provinces(country_id: int, enemy_id: int, db: AsyncSession = Depends(get_db)):
    """Get enemy provinces for attack planning"""
    enemy = await db.get(Country, enemy_id)
    if not enemy:
        raise HTTPException(status_code=404, detail="Enemy country not found")
    result = await db.execute(select(Province).where(Province.owner_id == enemy_id))
    provinces = result.scalars().all()
    return [{"id": p.id, "name": p.name, "defense_level": p.defense_level, "resource_bonus": p.resource_bonus} for p in provinces]



# ─── Alliance ───
@router.get("/alliances/", response_model=list[AllianceOut])
async def list_alliances(world_id: Optional[int] = Query(None), db: AsyncSession = Depends(get_db)):
    q = select(Alliance)
    if world_id:
        q = q.where(Alliance.world_id == world_id)
    result = await db.execute(q)
    alliances = result.scalars().all()
    enriched = []
    for a in alliances:
        mc = await db.execute(select(func.count()).select_from(AllianceMembership).where(AllianceMembership.alliance_id == a.id))
        count = mc.scalar() or 0
        enriched.append(AllianceOut.model_validate(a, from_attributes=True).model_copy(update={"member_count": count}))
    return enriched


@router.post("/countries/{country_id}/alliances/create/")
async def create_alliance(country_id: int, data: AllianceCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    alliance = await game_engine.create_alliance(db, country, data.name, data.description)
    return {"ok": True, "alliance_id": alliance.id}


@router.post("/countries/{country_id}/alliances/join/")
async def join_alliance(country_id: int, data: AllianceJoin, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    alliance = await db.get(Alliance, data.alliance_id)
    if not alliance:
        raise HTTPException(status_code=404, detail="Alliance not found")
    await game_engine.join_alliance(db, country, alliance)
    return {"ok": True}


@router.post("/countries/{country_id}/alliances/leave/")
async def leave_alliance(country_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.leave_alliance(db, country)
    return {"ok": True}


@router.post("/countries/{country_id}/alliances/disband/")
async def disband_alliance(country_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.disband_alliance(db, country)
    return {"ok": True}


@router.get("/countries/{country_id}/alliances/{alliance_id}/messages/", response_model=list[AllianceMessageOut])
async def get_alliance_messages(country_id: int, alliance_id: int, limit: int = 50, db: AsyncSession = Depends(get_db)):
    membership = await db.execute(select(AllianceMembership).where(
        AllianceMembership.country_id == country_id, AllianceMembership.alliance_id == alliance_id
    ))
    if not membership.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a member of this alliance")
    result = await db.execute(
        select(AllianceMessage).where(AllianceMessage.alliance_id == alliance_id)
        .order_by(AllianceMessage.created_at.desc()).limit(limit)
    )
    msgs = result.scalars().all()
    enriched = []
    for m in msgs:
        country = await db.get(Country, m.country_id)
        out = AllianceMessageOut.model_validate(m, from_attributes=True)
        if country:
            out = out.model_copy(update={"country_name": country.name})
        enriched.append(out)
    return enriched


@router.post("/countries/{country_id}/alliances/{alliance_id}/messages/")
async def send_alliance_message(country_id: int, alliance_id: int, data: AllianceMessageCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    membership = await db.execute(select(AllianceMembership).where(
        AllianceMembership.country_id == country_id, AllianceMembership.alliance_id == alliance_id
    ))
    if not membership.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a member of this alliance")
    await game_engine.send_alliance_message(db, country, data.message)
    return {"ok": True}


# ─── Diplomacy ───
@router.get("/countries/{country_id}/diplomacy/", response_model=list[RelationOut])
async def get_diplomatic_relations(country_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DiplomaticRelation).where(
            (DiplomaticRelation.source_id == country_id) | (DiplomaticRelation.target_id == country_id)
        )
    )
    relations = result.scalars().all()
    enriched = []
    for r in relations:
        source = await db.get(Country, r.source_id)
        target = await db.get(Country, r.target_id)
        out = RelationOut.model_validate(r, from_attributes=True)
        if source:
            out = out.model_copy(update={"source_name": source.name})
        if target:
            out = out.model_copy(update={"target_name": target.name})
        enriched.append(out)
    return enriched


@router.post("/countries/{country_id}/diplomacy/propose/")
async def propose_relation(country_id: int, data: RelationCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.propose_relation(db, country, data.target_country_id, data.relation_type)
    return {"ok": True}


@router.put("/countries/{country_id}/diplomacy/{relation_id}/")
async def respond_to_relation(country_id: int, relation_id: int, accept: bool = Query(...), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.respond_relation(db, country, relation_id, accept)
    return {"ok": True}


@router.delete("/countries/{country_id}/diplomacy/{relation_id}/")
async def remove_relation(country_id: int, relation_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    relation = await db.get(DiplomaticRelation, relation_id)
    if not relation:
        raise HTTPException(status_code=404, detail="Relation not found")
    if relation.source_id != country.id and relation.target_id != country.id:
        raise HTTPException(status_code=403, detail="Not your relation")
    await db.delete(relation)
    return {"ok": True}


# ─── Province Forces ───
@router.get("/countries/{country_id}/forces/")
async def get_forces(country_id: int, user: User = Depends(get_current_user),
                     db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(ProvinceForce).where(ProvinceForce.country_id == country_id))
    forces = result.scalars().all()
    return [{"province_id": f.province_id, "unit_type": f.unit_type, "quantity": f.quantity} for f in forces]


@router.post("/countries/{country_id}/deploy/")
async def deploy_units(country_id: int, province_id: int = Query(...), unit_type: str = Query(...), quantity: int = Query(..., ge=1), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    await game_engine.deploy_units(db, country, province_id, unit_type, quantity)
    return {"ok": True}


@router.get("/countries/{country_id}/movements/", response_model=list[MovementOut])
async def get_movements(country_id: int, user: User = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(ArmyMovement).where(ArmyMovement.country_id == country_id))
    return result.scalars().all()


@router.post("/countries/{country_id}/movement/create/")
async def create_movement(country_id: int, data: MovementCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    movement = await game_engine.create_movement(db, country, data.from_province_id, data.to_province_id, data.unit_type, data.quantity)
    return {"ok": True, "movement_id": movement.id, "path": movement.path, "eta_turn": movement.eta_turn}


# ─── Unrest ───
@router.get("/countries/{country_id}/unrest/")
async def get_unrest(country_id: int, user: User = Depends(get_current_user),
                     db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(CivilUnrest).where(
        CivilUnrest.country_id == country_id, CivilUnrest.is_active == True
    ))
    unrests = result.scalars().all()
    return [UnrestOut.model_validate(u, from_attributes=True) for u in unrests]


@router.post("/countries/{country_id}/unrest/suppress/{unrest_id}/")
async def suppress_unrest(country_id: int, unrest_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    result = await game_engine.suppress_unrest(db, country, unrest_id)
    return result


# ─── Global Events ───
@router.get("/worlds/{world_id}/global-events/")
async def get_global_events(world_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(GlobalEvent).where(
        GlobalEvent.world_id == world_id, GlobalEvent.is_active == True
    ))
    return [GlobalEventOut.model_validate(g, from_attributes=True) for g in result.scalars()]


# ─── Victory ───
@router.get("/worlds/{world_id}/victory/")
async def get_victory_status(world_id: int, db: AsyncSession = Depends(get_db)):
    config_result = await db.execute(select(VictoryConfig).where(VictoryConfig.world_id == world_id))
    config = config_result.scalar_one_or_none()
    if not config:
        return {"configured": False}
    return VictoryConfigOut.model_validate(config, from_attributes=True).model_dump()


@router.post("/worlds/{world_id}/victory/config/")
async def configure_victory(world_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    config_result = await db.execute(select(VictoryConfig).where(VictoryConfig.world_id == world_id))
    config = config_result.scalar_one_or_none()
    if not config:
        config = VictoryConfig(world_id=world_id)
        db.add(config)
        await db.flush()
    return {"ok": True, "config_id": config.id}


# ─── Infrastructure ───
@router.get("/infra-catalog/")
async def get_infra_catalog():
    from app.services.game_engine import INFRA_CATALOG
    return INFRA_CATALOG


@router.get("/countries/{country_id}/infra/")
async def get_country_infra(country_id: int, user: User = Depends(get_current_user),
                            db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    result = await db.execute(select(Building).where(Building.country_id == country_id))
    buildings = result.scalars().all()
    from app.services.game_engine import INFRA_CATALOG
    items = []
    for b in buildings:
        infra_spec = INFRA_CATALOG.get(b.kind)
        if infra_spec:
            items.append({
                "id": b.id, "kind": b.kind, "quantity": b.quantity,
                "daily_income": infra_spec["daily_income"] * b.quantity,
                "approval": infra_spec["approval"],
                "category": infra_spec["category"],
                "cost": infra_spec["cost_treasury"],
            })
    return items


@router.get("/countries/{country_id}/summary/")
async def country_summary(country_id: int, user: User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Aggregated overview for the country dashboard (military/economy/infrastructure)."""
    from app.services.game_engine import INFRA_CATALOG, UNIT_CATALOG, get_country_inventory
    country = await require_country_insider(db, country_id, user)

    inventory = await get_country_inventory(db, country_id)
    equip_sorted = sorted(inventory, key=lambda x: (x.get("power", 0) or 0) * (x.get("quantity", 0) or 0), reverse=True)[:5]

    buildings = (await db.execute(select(Building).where(Building.country_id == country_id))).scalars().all()
    infra_list = []
    for b in buildings:
        spec = INFRA_CATALOG.get(b.kind)
        if spec:
            infra_list.append({
                "kind": b.kind, "quantity": b.quantity,
                "daily_income": (spec.get("daily_income", 0) or 0) * b.quantity,
                "approval": (spec.get("approval", 0) or 0) * b.quantity,
            })
    infra_sorted = sorted(infra_list, key=lambda x: x["daily_income"], reverse=True)[:5]
    total_infra_income = sum(x["daily_income"] for x in infra_list)

    units = (await db.execute(select(Unit).where(Unit.country_id == country_id))).scalars().all()
    unit_expenses = sum((UNIT_CATALOG.get(u.unit_type, {}).get("upkeep_treasury", 0) or 0) * u.quantity for u in units)
    total_units = sum(u.quantity for u in units)
    total_equipment = sum(x.get("quantity", 0) or 0 for x in inventory)

    equip_by_branch = {}
    for x in inventory:
        equip_by_branch[x.get("category", "other")] = equip_by_branch.get(x.get("category", "other"), 0) + (x.get("quantity", 0) or 0)

    return {
        "country_id": country_id,
        "treasury": country.treasury,
        "gdp": country.gdp,
        "tax_rate": country.tax_rate,
        "military_power": country.military_power,
        "technology_level": country.technology_level,
        "stability": country.stability,
        "public_approval": country.public_approval,
        "population": country.population,
        "total_infra_income": total_infra_income,
        "unit_expenses": unit_expenses,
        "net_income": total_infra_income - unit_expenses,
        "total_units": total_units,
        "total_equipment": total_equipment,
        "equip_by_branch": equip_by_branch,
        "top_equipment": equip_sorted,
        "top_infrastructure": infra_sorted,
    }


@router.post("/countries/{country_id}/infra/build/")
async def build_infra(country_id: int, data: BuildingCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    result = await game_engine.build_infrastructure(db, country, data.kind)
    return result


# ─── Military Equipment ───
class BuyEquipmentRequest(BaseModel):
    equipment_id: str


@router.get("/countries/{country_id}/inventory/")
async def get_inventory(country_id: int, user: User = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)):
    await require_country_insider(db, country_id, user)
    return await game_engine.get_country_inventory(db, country_id)


@router.post("/countries/{country_id}/inventory/buy/")
async def buy_inventory_item(country_id: int, data: BuyEquipmentRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    country = await game_engine.ensure_ownership(db, country_id, user)
    result = await game_engine.buy_equipment(db, country, data.equipment_id)
    await db.commit()
    return result


@router.get("/equipment-catalog/")
async def equipment_catalog(db: AsyncSession = Depends(get_db)):
    """Merged equipment catalog (static + admin-defined) for the player shop."""
    return await game_engine.get_shop_catalog(db)


# ─── Letters / Declarations ───
class SendLetterRequest(BaseModel):
    letter_type: str = "declaration"
    subject: str
    body: str
    location: str = ""
    recipient_id: Optional[int] = None
    is_public: bool = True


@router.post("/countries/{country_id}/letters/")
async def send_letter(country_id: int, data: SendLetterRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Send a letter/declaration"""
    from app.models.game import OfficialStatement
    country = await game_engine.ensure_ownership(db, country_id, user)
    
    statement = OfficialStatement(
        country_id=country.id,
        title=f"[{data.letter_type}] {data.subject}",
        body=data.body,
        is_public=data.is_public,
    )
    db.add(statement)
    await db.commit()
    return {"ok": True, "id": statement.id}


@router.get("/worlds/{world_id}/letters/")
async def get_letters(world_id: int, db: AsyncSession = Depends(get_db)):
    """Get all letters for a world"""
    from app.models.game import OfficialStatement
    result = await db.execute(
        select(OfficialStatement)
        .join(Country, OfficialStatement.country_id == Country.id)
        .where(Country.world_id == world_id)
        .order_by(OfficialStatement.created_at.desc())
        .limit(50)
    )
    statements = result.scalars().all()
    letters = []
    for s in statements:
        country = await db.get(Country, s.country_id)
        letters.append({
            "id": s.id,
            "letter_type": "declaration",
            "subject": s.title,
            "body": s.body,
            "sender_name": country.name if country else "Unknown",
            "recipient_name": None,
            "location": "",
            "created_at": s.created_at.isoformat() if s.created_at else None,
        })
    return letters


# ─── Offline Income Collection ───
@router.post("/countries/{country_id}/collect-income/")
async def collect_offline_income(country_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Collect offline income for a country"""
    country = await game_engine.ensure_ownership(db, country_id, user)
    result = await game_engine.collect_offline_income(db, country)
    await db.commit()
    return result


# ─── Market ───
class MarketOfferCreate(BaseModel):
    resource_type: str = "energy"
    quantity: int
    price_per_unit: float


class MarketBuyRequest(BaseModel):
    quantity: int = 1


@router.get("/offers/", response_model=list[MarketOfferOut])
async def list_offers(
    world_id: Optional[int] = Query(None),
    seller_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """List active market offers"""
    q = select(MarketOffer).where(MarketOffer.quantity_available > 0)
    if world_id:
        q = q.where(MarketOffer.world_id == world_id)
    if seller_id:
        q = q.where(MarketOffer.seller_id == seller_id)
    result = await db.execute(q.order_by(MarketOffer.created_at.desc()))
    offers = result.scalars().all()
    enriched = []
    for o in offers:
        seller = await db.get(Country, o.seller_id)
        out = MarketOfferOut.model_validate(o, from_attributes=True)
        if seller:
            out = out.model_copy(update={"seller_name": seller.name})
        enriched.append(out)
    return enriched


@router.post("/countries/{country_id}/market/create/", response_model=MarketOfferOut, status_code=201)
async def create_offer(country_id: int, data: MarketOfferCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """List a new market offer"""
    country = await game_engine.ensure_ownership(db, country_id, user)
    if data.quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be at least 1")
    if data.price_per_unit <= 0:
        raise HTTPException(status_code=400, detail="Price must be greater than 0")
    offer = MarketOffer(
        world_id=country.world_id,
        seller_id=country.id,
        resource_type=data.resource_type,
        quantity=data.quantity,
        quantity_available=data.quantity,
        price_per_unit=data.price_per_unit,
    )
    db.add(offer)
    await db.flush()
    await db.refresh(offer)
    await game_engine.create_event(db, country.world_id, "market", f"{country.name} listed {data.quantity} {data.resource_type} for ${data.price_per_unit}/u")
    return MarketOfferOut.model_validate(offer, from_attributes=True)


@router.post("/countries/{country_id}/market/buy/{offer_id}/", response_model=MarketOfferOut)
async def buy_offer(country_id: int, offer_id: int, data: MarketBuyRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Buy from a market offer"""
    buyer = await game_engine.ensure_ownership(db, country_id, user)
    offer = await db.get(MarketOffer, offer_id)
    if not offer or offer.quantity_available <= 0:
        raise HTTPException(status_code=404, detail="Offer not found")
    if offer.seller_id == buyer.id:
        raise HTTPException(status_code=400, detail="Cannot buy your own offer")
    qty = min(data.quantity, offer.quantity_available)
    if qty < 1:
        raise HTTPException(status_code=400, detail="Invalid quantity")
    cost = qty * offer.price_per_unit
    if buyer.treasury < cost:
        raise HTTPException(status_code=400, detail="Insufficient treasury")
    seller = await db.get(Country, offer.seller_id)
    buyer.treasury -= cost
    if seller:
        seller.treasury += cost
    offer.quantity_available -= qty
    if offer.quantity_available <= 0:
        await db.delete(offer)
    else:
        await db.flush()
    await game_engine.create_event(db, buyer.world_id, "market",
        f"{buyer.name} bought {qty} {offer.resource_type} from {seller.name if seller else 'unknown'} for ${cost:,.0f}")
    remaining = offer.quantity_available if offer.quantity_available > 0 else 0
    out = MarketOfferOut.model_validate(offer, from_attributes=True).model_copy(
        update={"quantity_available": remaining, "seller_name": seller.name if seller else None}
    ) if offer.quantity_available > 0 else None
    if out is None:
        return MarketOfferOut(id=offer.id, world_id=offer.world_id, seller_id=offer.seller_id,
                              resource_type=offer.resource_type, quantity=offer.quantity,
                              quantity_available=0, price_per_unit=offer.price_per_unit,
                              created_at=offer.created_at, seller_name=seller.name if seller else None)
    return out


@router.delete("/countries/{country_id}/market/cancel/{offer_id}/", status_code=200)
async def cancel_offer(country_id: int, offer_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Cancel (remove) one of your market offers"""
    country = await game_engine.ensure_ownership(db, country_id, user)
    offer = await db.get(MarketOffer, offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    if offer.seller_id != country.id and not user.is_superuser:
        raise HTTPException(status_code=403, detail="Not your offer")
    await db.delete(offer)
    return {"ok": True}
