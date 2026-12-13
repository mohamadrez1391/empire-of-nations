"""Authentication and security utilities."""
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import hashlib
import hmac
import base64
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User

settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login/")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_django_password(plain: str, hashed: str) -> bool:
    """Verify Django PBKDF2 password hash"""
    try:
        # Django format: algorithm$iterations$salt$hash
        parts = hashed.split('$')
        if len(parts) != 4:
            return False
        algorithm = parts[0]  # e.g. pbkdf2_sha256
        iterations = int(parts[1])
        salt = parts[2]
        stored_hash = parts[3]

        if algorithm == 'pbkdf2_sha256':
            dk = hashlib.pbkdf2_hmac('sha256', plain.encode(), salt.encode(), iterations)
            return hmac.compare_digest(dk.hex(), stored_hash)
        return False
    except Exception:
        return False


def verify_password(plain: str, hashed: str) -> bool:
    """Verify password - supports both bcrypt and Django PBKDF2"""
    if hashed.startswith('$2b$') or hashed.startswith('$2a$'):
        # bcrypt hash
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    elif '$' in hashed and 'pbkdf2' in hashed:
        # Django PBKDF2 hash
        return verify_django_password(plain, hashed)
    else:
        # Try bcrypt as fallback
        try:
            return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
        except Exception:
            return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != expected_type:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        return payload
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    from app.models.user import User
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    return user


async def get_current_superuser(user: User = Depends(get_current_user)):
    if not user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


from fastapi.security import OAuth2PasswordBearer as _OAuth2Optional

_optional_oauth2_scheme = _OAuth2Optional(tokenUrl="/api/v1/auth/login/", auto_error=False)


async def get_optional_user(token: str = Depends(_optional_oauth2_scheme),
                            db: AsyncSession = Depends(get_db)):
    """Authenticated user or None. Used by fog-of-war endpoints that serve
    public headlines to everyone but exact internals only to owners/admins."""
    if not token:
        return None
    try:
        payload = decode_token(token, expected_type="access")
    except HTTPException:
        return None
    user_id = payload.get("sub")
    if user_id is None:
        return None
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        return None
    return user
