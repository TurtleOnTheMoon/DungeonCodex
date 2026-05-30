import logging
import pytest

logger = logging.getLogger(__name__)

_LOCALES = ["en_US", "en_GB", "es_MX", "ko_KR", "ja_JP", "zh_CN"]
_COMMON_KEYS = ["room", "combat_hit", "combat_miss", "loot_found", "rest", "floor_descend"]


@pytest.mark.parametrize("locale", _LOCALES)
def test_grammar_engine_loads(locale):
    """Grammar engine loads and caches for every locale."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from grammar import get_engine

    engine = get_engine(locale)
    assert engine is not None
    assert engine.locale == locale
    logger.debug("Engine loaded locale=%s rules=%d", locale, len(engine.rules))


@pytest.mark.parametrize("locale", _LOCALES)
@pytest.mark.parametrize("key", _COMMON_KEYS)
def test_grammar_generates_nonempty(locale, key):
    """All common keys produce non-empty output for every locale."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from grammar import get_engine

    engine = get_engine(locale)
    result = engine.generate(key, seed=42)
    logger.debug("locale=%s key=%s → %r", locale, key, result)
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.parametrize("locale", _LOCALES)
def test_grammar_seed_reproducibility(locale):
    """Same seed always produces same output."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from grammar import get_engine

    engine = get_engine(locale)
    a = engine.generate("room", seed=9999)
    b = engine.generate("room", seed=9999)
    logger.debug("locale=%s seed=9999 a=%r b=%r", locale, a, b)
    assert a == b


@pytest.mark.parametrize("locale", _LOCALES)
def test_grammar_different_seeds_differ(locale):
    """Different seeds (usually) produce different output."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from grammar import get_engine

    engine = get_engine(locale)
    results = {engine.generate("room", seed=i) for i in range(10)}
    logger.debug("locale=%s unique_outputs=%d", locale, len(results))
    assert len(results) > 1, "All seeds produced identical output — grammar may be too simple"


@pytest.mark.asyncio
async def test_content_common_event(app_client):
    """Common events return grammar output without hitting cache or model."""
    logger.debug("test_content_common_event")
    from main import app
    from auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "testuser"

    resp = await app_client.post(
        "/content/generate",
        json={"event_type": "common", "content_key": "room", "locale": "en_US", "seed": 42},
    )
    assert resp.status_code == 200
    data = resp.json()
    logger.debug("Content response: %s", data)
    assert data["generator"] == "grammar"
    assert data["cached"] is False
    assert len(data["text"]) > 0

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("locale", ["ko_KR", "ja_JP", "zh_CN"])
async def test_cjk_special_uses_grammar(app_client, locale):
    """CJK special events always use grammar, never the local model."""
    logger.debug("test_cjk_special_uses_grammar locale=%s", locale)
    from main import app
    from auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "testuser"

    resp = await app_client.post(
        "/content/generate",
        json={
            "event_type": "special",
            "content_key": "room",
            "locale": locale,
            "seed": 1,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    logger.debug("CJK special response locale=%s generator=%s", locale, data["generator"])
    assert data["generator"] in ("grammar", "cache")

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_dungeon_generation(app_client):
    """Dungeon generator returns correct structure."""
    logger.debug("test_dungeon_generation")
    from main import app
    from auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "testuser"

    resp = await app_client.post(
        "/dungeon/generate",
        json={"seed": 7281, "floor": 3},
    )
    assert resp.status_code == 200
    data = resp.json()
    logger.debug("Dungeon response rooms=%d", data["room_count"])
    assert data["seed"] == 7281
    assert data["floor"] == 3
    assert data["room_count"] >= 1
    assert isinstance(data["rooms"], list)
    assert data["entrance"] == 0
    assert data["exit_room"] == data["room_count"] - 1

    app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_dungeon_reproducible(app_client):
    """Same seed + floor always produces same room count."""
    logger.debug("test_dungeon_reproducible")
    from main import app
    from auth import get_current_user

    app.dependency_overrides[get_current_user] = lambda: "testuser"

    r1 = await app_client.post("/dungeon/generate", json={"seed": 42, "floor": 1})
    r2 = await app_client.post("/dungeon/generate", json={"seed": 42, "floor": 1})
    assert r1.json()["room_count"] == r2.json()["room_count"]
    logger.debug("Reproducible room count: %d", r1.json()["room_count"])

    app.dependency_overrides.pop(get_current_user, None)
