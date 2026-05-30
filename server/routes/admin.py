import logging
from fastapi import APIRouter, Depends, HTTPException
from auth import require_admin, generate_access_code, hash_code
from db import get_mariadb
from models import CreateUserRequest, CreateUserResponse, UserRecord

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/users/create", response_model=CreateUserResponse)
async def create_user(
    body: CreateUserRequest,
    pool=Depends(get_mariadb),
    _=Depends(require_admin),
):
    logger.debug("Admin: create_user user_id=%s display_name=%s", body.user_id, body.display_name)

    if pool is None:
        logger.error("Admin create_user: MariaDB unavailable")
        raise HTTPException(status_code=503, detail="database_unavailable")

    code = generate_access_code()

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT user_id FROM users WHERE user_id = %s",
                (body.user_id,),
            )
            if await cur.fetchone():
                logger.warning("Admin create_user: user_id already exists user_id=%s", body.user_id)
                raise HTTPException(status_code=409, detail="user_id_already_exists")

            await cur.execute(
                "INSERT INTO users (user_id, access_code_hash, display_name) VALUES (%s, %s, %s)",
                (body.user_id, hash_code(code), body.display_name),
            )

    logger.info("Admin: user created user_id=%s", body.user_id)
    return CreateUserResponse(
        user_id=body.user_id,
        access_code=code,
        message="Share these credentials with the player. The access code cannot be retrieved again.",
    )


@router.get("/users", response_model=list[UserRecord])
async def list_users(
    pool=Depends(get_mariadb),
    _=Depends(require_admin),
):
    logger.debug("Admin: list_users")

    if pool is None:
        raise HTTPException(status_code=503, detail="database_unavailable")

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT user_id, display_name, created_at, last_seen_at, is_active "
                "FROM users ORDER BY created_at DESC"
            )
            rows = await cur.fetchall()

    logger.debug("Admin: list_users returned %d users", len(rows))
    return [
        UserRecord(
            user_id=r[0],
            display_name=r[1],
            created_at=r[2],
            last_seen_at=r[3],
            is_active=bool(r[4]),
        )
        for r in rows
    ]


@router.patch("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    pool=Depends(get_mariadb),
    _=Depends(require_admin),
):
    logger.info("Admin: deactivating user_id=%s", user_id)

    if pool is None:
        raise HTTPException(status_code=503, detail="database_unavailable")

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE users SET is_active = FALSE WHERE user_id = %s",
                (user_id,),
            )
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="user_not_found")

    return {"user_id": user_id, "status": "deactivated"}


@router.delete("/users/{user_id}/sessions")
async def revoke_sessions(
    user_id: str,
    pool=Depends(get_mariadb),
    _=Depends(require_admin),
):
    logger.info("Admin: revoking all sessions for user_id=%s", user_id)

    if pool is None:
        raise HTTPException(status_code=503, detail="database_unavailable")

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))
            count = cur.rowcount

    logger.info("Admin: revoked %d sessions for user_id=%s", count, user_id)
    return {"user_id": user_id, "sessions_revoked": count}
