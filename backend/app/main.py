"""Empire of Nations - FastAPI Main Application."""
import time
import asyncio
import logging
from collections import defaultdict
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings, setup_logging
from app.core.database import engine, Base, async_session
from app.api.auth import router as auth_router
from app.api.game import router as game_router
from app.api.admin import router as admin_router
from app.api.battle import router as battle_router
from app.core.websocket_manager import manager

settings = get_settings()
setup_logging()
logger = logging.getLogger("eon")

# ─── Background Scheduler for Auto Turn Advance ───
_scheduler_task = None

async def auto_advance_turns():
    """Background task that advances turns every 5 minutes for all active worlds"""
    while True:
        try:
            await asyncio.sleep(300)  # Every 5 minutes
            async with async_session() as db:
                from sqlalchemy import select
                from app.models.game import World
                from app.services.game_engine import advance_world
                
                result = await db.execute(select(World))
                worlds = result.scalars().all()
                for world in worlds:
                    try:
                        await advance_world(db, world)
                        await db.commit()
                        logger.info(f"Auto-advanced turn for world {world.name} (turn {world.turn})")
                    except Exception as e:
                        logger.error(f"Failed to advance world {world.id}: {e}")
                        await db.rollback()
        except Exception as e:
            logger.error(f"Scheduler error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler_task
    logger.info("Starting Empire of Nations API v3.0.0")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")
    
    # Start auto-advance scheduler (disabled for now to avoid DB issues)
    # _scheduler_task = asyncio.create_task(auto_advance_turns())
    logger.info("Auto-advance scheduler disabled (use admin panel to advance turns)")
    
    yield
    
    # Stop scheduler
    if _scheduler_task:
        _scheduler_task.cancel()
    await engine.dispose()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Empire of Nations API",
    description="Backend API for the Empire of Nations strategy game",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


# ─── In-memory rate limiter ───
_rate_store: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def rate_limit_and_security_headers(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    # Rate limiting (skip for admin endpoints - already auth-protected)
    path = request.url.path
    is_auth_endpoint = path.startswith("/api/v1/auth/")
    is_admin_endpoint = path.startswith("/api/v1/admin/")

    if settings.RATE_LIMIT_ENABLED and not is_admin_endpoint:
        limit = settings.RATE_LIMIT_AUTH_PER_MINUTE if is_auth_endpoint else settings.RATE_LIMIT_PER_MINUTE
        key = f"{client_ip}:{'auth' if is_auth_endpoint else 'general'}"

        _rate_store[key] = [t for t in _rate_store[key] if now - t < 60]
        if len(_rate_store[key]) >= limit:
            return Response(
                content='{"detail":"Too many requests. Please try again later."}',
                status_code=429,
                media_type="application/json",
            )
        _rate_store[key].append(now)

    # Request body size limit (1MB)
    if request.method in ("POST", "PUT"):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > 1_048_576:
            return Response(
                content='{"detail":"Request body too large."}',
                status_code=413,
                media_type="application/json",
            )

    # Request timing
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start

    # Log requests
    if request.url.path.startswith("/api/"):
        logger.info(f"{request.method} {request.url.path} {response.status_code} {duration:.3f}s")

    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if not settings.DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response


app.include_router(auth_router)
app.include_router(game_router)
app.include_router(admin_router)
app.include_router(battle_router)


@app.get("/api/healthz/")
async def healthz():
    return {"ok": True, "version": "3.0.0"}


@app.get("/api/")
async def api_status():
    return {
        "name": "Empire of Nations API",
        "version": "3.0.0",
        "endpoints": {
            "auth": "/api/v1/auth/",
            "worlds": "/api/v1/worlds/",
            "countries": "/api/v1/countries/",
            "alliances": "/api/v1/alliances/",
        }
    }


# ─── WebSocket ───
@app.websocket("/ws/{world_id}")
async def websocket_endpoint(websocket: WebSocket, world_id: int):
    await manager.connect(websocket, world_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo or handle messages
    except WebSocketDisconnect:
        manager.disconnect(websocket, world_id)
