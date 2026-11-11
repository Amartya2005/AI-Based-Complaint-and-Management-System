import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.config import get_settings
from app.core.redis_client import get_redis

settings = get_settings()

_BLACKLIST_PREFIX = "jwt:blacklist:"
# In-process fallback when Redis is not configured: jti -> unix expiry time.
_local_blacklist: dict[str, float] = {}
_local_lock = threading.Lock()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT access token with role and user info embedded."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    )
    to_encode.update({"exp": expire, "jti": uuid.uuid4().hex})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token; raises 401 on failure."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise credentials_exception


def blacklist_token(jti: str, expires_at: Optional[float] = None) -> None:
    """Revoke a token id until it would have expired anyway."""
    if not jti:
        return
    now = time.time()
    ttl = int(max(1, (expires_at or now + settings.REDIS_JWT_BLACKLIST_TTL) - now))
    client = get_redis()
    if client is not None:
        try:
            client.set(f"{_BLACKLIST_PREFIX}{jti}", "1", ex=ttl)
            return
        except Exception:
            pass  # fall through to the in-process blacklist
    with _local_lock:
        _local_blacklist[jti] = now + ttl
        # opportunistic cleanup of expired entries
        for key in [k for k, exp in _local_blacklist.items() if exp < now]:
            _local_blacklist.pop(key, None)


def is_token_blacklisted(jti: Optional[str]) -> bool:
    if not jti:
        return False
    client = get_redis()
    if client is not None:
        try:
            if client.exists(f"{_BLACKLIST_PREFIX}{jti}"):
                return True
        except Exception:
            pass
    with _local_lock:
        expiry = _local_blacklist.get(jti)
    return expiry is not None and expiry > time.time()
