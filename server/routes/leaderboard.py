import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from auth import get_current_user
from db import get_mariadb
from models import ScoreSubmission, ScoreRecord, LeaderboardResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])

_UNAVAILABLE = LeaderboardResponse(
    available=False, message="Leaderboard temporarily unavailable"
)


def _compute_score(sub: ScoreSubmission) -> int:
    multipliers = {"wizard": 1.10, "rogue": 1.05}
    multiplier = multipliers.get(sub.class_name.lower(), 1.0)
    raw = (
        sub.floor_reached * 1_000
        + sub.enemies_killed * 25
        + sub.boss_kills * 500
        + sub.gold_collected
        + sub.turns_survived * 2
    )
    return int(raw * multiplier)


@router.post("/submit")
async def submit_score(
    body: ScoreSubmission,
    user_id: str = Depends(get_current_user),
    pool=Depends(get_mariadb),
):
    logger.debug(
        "Score submission user_id=%s floor=%d class=%s locale=%s",
        user_id, body.floor_reached, body.class_name, body.locale,
    )

    if pool is None:
        logger.warning("Score submission skipped — MariaDB unavailable")
        raise HTTPException(status_code=503, detail="leaderboard_unavailable")

    score = _compute_score(body)
    logger.debug("Computed score=%d for user_id=%s", score, user_id)

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO leaderboard
                    (user_id, player_name, locale, race, class, score, floor_reached,
                     enemies_killed, boss_kills, gold_collected, turns_survived,
                     death_cause, run_duration_s)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    user_id, body.player_name, body.locale, body.race,
                    body.class_name, score, body.floor_reached,
                    body.enemies_killed, body.boss_kills, body.gold_collected,
                    body.turns_survived, body.death_cause, body.run_duration_s,
                ),
            )

    logger.info(
        "Score submitted user_id=%s score=%d floor=%d", user_id, score, body.floor_reached
    )
    return {"score": score, "status": "submitted"}


@router.get("/top", response_model=LeaderboardResponse)
async def get_top_scores(
    limit: int = Query(default=20, ge=1, le=100),
    class_filter: Optional[str] = Query(default=None, alias="class"),
    _: str = Depends(get_current_user),
    pool=Depends(get_mariadb),
):
    logger.debug("get_top_scores limit=%d class_filter=%s", limit, class_filter)

    if pool is None:
        return _UNAVAILABLE

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            if class_filter:
                await cur.execute(
                    """
                    SELECT user_id, player_name, class, race, floor_reached, score, submitted_at
                    FROM leaderboard WHERE class = %s
                    ORDER BY score DESC LIMIT %s
                    """,
                    (class_filter, limit),
                )
            else:
                await cur.execute(
                    """
                    SELECT user_id, player_name, class, race, floor_reached, score, submitted_at
                    FROM leaderboard ORDER BY score DESC LIMIT %s
                    """,
                    (limit,),
                )
            rows = await cur.fetchall()

    logger.debug("get_top_scores returned %d rows", len(rows))
    scores = [
        ScoreRecord(
            rank=i + 1,
            user_id=r[0],
            player_name=r[1],
            class_name=r[2],
            race=r[3],
            floor_reached=r[4],
            score=r[5],
            submitted_at=r[6],
        )
        for i, r in enumerate(rows)
    ]
    return LeaderboardResponse(available=True, scores=scores)


@router.get("/player/{target_user_id}", response_model=LeaderboardResponse)
async def get_player_scores(
    target_user_id: str,
    limit: int = Query(default=10, ge=1, le=50),
    current_user: str = Depends(get_current_user),
    pool=Depends(get_mariadb),
):
    logger.debug(
        "get_player_scores requester=%s target=%s", current_user, target_user_id
    )

    if pool is None:
        return _UNAVAILABLE

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT user_id, player_name, class, race, floor_reached, score, submitted_at
                FROM leaderboard WHERE user_id = %s
                ORDER BY submitted_at DESC LIMIT %s
                """,
                (target_user_id, limit),
            )
            rows = await cur.fetchall()

    scores = [
        ScoreRecord(
            rank=i + 1,
            user_id=r[0],
            player_name=r[1],
            class_name=r[2],
            race=r[3],
            floor_reached=r[4],
            score=r[5],
            submitted_at=r[6],
        )
        for i, r in enumerate(rows)
    ]
    return LeaderboardResponse(available=True, scores=scores)


@router.get("/player/{target_user_id}/best")
async def get_player_best(
    target_user_id: str,
    _: str = Depends(get_current_user),
    pool=Depends(get_mariadb),
):
    logger.debug("get_player_best user_id=%s", target_user_id)

    if pool is None:
        return _UNAVAILABLE

    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                SELECT player_name, class, race, floor_reached, score, submitted_at
                FROM leaderboard WHERE user_id = %s
                ORDER BY score DESC LIMIT 1
                """,
                (target_user_id,),
            )
            row = await cur.fetchone()

    if not row:
        return {"available": True, "best": None}

    return {
        "available": True,
        "best": {
            "player_name": row[0],
            "class": row[1],
            "race": row[2],
            "floor_reached": row[3],
            "score": row[4],
            "submitted_at": row[5],
        },
    }
