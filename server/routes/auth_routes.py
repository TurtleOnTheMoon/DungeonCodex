import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from auth import verify_code, create_session, get_current_user
from db import get_mariadb
from models import LoginRequest, LoginResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
_bearer = HTTPBearer()


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, pool=Depends(get_mariadb)):
    logger.debug("Login attempt user_id=%s", body.user_id)

    if pool is None:
        logger.error("Login: MariaDB unavailable")
        raise HTTPException(status_code=503, detail="auth_service_unavailable")

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT access_code_hash, display_name, is_active "
                "FROM users WHERE user_id = %s",
                (body.user_id,),
            )
            row = await cur.fetchone()

    if not row:
        logger.warning("Login failed: unknown user_id=%s", body.user_id)
        raise HTTPException(status_code=401, detail="invalid_credentials")

    code_hash, display_name, is_active = row

    if not is_active:
        logger.warning("Login failed: deactivated account user_id=%s", body.user_id)
        raise HTTPException(status_code=401, detail="account_deactivated")

    if not verify_code(body.access_code, code_hash):
        logger.warning("Login failed: wrong access code user_id=%s", body.user_id)
        raise HTTPException(status_code=401, detail="invalid_credentials")

    token, expires_at = await create_session(body.user_id, pool)
    logger.info("Login successful user_id=%s", body.user_id)

    return LoginResponse(
        session_token=token,
        expires_at=expires_at,
        display_name=display_name,
    )


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    pool=Depends(get_mariadb),
    user_id: str = Depends(get_current_user),
):
    token = credentials.credentials
    logger.info("Logout user_id=%s token_prefix=%s", user_id, token[:8])

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM sessions WHERE token = %s", (token,))

    return {"status": "logged_out"}
