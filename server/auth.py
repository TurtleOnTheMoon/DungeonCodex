import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import aiomysql
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings
from db import get_mariadb

logger = logging.getLogger(__name__)
_bearer = HTTPBearer()

# Characters excluded: 0, O, 1, I, L, 8, 9 — visually ambiguous on e-ink
_CODE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # noqa: RUF001


# ── Access code helpers ───────────────────────────────────────────────────────

def generate_access_code() -> str:
    raw = "".join(secrets.choice(_CODE_CHARS) for _ in range(8))
    code = f"{raw[:4]}-{raw[4:]}"
    logger.debug("Generated access code (masked): %s-****", raw[:4])
    return code


def hash_code(plain: str) -> str:
    hashed = bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()
    logger.debug("Access code hashed successfully")
    return hashed


def verify_code(plain: str, hashed: str) -> bool:
    result = bcrypt.checkpw(plain.encode(), hashed.encode())
    logger.debug("verify_code result=%s", result)
    return result


def generate_session_token() -> str:
    token = str(uuid.uuid4())
    logger.debug("Generated session token prefix=%s", token[:8])
    return token


# ── Admin key guard ───────────────────────────────────────────────────────────

def require_admin(x_admin_key: str = Header(...)):
    logger.debug("Admin key check")
    if x_admin_key != settings.admin_key:
        logger.warning("Invalid admin key presented")
        raise HTTPException(status_code=403, detail="forbidden")


# ── Session validation ────────────────────────────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    pool: aiomysql.Pool | None = Depends(get_mariadb),
) -> str:
    token = credentials.credentials
    logger.debug("Validating session token prefix=%s", token[:8])

    if pool is None:
        logger.error("MariaDB unavailable — cannot validate session")
        raise HTTPException(status_code=503, detail="auth_service_unavailable")

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT s.user_id, u.is_active
                FROM sessions s
                JOIN users u ON s.user_id = u.user_id
                WHERE s.token = %s AND s.expires_at > NOW()
                """,
                (token,),
            )
            row = await cur.fetchone()

    if not row:
        logger.warning("Session not found or expired for token prefix=%s", token[:8])
        raise HTTPException(status_code=401, detail="invalid_session")

    user_id, is_active = row
    if not is_active:
        logger.warning("Deactivated user attempted access user_id=%s", user_id)
        raise HTTPException(status_code=401, detail="account_deactivated")

    logger.debug("Session valid user_id=%s", user_id)

    # Update last_seen_at
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET last_seen_at = NOW() WHERE user_id = %s",
                (user_id,),
            )

    return user_id


# ── Login helper ──────────────────────────────────────────────────────────────

async def create_session(user_id: str, pool: aiomysql.Pool) -> tuple[str, datetime]:
    token = generate_session_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.session_expiry_days)

    logger.debug("Creating session user_id=%s expires_at=%s", user_id, expires_at.isoformat())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO sessions (token, user_id, expires_at) VALUES (%s, %s, %s)",
                (token, user_id, expires_at),
            )

    logger.info("Session created user_id=%s", user_id)
    return token, expires_at
