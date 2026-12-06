"""
Authentication:
- Customers: anonymous guest sessions (JWT with session_token, no email/password)
- Admin: temporary ADMIN_CODE from environment (short-lived JWT, never stored in DB)
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import secrets
import hashlib
import time

from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User

bearer = HTTPBearer(auto_error=False)
settings = get_settings()

# In-memory rate limit for admin code attempts (IP -> list of timestamps)
_admin_attempts: dict[str, list[float]] = {}
_ADMIN_MAX_ATTEMPTS = 5
_ADMIN_WINDOW_SECONDS = 300  # 5 minutes


def _rate_limit_admin(ip: str) -> None:
    now = time.time()
    attempts = _admin_attempts.get(ip, [])
    attempts = [t for t in attempts if now - t < _ADMIN_WINDOW_SECONDS]
    if len(attempts) >= _ADMIN_MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
    _admin_attempts[ip] = attempts


def _record_admin_fail(ip: str) -> None:
    now = time.time()
    attempts = _admin_attempts.get(ip, [])
    attempts.append(now)
    _admin_attempts[ip] = attempts


def create_guest_token(user_id: int, session_token: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=settings.GUEST_JWT_EXPIRE_HOURS)
    payload = {
        "sub": str(user_id),
        "sid": session_token,
        "role": "guest",
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_admin_token() -> str:
    expire = datetime.utcnow() + timedelta(hours=settings.ADMIN_JWT_EXPIRE_HOURS)
    payload = {
        "sub": "admin",
        "role": "admin",
        "jti": secrets.token_hex(16),
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired session")


async def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve guest user from JWT. Creates nothing — guest must already exist."""
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(creds.credentials)
    if payload.get("role") == "admin":
        raise HTTPException(status_code=403, detail="Admin token cannot be used for customer endpoints")
    user_id = int(payload.get("sub", 0))
    sid = payload.get("sid", "")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or user.session_token != sid:
        raise HTTPException(status_code=401, detail="Session invalid or expired")
    if user.is_suspended:
        raise HTTPException(status_code=403, detail="Session suspended")
    return user


async def get_optional_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    if not creds:
        return None
    try:
        return await get_current_user(creds, db)
    except HTTPException:
        return None


async def require_admin(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> dict:
    """Validate short-lived admin JWT. No DB user required."""
    if not creds:
        raise HTTPException(status_code=401, detail="Admin authentication required")
    payload = decode_token(creds.credentials)
    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return payload


def verify_admin_code(submitted: str, ip: str) -> bool:
    """Constant-time compare against ADMIN_CODE from environment. Rate-limited."""
    if not settings.ADMIN_CODE:
        raise HTTPException(
            status_code=503,
            detail="Admin login is not configured. Set ADMIN_CODE in server environment variables.",
        )
    _rate_limit_admin(ip)
    expected = settings.ADMIN_CODE.encode("utf-8")
    got = (submitted or "").encode("utf-8")
    # Pad to same length for compare_digest safety (still doesn't leak length meaningfully for codes)
    ok = secrets.compare_digest(
        hashlib.sha256(got).digest(),
        hashlib.sha256(expected).digest(),
    ) and len(got) == len(expected) and secrets.compare_digest(got, expected)
    if not ok:
        # Prefer true constant-time equality
        ok = secrets.compare_digest(got, expected) if len(got) == len(expected) else False
    if not ok:
        _record_admin_fail(ip)
        raise HTTPException(status_code=401, detail="Invalid admin code")
    return True


def new_session_token() -> str:
    return secrets.token_urlsafe(32)
