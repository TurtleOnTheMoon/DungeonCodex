import logging
import pytest

logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_leaderboard_unavailable_when_no_db(app_client):
    """Leaderboard returns available=false gracefully when MariaDB is down."""
    logger.debug("test_leaderboard_unavailable_when_no_db")
    from main import app
    from db import get_mariadb
    from auth import get_current_user

    app.dependency_overrides[get_mariadb] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: "testuser"

    resp = await app_client.get("/leaderboard/top")
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is False
    logger.debug("Graceful degradation response: %s", data)

    app.dependency_overrides.pop(get_mariadb, None)
    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_score_computation():
    """Unit test: score formula is correct."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from routes.leaderboard import _compute_score
    from models import ScoreSubmission

    sub = ScoreSubmission(**{
        "player_name": "Aldric",
        "locale": "en_US",
        "race": "human",
        "class": "fighter",
        "score": 0,
        "floor_reached": 5,
        "enemies_killed": 40,
        "boss_kills": 1,
        "gold_collected": 200,
        "turns_survived": 300,
        "run_duration_s": 1800,
    })
    score = _compute_score(sub)
    expected = (5 * 1000) + (40 * 25) + (1 * 500) + 200 + (300 * 2)
    logger.debug("score=%d expected=%d", score, expected)
    assert score == expected


@pytest.mark.asyncio
async def test_wizard_score_multiplier():
    """Wizard gets 1.10× score multiplier."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from routes.leaderboard import _compute_score
    from models import ScoreSubmission

    base = ScoreSubmission(**{
        "player_name": "Test",
        "locale": "en_US",
        "race": "elf",
        "class": "fighter",
        "score": 0,
        "floor_reached": 5,
        "enemies_killed": 20,
        "boss_kills": 0,
        "gold_collected": 100,
        "turns_survived": 100,
        "run_duration_s": 900,
    })
    wizard = base.model_copy(update={"class_name": "wizard"})

    fighter_score = _compute_score(base)
    wizard_score = _compute_score(wizard)
    logger.debug("fighter=%d wizard=%d", fighter_score, wizard_score)
    assert wizard_score == int(fighter_score * 1.10)


@pytest.mark.asyncio
async def test_submit_score_no_db(app_client):
    """Score submission returns 503 when MariaDB unavailable."""
    logger.debug("test_submit_score_no_db")
    from main import app
    from db import get_mariadb
    from auth import get_current_user

    app.dependency_overrides[get_mariadb] = lambda: None
    app.dependency_overrides[get_current_user] = lambda: "testuser"

    resp = await app_client.post(
        "/leaderboard/submit",
        json={
            "player_name": "Aldric",
            "locale": "en_US",
            "race": "human",
            "class": "fighter",
            "score": 0,
            "floor_reached": 3,
            "enemies_killed": 10,
            "boss_kills": 0,
            "gold_collected": 50,
            "turns_survived": 80,
            "run_duration_s": 600,
        },
    )
    assert resp.status_code == 503
    logger.debug("503 confirmed: %s", resp.json())

    app.dependency_overrides.pop(get_mariadb, None)
    app.dependency_overrides.pop(get_current_user, None)
