import logging
import aiosqlite
import aiomysql
from tenacity import retry, stop_after_attempt, wait_fixed, before_log, after_log
from config import settings

logger = logging.getLogger(__name__)

_mariadb_pool: aiomysql.Pool | None = None


# ── MariaDB (leaderboard + auth) ──────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(5),
    wait=wait_fixed(3),
    before=before_log(logger, logging.DEBUG),
    after=after_log(logger, logging.DEBUG),
)
async def _create_mariadb_pool() -> aiomysql.Pool:
    logger.debug(
        "Connecting to MariaDB host=%s port=%s db=%s user=%s",
        settings.db_host, settings.db_port, settings.db_name, settings.db_user,
    )
    pool = await aiomysql.create_pool(
        host=settings.db_host,
        port=settings.db_port,
        db=settings.db_name,
        user=settings.db_user,
        password=settings.db_pass,
        minsize=2,
        maxsize=10,
        autocommit=True,
        echo=True,      # logs every SQL statement at DEBUG
    )
    logger.debug("MariaDB pool created successfully")
    return pool


async def init_mariadb() -> None:
    global _mariadb_pool
    try:
        _mariadb_pool = await _create_mariadb_pool()
        logger.info("MariaDB connected — host=%s db=%s", settings.db_host, settings.db_name)
    except Exception as exc:
        logger.warning(
            "MariaDB unavailable after retries (%s). "
            "Auth and leaderboard will be degraded until reconnect.",
            exc,
        )
        _mariadb_pool = None


async def close_mariadb() -> None:
    global _mariadb_pool
    if _mariadb_pool:
        logger.debug("Closing MariaDB pool")
        _mariadb_pool.close()
        await _mariadb_pool.wait_closed()
        _mariadb_pool = None


async def get_mariadb() -> aiomysql.Pool | None:
    logger.debug("get_mariadb called | pool_available=%s", _mariadb_pool is not None)
    return _mariadb_pool


# ── SQLite cache (content generation cache) ───────────────────────────────────

async def init_cache() -> None:
    logger.debug("Initialising SQLite cache at %s", settings.cache_db_path)
    async with aiosqlite.connect(settings.cache_db_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS content_cache (
                cache_key   TEXT PRIMARY KEY,
                locale      TEXT NOT NULL,
                content     TEXT NOT NULL,
                event_type  TEXT NOT NULL,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.commit()
    logger.info("SQLite cache ready at %s", settings.cache_db_path)


async def get_cache():
    logger.debug("Opening SQLite cache connection")
    async with aiosqlite.connect(settings.cache_db_path) as db:
        db.row_factory = aiosqlite.Row
        yield db


# ── Lifecycle ─────────────────────────────────────────────────────────────────

async def init_db() -> None:
    logger.debug("init_db: starting database initialisation")
    await init_cache()
    await init_mariadb()
    logger.debug("init_db: complete")


async def close_db() -> None:
    logger.debug("close_db: tearing down database connections")
    await close_mariadb()
    logger.debug("close_db: complete")
