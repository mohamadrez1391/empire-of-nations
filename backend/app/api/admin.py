"""Admin API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password, create_access_token,
    get_current_user, get_current_superuser,
)
from app.core.config import get_settings
from app.models.user import User
from app.models.game import (
    World, Country, Building, Unit, ResearchProject,
    Alliance, AllianceMembership, LiveEvent, GlobalEvent, Equipment,
)
from app.schemas.schemas import PaginatedResponse, EquipmentOut, EquipmentCreate, EquipmentUpdate

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
settings = get_settings()


@router.post("/login/")
async def admin_login(data: dict, db: AsyncSession = Depends(get_db)):
    username = data.get("username", "")
    password = data.get("password", "")
    result = await db.execute(select(User).where(User.username == username.strip()))
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    access = create_access_token(
        {"sub": str(user.id), "type": "access", "admin": True},
    )
    return {"access": access, "token_type": "bearer"}


@router.get("/stats/")
async def admin_stats(user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    from app.models.game import CombatLog, Unit

    users_count = (await db.execute(select(func.count()).select_from(User))).scalar() or 0
    active_users = (await db.execute(select(func.count()).select_from(User).where(User.is_active == True))).scalar() or 0
    worlds_count = (await db.execute(select(func.count()).select_from(World))).scalar() or 0
    countries_count = (await db.execute(select(func.count()).select_from(Country))).scalar() or 0

    countries = await db.execute(select(Country))
    country_list = countries.scalars().all()
    total_gdp = sum(c.gdp for c in country_list)
    total_population = sum(c.population for c in country_list)
    total_military = sum(c.military_power for c in country_list)
    total_treasury = sum(c.treasury for c in country_list)
    occupied_count = sum(1 for c in country_list if c.owner_id is not None)
    available_count = countries_count - occupied_count
    at_war_count = sum(1 for c in country_list if c.at_war)
    avg_tech = round(sum(c.technology_level for c in country_list) / max(countries_count, 1), 1)
    avg_approval = round(sum(c.public_approval for c in country_list) / max(countries_count, 1), 1)

    units_count = (await db.execute(select(func.count()).select_from(Unit))).scalar() or 0
    buildings_count = (await db.execute(select(func.count()).select_from(Building))).scalar() or 0
    research_count = (await db.execute(select(func.count()).select_from(ResearchProject))).scalar() or 0
    alliances_count = (await db.execute(select(func.count()).select_from(Alliance))).scalar() or 0
    battles_count = (await db.execute(select(func.count()).select_from(CombatLog))).scalar() or 0

    return {
        "users": users_count,
        "active_users": active_users,
        "worlds": worlds_count,
        "countries": countries_count,
        "occupied": occupied_count,
        "available": available_count,
        "at_war": at_war_count,
        "total_gdp": round(total_gdp, 2),
        "total_population": total_population,
        "total_military": total_military,
        "total_treasury": round(total_treasury, 2),
        "units": units_count,
        "buildings": buildings_count,
        "research": research_count,
        "alliances": alliances_count,
        "battles": battles_count,
        "avg_tech": avg_tech,
        "avg_approval": avg_approval,
    }


@router.get("/worlds/")
async def admin_list_worlds(user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(World).order_by(World.id.desc()))
    worlds = result.scalars().all()
    items = []
    for w in worlds:
        wc = await db.execute(select(func.count()).select_from(Country).where(Country.world_id == w.id))
        count = wc.scalar() or 0
        items.append({
            "id": w.id, "name": w.name, "era": w.era, "turn": w.turn,
            "speed": w.speed, "is_private": w.is_private,
            "country_count": count, "created_at": w.created_at.isoformat() if w.created_at else None,
            "game_start_hour": w.game_start_hour, "game_end_hour": w.game_end_hour,
            "hours_per_day": w.hours_per_day,
        })
    return items


@router.post("/worlds/")
async def admin_create_world(data: dict, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = World(
        name=data.get("name", "New World"),
        era=data.get("era", "modern"),
        is_private=data.get("is_private", False),
    )
    db.add(world)
    await db.flush()
    await db.refresh(world)
    return {"id": world.id, "name": world.name, "era": world.era}


@router.delete("/worlds/{world_id}/")
async def admin_delete_world(world_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    await db.delete(world)
    return {"ok": True}


@router.post("/worlds/{world_id}/advance/")
async def admin_advance_world(world_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    from app.services import game_engine
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    await game_engine.advance_world(db, world)
    return {"ok": True, "new_turn": world.turn}


@router.put("/worlds/{world_id}/schedule/")
async def admin_update_schedule(world_id: int, data: dict, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")
    if "game_start_hour" in data:
        world.game_start_hour = max(0, min(23, int(data["game_start_hour"])))
    if "game_end_hour" in data:
        world.game_end_hour = max(0, min(23, int(data["game_end_hour"])))
    if "hours_per_day" in data:
        world.hours_per_day = max(1, min(24, int(data["hours_per_day"])))
    await db.flush()
    return {
        "ok": True,
        "game_start_hour": world.game_start_hour,
        "game_end_hour": world.game_end_hour,
        "hours_per_day": world.hours_per_day,
    }


@router.get("/users/")
async def admin_list_users(user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).order_by(User.id.desc()))
    users = result.scalars().all()
    items = []
    for u in users:
        cc = await db.execute(select(func.count()).select_from(Country).where(Country.owner_id == u.id))
        count = cc.scalar() or 0
        items.append({
            "id": u.id, "username": u.username, "email": u.email,
            "display_name": u.display_name, "is_superuser": u.is_superuser,
            "is_active": u.is_active, "country_count": count,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login": u.last_login.isoformat() if u.last_login else None,
        })
    return items


@router.get("/events/")
async def admin_list_events(user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LiveEvent).order_by(LiveEvent.created_at.desc()).limit(100))
    events = result.scalars().all()
    items = []
    for e in events:
        world = await db.get(World, e.world_id)
        items.append({
            "id": e.id, "world_id": e.world_id,
            "world_name": world.name if world else "Unknown",
            "category": e.category, "message": e.message,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        })
    return items


@router.get("/equipment/", response_model=list[EquipmentOut])
async def admin_list_equipment(user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Equipment).order_by(Equipment.id))
    return result.scalars().all()


@router.post("/equipment/", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
async def admin_create_equipment(data: EquipmentCreate, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    eq = Equipment(**data.model_dump())
    db.add(eq)
    await db.flush()
    await db.refresh(eq)
    return eq


@router.put("/equipment/{equipment_id}/", response_model=EquipmentOut)
async def admin_update_equipment(equipment_id: int, data: EquipmentUpdate, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Equipment).where(Equipment.id == equipment_id))
    eq = result.scalar_one_or_none()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(eq, field, value)
    await db.flush()
    await db.refresh(eq)
    return eq


@router.delete("/equipment/{equipment_id}/", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_equipment(equipment_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Equipment).where(Equipment.id == equipment_id))
    eq = result.scalar_one_or_none()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    await db.delete(eq)
    return None


PREMADE_COUNTRIES = {
    "ww1": [
        {"name": "Japan", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "Republic of China", "leader_name": "President", "government_type": "republic"},
        {"name": "Iran", "leader_name": "Shah", "government_type": "monarchy"},
        {"name": "Afghanistan", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "Ottoman Empire", "leader_name": "Sultan", "government_type": "monarchy"},
        {"name": "Hejaz and Nejd", "leader_name": "Sultan", "government_type": "monarchy"},
        {"name": "German Empire", "leader_name": "Kaiser", "government_type": "monarchy"},
        {"name": "Austria-Hungary", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "British Empire", "leader_name": "King", "government_type": "monarchy"},
        {"name": "France", "leader_name": "President", "government_type": "republic"},
        {"name": "Russian Empire", "leader_name": "Tsar", "government_type": "monarchy"},
        {"name": "Italy", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Belgium", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Netherlands", "leader_name": "Queen", "government_type": "monarchy"},
        {"name": "Switzerland", "leader_name": "President", "government_type": "republic"},
        {"name": "Spain", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Portugal", "leader_name": "President", "government_type": "republic"},
        {"name": "Denmark", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Norway", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Sweden", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Romania", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Bulgaria", "leader_name": "Tsar", "government_type": "monarchy"},
        {"name": "Serbia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Montenegro", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Greece", "leader_name": "King", "government_type": "monarchy"},
        {"name": "United States", "leader_name": "President", "government_type": "republic"},
        {"name": "Canada", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Mexico", "leader_name": "President", "government_type": "republic"},
        {"name": "Brazil", "leader_name": "President", "government_type": "republic"},
        {"name": "Argentina", "leader_name": "President", "government_type": "republic"},
        {"name": "Chile", "leader_name": "President", "government_type": "republic"},
        {"name": "Uruguay", "leader_name": "President", "government_type": "republic"},
        {"name": "Egypt", "leader_name": "Sultan", "government_type": "monarchy"},
        {"name": "Liberia", "leader_name": "President", "government_type": "republic"},
        {"name": "Ethiopia", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "South Africa", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Australia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "New Zealand", "leader_name": "Prime Minister", "government_type": "monarchy"},
    ],
    "ww2": [
        {"name": "Japan", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "Republic of China", "leader_name": "Generalissimo", "government_type": "republic"},
        {"name": "Mongolia", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "Thailand", "leader_name": "King", "government_type": "monarchy"},
        {"name": "British India", "leader_name": "Viceroy", "government_type": "monarchy"},
        {"name": "Afghanistan", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Iran", "leader_name": "Shah", "government_type": "monarchy"},
        {"name": "Iraq", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Saudi Arabia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Turkey", "leader_name": "President", "government_type": "republic"},
        {"name": "Nazi Germany", "leader_name": "Führer", "government_type": "dictatorship"},
        {"name": "Italy", "leader_name": "Duce", "government_type": "dictatorship"},
        {"name": "United Kingdom", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "France", "leader_name": "President", "government_type": "republic"},
        {"name": "Soviet Union", "leader_name": "General Secretary", "government_type": "dictatorship"},
        {"name": "Poland", "leader_name": "President", "government_type": "republic"},
        {"name": "Netherlands", "leader_name": "Queen", "government_type": "monarchy"},
        {"name": "Belgium", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Luxembourg", "leader_name": "Grand Duke", "government_type": "monarchy"},
        {"name": "Denmark", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Norway", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Sweden", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Finland", "leader_name": "President", "government_type": "republic"},
        {"name": "Switzerland", "leader_name": "President", "government_type": "republic"},
        {"name": "Spain", "leader_name": "Caudillo", "government_type": "dictatorship"},
        {"name": "Portugal", "leader_name": "Prime Minister", "government_type": "dictatorship"},
        {"name": "Austria", "leader_name": "Chancellor", "government_type": "dictatorship"},
        {"name": "Czechoslovakia", "leader_name": "President", "government_type": "republic"},
        {"name": "Hungary", "leader_name": "Regent", "government_type": "monarchy"},
        {"name": "Romania", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Bulgaria", "leader_name": "Tsar", "government_type": "monarchy"},
        {"name": "Greece", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Yugoslavia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "United States", "leader_name": "President", "government_type": "republic"},
        {"name": "Canada", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Mexico", "leader_name": "President", "government_type": "republic"},
        {"name": "Cuba", "leader_name": "President", "government_type": "republic"},
        {"name": "Brazil", "leader_name": "President", "government_type": "republic"},
        {"name": "Argentina", "leader_name": "President", "government_type": "republic"},
        {"name": "Chile", "leader_name": "President", "government_type": "republic"},
        {"name": "Colombia", "leader_name": "President", "government_type": "republic"},
        {"name": "Peru", "leader_name": "President", "government_type": "republic"},
        {"name": "Egypt", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Libya", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Ethiopia", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "South Africa", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Australia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "New Zealand", "leader_name": "Prime Minister", "government_type": "monarchy"},
    ],
    "cold_war": [
        {"name": "People's Republic of China", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "Republic of China", "leader_name": "President", "government_type": "republic"},
        {"name": "Japan", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "North Korea", "leader_name": "Supreme Leader", "government_type": "dictatorship"},
        {"name": "South Korea", "leader_name": "President", "government_type": "republic"},
        {"name": "Mongolia", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "North Vietnam", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "South Vietnam", "leader_name": "President", "government_type": "republic"},
        {"name": "Laos", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Cambodia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Thailand", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Myanmar", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Malaysia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Singapore", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Indonesia", "leader_name": "President", "government_type": "republic"},
        {"name": "Philippines", "leader_name": "President", "government_type": "republic"},
        {"name": "India", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Pakistan", "leader_name": "President", "government_type": "republic"},
        {"name": "Bangladesh", "leader_name": "President", "government_type": "republic"},
        {"name": "Nepal", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Sri Lanka", "leader_name": "President", "government_type": "republic"},
        {"name": "Afghanistan", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Iran", "leader_name": "Shah", "government_type": "monarchy"},
        {"name": "Iraq", "leader_name": "President", "government_type": "republic"},
        {"name": "Syria", "leader_name": "President", "government_type": "republic"},
        {"name": "Jordan", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Lebanon", "leader_name": "President", "government_type": "republic"},
        {"name": "Israel", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Saudi Arabia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Kuwait", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "Qatar", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "Bahrain", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "United Arab Emirates", "leader_name": "President", "government_type": "monarchy"},
        {"name": "Oman", "leader_name": "Sultan", "government_type": "monarchy"},
        {"name": "North Yemen", "leader_name": "President", "government_type": "republic"},
        {"name": "South Yemen", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Soviet Union", "leader_name": "General Secretary", "government_type": "dictatorship"},
        {"name": "East Germany", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "West Germany", "leader_name": "Chancellor", "government_type": "republic"},
        {"name": "United Kingdom", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "France", "leader_name": "President", "government_type": "republic"},
        {"name": "Italy", "leader_name": "President", "government_type": "republic"},
        {"name": "Spain", "leader_name": "Caudillo", "government_type": "dictatorship"},
        {"name": "Portugal", "leader_name": "Prime Minister", "government_type": "dictatorship"},
        {"name": "Netherlands", "leader_name": "Queen", "government_type": "monarchy"},
        {"name": "Belgium", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Luxembourg", "leader_name": "Grand Duke", "government_type": "monarchy"},
        {"name": "Switzerland", "leader_name": "President", "government_type": "republic"},
        {"name": "Denmark", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Norway", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Sweden", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Finland", "leader_name": "President", "government_type": "republic"},
        {"name": "Ireland", "leader_name": "President", "government_type": "republic"},
        {"name": "Austria", "leader_name": "Chancellor", "government_type": "republic"},
        {"name": "Poland", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "Czechoslovakia", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Hungary", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Romania", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Bulgaria", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "Albania", "leader_name": "Chairman", "government_type": "dictatorship"},
        {"name": "Yugoslavia", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Greece", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Turkey", "leader_name": "President", "government_type": "republic"},
        {"name": "United States", "leader_name": "President", "government_type": "republic"},
        {"name": "Canada", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Mexico", "leader_name": "President", "government_type": "republic"},
        {"name": "Cuba", "leader_name": "Prime Minister", "government_type": "dictatorship"},
        {"name": "Brazil", "leader_name": "President", "government_type": "republic"},
        {"name": "Argentina", "leader_name": "President", "government_type": "republic"},
        {"name": "Chile", "leader_name": "President", "government_type": "republic"},
        {"name": "Colombia", "leader_name": "President", "government_type": "republic"},
        {"name": "Peru", "leader_name": "President", "government_type": "republic"},
        {"name": "Venezuela", "leader_name": "President", "government_type": "republic"},
        {"name": "Bolivia", "leader_name": "President", "government_type": "republic"},
        {"name": "Paraguay", "leader_name": "President", "government_type": "republic"},
        {"name": "Uruguay", "leader_name": "President", "government_type": "republic"},
        {"name": "Ecuador", "leader_name": "President", "government_type": "republic"},
        {"name": "Egypt", "leader_name": "President", "government_type": "republic"},
        {"name": "Libya", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Algeria", "leader_name": "President", "government_type": "republic"},
        {"name": "Morocco", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Tunisia", "leader_name": "President", "government_type": "republic"},
        {"name": "Nigeria", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Ethiopia", "leader_name": "Emperor", "government_type": "monarchy"},
        {"name": "Kenya", "leader_name": "President", "government_type": "republic"},
        {"name": "Sudan", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "South Africa", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Tanzania", "leader_name": "President", "government_type": "republic"},
        {"name": "Uganda", "leader_name": "President", "government_type": "republic"},
        {"name": "Zambia", "leader_name": "President", "government_type": "republic"},
        {"name": "Zimbabwe", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Angola", "leader_name": "President", "government_type": "republic"},
        {"name": "Mozambique", "leader_name": "President", "government_type": "republic"},
        {"name": "Australia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "New Zealand", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Papua New Guinea", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Fiji", "leader_name": "Prime Minister", "government_type": "monarchy"},
    ],
    "modern": [
        {"name": "China", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "India", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Japan", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Indonesia", "leader_name": "President", "government_type": "republic"},
        {"name": "Saudi Arabia", "leader_name": "King", "government_type": "monarchy"},
        {"name": "United Arab Emirates", "leader_name": "President", "government_type": "monarchy"},
        {"name": "Turkey", "leader_name": "President", "government_type": "republic"},
        {"name": "Iran", "leader_name": "Supreme Leader", "government_type": "theocracy"},
        {"name": "Israel", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Pakistan", "leader_name": "President", "government_type": "republic"},
        {"name": "Malaysia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Singapore", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Thailand", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Vietnam", "leader_name": "General Secretary", "government_type": "dictatorship"},
        {"name": "Philippines", "leader_name": "President", "government_type": "republic"},
        {"name": "Iraq", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Syria", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Jordan", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Lebanon", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Qatar", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "Kuwait", "leader_name": "Emir", "government_type": "monarchy"},
        {"name": "Oman", "leader_name": "Sultan", "government_type": "monarchy"},
        {"name": "Bahrain", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Afghanistan", "leader_name": "Supreme Leader", "government_type": "theocracy"},
        {"name": "North Korea", "leader_name": "Supreme Leader", "government_type": "dictatorship"},
        {"name": "South Korea", "leader_name": "President", "government_type": "republic"},
        {"name": "Bangladesh", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Kazakhstan", "leader_name": "President", "government_type": "republic"},
        {"name": "Uzbekistan", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Azerbaijan", "leader_name": "President", "government_type": "republic"},
        {"name": "Georgia", "leader_name": "President", "government_type": "republic"},
        {"name": "Armenia", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Tajikistan", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Kyrgyzstan", "leader_name": "President", "government_type": "republic"},
        {"name": "Sri Lanka", "leader_name": "President", "government_type": "republic"},
        {"name": "Nepal", "leader_name": "President", "government_type": "republic"},
        {"name": "Maldives", "leader_name": "President", "government_type": "republic"},
        {"name": "Germany", "leader_name": "Chancellor", "government_type": "republic"},
        {"name": "France", "leader_name": "President", "government_type": "republic"},
        {"name": "United Kingdom", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Italy", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Spain", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Russia", "leader_name": "President", "government_type": "republic"},
        {"name": "Ukraine", "leader_name": "President", "government_type": "republic"},
        {"name": "Poland", "leader_name": "President", "government_type": "republic"},
        {"name": "Netherlands", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Belgium", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Switzerland", "leader_name": "President", "government_type": "republic"},
        {"name": "Sweden", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Norway", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Denmark", "leader_name": "Queen", "government_type": "monarchy"},
        {"name": "Finland", "leader_name": "President", "government_type": "republic"},
        {"name": "Austria", "leader_name": "Chancellor", "government_type": "republic"},
        {"name": "Portugal", "leader_name": "President", "government_type": "republic"},
        {"name": "Greece", "leader_name": "President", "government_type": "republic"},
        {"name": "Czech Republic", "leader_name": "President", "government_type": "republic"},
        {"name": "Hungary", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Romania", "leader_name": "President", "government_type": "republic"},
        {"name": "Bulgaria", "leader_name": "President", "government_type": "republic"},
        {"name": "Ireland", "leader_name": "President", "government_type": "republic"},
        {"name": "Croatia", "leader_name": "President", "government_type": "republic"},
        {"name": "Slovakia", "leader_name": "President", "government_type": "republic"},
        {"name": "Iceland", "leader_name": "President", "government_type": "republic"},
        {"name": "Serbia", "leader_name": "President", "government_type": "republic"},
        {"name": "Belarus", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Latvia", "leader_name": "President", "government_type": "republic"},
        {"name": "Lithuania", "leader_name": "President", "government_type": "republic"},
        {"name": "Estonia", "leader_name": "President", "government_type": "republic"},
        {"name": "Moldova", "leader_name": "President", "government_type": "republic"},
        {"name": "Albania", "leader_name": "President", "government_type": "republic"},
        {"name": "Montenegro", "leader_name": "President", "government_type": "republic"},
        {"name": "Kosovo", "leader_name": "President", "government_type": "republic"},
        {"name": "North Macedonia", "leader_name": "President", "government_type": "republic"},
        {"name": "United States", "leader_name": "President", "government_type": "republic"},
        {"name": "Canada", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Mexico", "leader_name": "President", "government_type": "republic"},
        {"name": "Cuba", "leader_name": "President", "government_type": "dictatorship"},
        {"name": "Dominican Republic", "leader_name": "President", "government_type": "republic"},
        {"name": "Haiti", "leader_name": "President", "government_type": "republic"},
        {"name": "Guatemala", "leader_name": "President", "government_type": "republic"},
        {"name": "Honduras", "leader_name": "President", "government_type": "republic"},
        {"name": "Nicaragua", "leader_name": "President", "government_type": "republic"},
        {"name": "El Salvador", "leader_name": "President", "government_type": "republic"},
        {"name": "Costa Rica", "leader_name": "President", "government_type": "republic"},
        {"name": "Panama", "leader_name": "President", "government_type": "republic"},
        {"name": "Belize", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Puerto Rico", "leader_name": "Governor", "government_type": "republic"},
        {"name": "Brazil", "leader_name": "President", "government_type": "republic"},
        {"name": "Argentina", "leader_name": "President", "government_type": "republic"},
        {"name": "Chile", "leader_name": "President", "government_type": "republic"},
        {"name": "Colombia", "leader_name": "President", "government_type": "republic"},
        {"name": "Peru", "leader_name": "President", "government_type": "republic"},
        {"name": "Venezuela", "leader_name": "President", "government_type": "republic"},
        {"name": "Ecuador", "leader_name": "President", "government_type": "republic"},
        {"name": "Bolivia", "leader_name": "President", "government_type": "republic"},
        {"name": "Paraguay", "leader_name": "President", "government_type": "republic"},
        {"name": "Uruguay", "leader_name": "President", "government_type": "republic"},
        {"name": "Guyana", "leader_name": "President", "government_type": "republic"},
        {"name": "Suriname", "leader_name": "President", "government_type": "republic"},
        {"name": "French Guiana", "leader_name": "Prefect", "government_type": "republic"},
        {"name": "Egypt", "leader_name": "President", "government_type": "republic"},
        {"name": "South Africa", "leader_name": "President", "government_type": "republic"},
        {"name": "Nigeria", "leader_name": "President", "government_type": "republic"},
        {"name": "Ethiopia", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Kenya", "leader_name": "President", "government_type": "republic"},
        {"name": "Morocco", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Algeria", "leader_name": "President", "government_type": "republic"},
        {"name": "Ghana", "leader_name": "President", "government_type": "republic"},
        {"name": "Tanzania", "leader_name": "President", "government_type": "republic"},
        {"name": "Uganda", "leader_name": "President", "government_type": "republic"},
        {"name": "Senegal", "leader_name": "President", "government_type": "republic"},
        {"name": "Tunisia", "leader_name": "President", "government_type": "republic"},
        {"name": "Ivory Coast", "leader_name": "President", "government_type": "republic"},
        {"name": "DR Congo", "leader_name": "President", "government_type": "republic"},
        {"name": "Angola", "leader_name": "President", "government_type": "republic"},
        {"name": "Mozambique", "leader_name": "President", "government_type": "republic"},
        {"name": "Madagascar", "leader_name": "President", "government_type": "republic"},
        {"name": "Cameroon", "leader_name": "President", "government_type": "republic"},
        {"name": "Zimbabwe", "leader_name": "President", "government_type": "republic"},
        {"name": "Zambia", "leader_name": "President", "government_type": "republic"},
        {"name": "Rwanda", "leader_name": "President", "government_type": "republic"},
        {"name": "Burundi", "leader_name": "President", "government_type": "republic"},
        {"name": "South Sudan", "leader_name": "President", "government_type": "republic"},
        {"name": "Sudan", "leader_name": "President", "government_type": "republic"},
        {"name": "Liberia", "leader_name": "President", "government_type": "republic"},
        {"name": "Sierra Leone", "leader_name": "President", "government_type": "republic"},
        {"name": "Gambia", "leader_name": "President", "government_type": "republic"},
        {"name": "Guinea", "leader_name": "President", "government_type": "republic"},
        {"name": "Benin", "leader_name": "President", "government_type": "republic"},
        {"name": "Togo", "leader_name": "President", "government_type": "republic"},
        {"name": "Mali", "leader_name": "President", "government_type": "republic"},
        {"name": "Niger", "leader_name": "President", "government_type": "republic"},
        {"name": "Central African Republic", "leader_name": "President", "government_type": "republic"},
        {"name": "Equatorial Guinea", "leader_name": "President", "government_type": "republic"},
        {"name": "Eswatini", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Lesotho", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Mauritania", "leader_name": "President", "government_type": "republic"},
        {"name": "Australia", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "New Zealand", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Papua New Guinea", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Fiji", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Solomon Islands", "leader_name": "Prime Minister", "government_type": "monarchy"},
        {"name": "Samoa", "leader_name": "Prime Minister", "government_type": "republic"},
        {"name": "Tonga", "leader_name": "King", "government_type": "monarchy"},
        {"name": "Micronesia", "leader_name": "President", "government_type": "republic"},
        {"name": "Palau", "leader_name": "President", "government_type": "republic"},
        {"name": "Kiribati", "leader_name": "President", "government_type": "republic"},
        {"name": "Marshall Islands", "leader_name": "President", "government_type": "republic"},
        {"name": "Nauru", "leader_name": "President", "government_type": "republic"},
    ],
}


@router.post("/worlds/{world_id}/countries/")
async def admin_bulk_create_countries(world_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    world = await db.get(World, world_id)
    if not world:
        raise HTTPException(status_code=404, detail="World not found")

    existing = await db.execute(select(func.count()).select_from(Country).where(Country.world_id == world_id))
    if (existing.scalar() or 0) > 0:
        raise HTTPException(status_code=400, detail="World already has countries")

    templates = PREMADE_COUNTRIES.get(world.era, PREMADE_COUNTRIES["modern"])
    created = []
    for t in templates:
        country = Country(
            world_id=world_id,
            name=t["name"],
            leader_name=t["leader_name"],
            government_type=t["government_type"],
        )
        db.add(country)
        await db.flush()
        # Create 5 provinces for each country
        from app.services.game_engine import create_country_provinces
        await create_country_provinces(db, country)
        created.append(t["name"])

    await db.flush()
    return {"ok": True, "count": len(created), "countries": created}
