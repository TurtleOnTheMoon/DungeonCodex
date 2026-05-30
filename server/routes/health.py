import logging
from fastapi import APIRouter, Depends
from db import get_mariadb

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
async def health(pool=Depends(get_mariadb)):
    mariadb_ok = pool is not None
    logger.debug("Health check | mariadb_ok=%s", mariadb_ok)
    return {
        "status": "ok",
        "version": "0.1.0-test",
        "mariadb": "connected" if mariadb_ok else "unavailable",
    }
