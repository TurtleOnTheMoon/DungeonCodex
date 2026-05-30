import logging
import sys


def setup_logging(level: str = "DEBUG") -> None:
    fmt = (
        "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s"
    )

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.DEBUG),
        format=fmt,
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stdout,
        force=True,
    )

    # Third-party loggers — keep at DEBUG during development
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi"):
        logging.getLogger(name).setLevel(logging.DEBUG)

    for name in ("aiomysql", "aiosqlite", "httpx"):
        logging.getLogger(name).setLevel(logging.DEBUG)

    logging.getLogger(__name__).debug("Logging initialised at level=%s", level)
