"""Battle & Commander REST API."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.game import Country, Commander, Battle, Province
import app.services.game_engine as game_engine
import app.services.battle_engine as battle_engine

router = APIRouter(prefix="/api/v1", tags=["battle"])


# ─── Schemas ───────────────────────────────────────────────
class CommanderCreate(BaseModel):
    name: str
    specialization: str = "ground"  # ground | air | naval
    level: int = 1


class BattleCreate(BaseModel):
    attacker_country_id: int
    defender_country_id: int
    terrain: str = "plains"
    province_id: int = None
    max_ticks: int = 12


class RetreatRequest(BaseModel):
    country_id: int


class DeployRequest(BaseModel):
    country_id: int
    equipment_id: str
    domain: str
    quantity: int
    commander_id: int = None


class UndeployRequest(BaseModel):
    country_id: int
    domain: str
    equipment_id: str


class CommanderAssign(BaseModel):
    country_id: int
    domain: str
    commander_id: int


class TacticRequest(BaseModel):
    country_id: int
    domain: str
    command: str


# ─── Serialization ─────────────────────────────────────────
def _battle_dict(b: Battle):
    return {
        "id": b.id,
        "world_id": b.world_id,
        "attacker_id": b.attacker_id,
        "defender_id": b.defender_id,
        "status": b.status,
        "phase": b.phase,
        "tick": b.tick,
        "terrain": b.terrain,
        "deployment": b.deployment,
        "fronts": b.fronts,
        "events": b.events[-50:],
        "result": b.result,
        "winner_id": b.winner_id,
        "province_id": b.province_id,
        "relation_id": b.relation_id,
        "seed": b.seed,
        "max_ticks": b.max_ticks,
        "logistics": b.logistics or {},
        "orders": (b.orders or [])[-50:],
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "ended_at": b.ended_at.isoformat() if b.ended_at else None,
    }


# ─── Commanders ────────────────────────────────────────────
@router.get("/countries/{country_id}/commanders/")
async def list_commanders(country_id: int, db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Commander).where(Commander.country_id == country_id)
    )).scalars().all()
    return [
        {
            "id": c.id, "country_id": c.country_id, "name": c.name, "level": c.level,
            "specialization": c.specialization, "experience": c.experience,
            "assigned": c.assigned, "capacity": c.capacity,
            "attack_bonus": c.attack_bonus, "defense_bonus": c.defense_bonus,
            "morale_bonus": c.morale_bonus,
        }
        for c in rows
    ]


@router.post("/countries/{country_id}/commanders/")
async def create_commander(
    country_id: int, data: CommanderCreate,
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    country = await game_engine.ensure_ownership(db, country_id, user)
    cost = 1_000_000_000 * data.level
    if (country.treasury or 0) < cost:
        raise HTTPException(status_code=400, detail=f"Not enough treasury (need ${cost:,.0f})")
    country.treasury -= cost
    cmd = Commander(
        country_id=country_id, name=data.name,
        level=data.level, specialization=data.specialization,
    )
    db.add(cmd)
    await db.commit()
    await db.refresh(cmd)
    return {
        "id": cmd.id, "name": cmd.name, "level": cmd.level,
        "specialization": cmd.specialization, "capacity": cmd.capacity,
    }


# ─── Battles ───────────────────────────────────────────────
@router.post("/battles/")
async def start_battle(
    data: BattleCreate, user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    attacker = await game_engine.ensure_ownership(db, data.attacker_country_id, user)
    defender = await db.get(Country, data.defender_country_id)
    if not defender:
        raise HTTPException(status_code=404, detail="Defender country not found")
    if defender.id == attacker.id:
        raise HTTPException(status_code=400, detail="Cannot attack yourself")
    if defender.world_id != attacker.world_id:
        raise HTTPException(status_code=400, detail="Combatants must be in the same world")
    terrain = (data.terrain or "plains").lower()
    if terrain not in battle_engine.VALID_TERRAINS:
        raise HTTPException(status_code=400, detail=f"Unknown terrain '{data.terrain}'")
    # Battlefield province: must exist, belong to the defender, same world.
    # Terrain is derived from the province when one is given.
    province = None
    if data.province_id is not None:
        province = await db.get(Province, data.province_id)
        if not province:
            raise HTTPException(status_code=404, detail="Province not found")
        if province.owner_id != defender.id:
            raise HTTPException(status_code=400, detail="Target province is not held by the defender")
        if province.world_id != attacker.world_id:
            raise HTTPException(status_code=400, detail="Province is in another world")
        terrain = (province.terrain or "plains").lower()
    # One active battle per attacker/defender pair — no duplicates.
    existing = await battle_engine.active_battle_between(db, attacker.id, defender.id)
    if existing:
        raise HTTPException(status_code=409, detail=f"Battle #{existing.id} is already active between these countries")
    # Mobilization is real: the attacker funds the campaign from treasury.
    fee = battle_engine.MOBILIZATION_FEE
    if (attacker.treasury or 0) < fee:
        raise HTTPException(status_code=400, detail=f"Not enough treasury to mobilize (need ${fee:,})")
    attacker.treasury -= fee
    try:
        battle = await battle_engine.create_battle(
            db, attacker, defender, terrain,
            province=province, max_ticks=data.max_ticks or battle_engine.MAX_TICKS)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # If the defender is AI controlled, it mobilizes a defensive army automatically.
    if battle_engine.is_ai_country(defender):
        battle = await battle_engine.mobilize_defense(db, battle, defender)
    return _battle_dict(battle)


@router.get("/battles/")
async def list_battles(
    country_id: int = None, status: str = None,
    db: AsyncSession = Depends(get_db),
):
    if country_id:
        rows = await battle_engine.get_country_battles(db, country_id, status)
    else:
        q = select(Battle)
        if status:
            q = q.where(Battle.status == status)
        q = q.order_by(Battle.id.desc())
        rows = (await db.execute(q)).scalars().all()
    return [_battle_dict(b) for b in rows]


@router.get("/battles/{battle_id}/")
async def get_battle(battle_id: int, db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    return _battle_dict(b)


@router.post("/battles/{battle_id}/deploy")
async def deploy_unit(battle_id: int, data: DeployRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    await game_engine.ensure_ownership(db, data.country_id, user)
    if data.country_id not in (b.attacker_id, b.defender_id):
        raise HTTPException(status_code=403, detail="Country is not part of this battle")
    if b.status != "deployment":
        raise HTTPException(status_code=400, detail="Battle already started")
    try:
        b = await battle_engine.deploy_unit(
            db, b, data.country_id, data.equipment_id, data.domain,
            data.quantity, data.commander_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/undeploy")
async def undeploy_unit(battle_id: int, data: UndeployRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    await game_engine.ensure_ownership(db, data.country_id, user)
    if data.country_id not in (b.attacker_id, b.defender_id):
        raise HTTPException(status_code=403, detail="Country is not part of this battle")
    try:
        b = await battle_engine.undeploy_unit(db, b, data.country_id, data.domain, data.equipment_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/assign-commander")
async def assign_commander(battle_id: int, data: CommanderAssign, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    await game_engine.ensure_ownership(db, data.country_id, user)
    if data.country_id not in (b.attacker_id, b.defender_id):
        raise HTTPException(status_code=403, detail="Country is not part of this battle")
    try:
        b = await battle_engine.assign_commander(db, b, data.country_id, data.domain, data.commander_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/command")
async def issue_command(battle_id: int, data: TacticRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    await game_engine.ensure_ownership(db, data.country_id, user)
    if data.country_id not in (b.attacker_id, b.defender_id):
        raise HTTPException(status_code=403, detail="Country is not part of this battle")
    try:
        b = await battle_engine.set_tactic(db, b, data.country_id, data.domain, data.command)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/advance/")
async def advance(battle_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    if not user.is_superuser:
        allowed = False
        for participant_id in (b.attacker_id, b.defender_id):
            participant = await db.get(Country, participant_id)
            if participant is not None and participant.owner_id == user.id:
                allowed = True
                break
        if not allowed:
            raise HTTPException(status_code=403, detail="Not your battle")
    try:
        b = await battle_engine.advance_battle(db, b)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/retreat")
async def retreat(battle_id: int, data: RetreatRequest, user: User = Depends(get_current_user),
                  db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    await game_engine.ensure_ownership(db, data.country_id, user)
    if data.country_id not in (b.attacker_id, b.defender_id):
        raise HTTPException(status_code=403, detail="Country is not part of this battle")
    try:
        b = await battle_engine.retreat_battle(db, b, data.country_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.post("/battles/{battle_id}/cancel")
async def cancel(battle_id: int, user: User = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    attacker = await db.get(Country, b.attacker_id)
    if not user.is_superuser and (attacker is None or attacker.owner_id != user.id):
        raise HTTPException(status_code=403, detail="Only the attacker or an admin can cancel")
    try:
        b = await battle_engine.cancel_battle(db, b)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _battle_dict(b)


@router.get("/battles/{battle_id}/events")
async def battle_events(battle_id: int, skip: int = 0, limit: int = 100,
                        db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    events = b.events or []
    total = len(events)
    return {"items": events[skip:skip + limit], "total": total, "skip": skip, "limit": limit}


@router.get("/battles/{battle_id}/report")
async def battle_report(battle_id: int, db: AsyncSession = Depends(get_db)):
    b = await battle_engine.get_battle(db, battle_id)
    if not b:
        raise HTTPException(status_code=404, detail="Battle not found")
    return await battle_engine.get_battle_report(db, b)
