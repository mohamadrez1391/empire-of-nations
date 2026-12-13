"""Authentication API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta, timezone
from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    decode_token, get_current_user, get_current_superuser,
)
from app.core.config import get_settings
from app.models.user import User
from app.models.game import Country, World, Building
from app.services.game_engine import BUILDING_CATALOG
from app.schemas.schemas import (
    UserCreate, UserLogin, TokenResponse, UserOut, RefreshRequest,
    UserProfileUpdate, PasswordChangeRequest, UserStatsOut, UserAdminOut,
    PaginatedResponse, InfraBreakdownItem, UserCountryStats,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
settings = get_settings()


@router.post("/register/", response_model=UserOut, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(User).where((User.username == data.username) | (User.email == data.email))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Account already exists")
    user = User(
        username=data.username.strip(),
        email=data.email.strip().lower(),
        hashed_password=hash_password(data.password),
        display_name=(data.display_name or data.username).strip(),
        language=data.language,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


@router.post("/login/", response_model=TokenResponse)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == data.username.strip()))
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    user.last_login = datetime.now(timezone.utc)

    access = create_access_token(
        {"sub": str(user.id), "type": "access"},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh = create_refresh_token(
        {"sub": str(user.id)},
        expires_delta=timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    return TokenResponse(access=access, refresh=refresh)


@router.post("/refresh/", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(data.refresh, expected_type="refresh")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or disabled")
    access = create_access_token(
        {"sub": str(user.id), "type": "access"},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh = create_refresh_token(
        {"sub": str(user.id)},
        expires_delta=timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    return TokenResponse(access=access, refresh=refresh)


@router.get("/me/", response_model=UserOut)
async def get_me(user: User = Depends(get_current_user)):
    return user


@router.put("/me/", response_model=UserOut)
async def update_me(data: UserProfileUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if data.display_name is not None:
        user.display_name = data.display_name.strip()
    if data.language is not None:
        user.language = data.language
    await db.flush()
    await db.refresh(user)
    return user


@router.post("/me/password/")
async def change_password(data: PasswordChangeRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not verify_password(data.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.hashed_password = hash_password(data.new_password)
    await db.flush()
    return {"ok": True, "message": "Password changed successfully"}


@router.get("/me/stats/", response_model=UserStatsOut)
async def get_user_stats(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    countries = await db.execute(select(Country).where(Country.owner_id == user.id))
    country_list = countries.scalars().all()
    country_ids = [c.id for c in country_list]
    world_ids = set(c.world_id for c in country_list)
    total_wars = sum(1 for c in country_list if c.at_war)
    total_treasury = sum(c.treasury for c in country_list)
    total_military = sum(c.military_power for c in country_list)
    total_population = sum(c.population for c in country_list)
    total_gdp = sum(c.gdp for c in country_list)
    avg_approval = (sum(c.public_approval for c in country_list) / len(country_list)) if country_list else 0

    breakdown_acc: dict[str, dict] = {}
    total_infra = 0
    infra_income = 0.0
    if country_ids:
        bres = await db.execute(select(Building).where(Building.country_id.in_(country_ids)))
        for b in bres.scalars().all():
            info = BUILDING_CATALOG.get(b.kind, {})
            cat = info.get("category", "income")
            bucket = "economy" if cat == "income" else ("social" if cat == "welfare" else "military")
            acc = breakdown_acc.setdefault(bucket, {"count": 0, "daily_income": 0.0, "approval": 0.0})
            qty = b.quantity or 1
            acc["count"] += qty
            acc["daily_income"] += info.get("daily_income", 0) * qty
            acc["approval"] += info.get("approval", 0) * qty
            total_infra += qty
            infra_income += info.get("daily_income", 0) * qty

    CATEGORY_META = {
        "economy": ("Economy", "🏦"),
        "military": ("Military", "🛡️"),
        "social": ("Social", "🏘️"),
    }
    infra_breakdown = [
        InfraBreakdownItem(
            category=bucket,
            name=CATEGORY_META.get(bucket, (bucket, "🏗️"))[0],
            icon=CATEGORY_META.get(bucket, (bucket, "🏗️"))[1],
            count=acc["count"],
            daily_income=acc["daily_income"],
            approval=acc["approval"],
        )
        for bucket, acc in breakdown_acc.items()
    ]

    return UserStatsOut(
        total_countries=len(country_list),
        total_worlds=len(world_ids),
        total_wars=total_wars,
        total_research=len(country_list),
        total_infra=total_infra,
        total_treasury=total_treasury,
        infra_daily_income=infra_income,
        total_military=total_military,
        total_population=total_population,
        total_gdp=total_gdp,
        avg_approval=avg_approval,
        infra_breakdown=infra_breakdown,
        countries=[UserCountryStats(
            id=c.id, name=c.name, treasury=c.treasury, military_power=c.military_power,
            population=c.population, public_approval=c.public_approval, at_war=c.at_war,
        ) for c in country_list],
    )


@router.put("/me/language/")
async def update_language(lang: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if lang not in ("en", "fa"):
        raise HTTPException(status_code=400, detail="Language must be 'en' or 'fa'")
    user.language = lang
    await db.flush()
    return {"ok": True, "language": lang}


# ─── Admin Endpoints ───
@router.get("/users/", response_model=PaginatedResponse[UserAdminOut])
async def list_users(
    skip: int = 0, limit: int = 50, search: str = "",
    user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)
):
    q = select(User)
    count_q = select(func.count()).select_from(User)
    if search:
        like = f"%{search}%"
        q = q.where((User.username.ilike(like)) | (User.email.ilike(like)) | (User.display_name.ilike(like)))
        count_q = count_q.where((User.username.ilike(like)) | (User.email.ilike(like)) | (User.display_name.ilike(like)))
    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(q.order_by(User.id.desc()).offset(skip).limit(limit))
    return PaginatedResponse(items=result.scalars().all(), total=total, skip=skip, limit=limit)


@router.get("/users/{user_id}/", response_model=UserAdminOut)
async def get_user(user_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    return target


@router.put("/users/{user_id}/superuser/")
async def toggle_superuser(user_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.is_superuser = not target.is_superuser
    await db.flush()
    return {"ok": True, "is_superuser": target.is_superuser}


@router.put("/users/{user_id}/active/")
async def toggle_active(user_id: int, user: User = Depends(get_current_superuser), db: AsyncSession = Depends(get_db)):
    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.is_active = not target.is_active
    await db.flush()
    return {"ok": True, "is_active": target.is_active}
