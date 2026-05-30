import hashlib
import logging

import httpx
from fastapi import APIRouter, Depends

from auth import get_current_user
from config import settings
from db import get_cache
from grammar import get_engine
from models import ContentRequest, ContentResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/content", tags=["content"])

_CJK_LOCALES = {"ko_KR", "ja_JP", "zh_CN"}


def _cache_key(req: ContentRequest) -> str:
    raw = f"{req.event_type}:{req.content_key}:{req.locale}:{req.seed}"
    key = hashlib.sha256(raw.encode()).hexdigest()[:32]
    logger.debug("Cache key for %r → %s", raw, key)
    return key


async def _from_cache(cache_key: str, db) -> str | None:
    async with db.execute(
        "SELECT content FROM content_cache WHERE cache_key = ?", (cache_key,)
    ) as cur:
        row = await cur.fetchone()
    if row:
        logger.debug("Cache hit key=%s", cache_key)
        return row[0]
    logger.debug("Cache miss key=%s", cache_key)
    return None


async def _write_cache(cache_key: str, locale: str, content: str, event_type: str, db) -> None:
    await db.execute(
        "INSERT OR REPLACE INTO content_cache (cache_key, locale, content, event_type) "
        "VALUES (?, ?, ?, ?)",
        (cache_key, locale, content, event_type),
    )
    await db.commit()
    logger.debug("Cache written key=%s", cache_key)


async def _generate_with_model(prompt: str) -> str | None:
    logger.debug("Calling Ollama model=%s", settings.ollama_model)
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.ollama_host}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.7, "num_predict": 80},
                },
            )
            resp.raise_for_status()
            text = resp.json().get("response", "").strip()
            logger.debug("Ollama response length=%d", len(text))
            return text or None
    except Exception as exc:
        logger.warning("Ollama unavailable (%s) — falling back to grammar", exc)
        return None


def _grammar_generate(req: ContentRequest) -> str:
    engine = get_engine(req.locale)
    return engine.generate(req.content_key, seed=req.seed)


@router.post("/generate", response_model=ContentResponse)
async def generate_content(
    body: ContentRequest,
    user_id: str = Depends(get_current_user),
    db=Depends(get_cache),
):
    logger.debug(
        "Content request user_id=%s event_type=%s key=%s locale=%s seed=%s",
        user_id, body.event_type, body.content_key, body.locale, body.seed,
    )

    # Common events always use grammar — no cache needed
    if body.event_type == "common":
        text = _grammar_generate(body)
        logger.debug("Common event — grammar used locale=%s key=%s", body.locale, body.content_key)
        return ContentResponse(
            text=text, generator="grammar", locale=body.locale, cached=False
        )

    # Special events: check cache first
    ck = _cache_key(body)
    cached = await _from_cache(ck, db)
    if cached:
        return ContentResponse(
            text=cached, generator="cache", locale=body.locale, cached=True
        )

    # CJK locales always use enriched grammar (model quality too low for CJK at 3.8B)
    if body.locale in _CJK_LOCALES:
        logger.debug("CJK locale — using enriched grammar locale=%s", body.locale)
        text = _grammar_generate(body)
        return ContentResponse(
            text=text, generator="grammar", locale=body.locale, cached=False
        )

    # English / Spanish special events → try phi3:mini, fallback to grammar
    context_str = str(body.context or {})
    prompt = (
        f"You are narrating a D&D roguelike text adventure. "
        f"Write one short atmospheric paragraph (2-3 sentences) for: "
        f"{body.content_key}. Context: {context_str}. Language: {body.locale}."
    )
    model_result = await _generate_with_model(prompt)
    if model_result:
        text = model_result
        generator = "model"
    else:
        text = _grammar_generate(body)
        generator = "grammar"

    await _write_cache(ck, body.locale, text, body.event_type, db)
    logger.info(
        "Special content generated generator=%s locale=%s key=%s",
        generator, body.locale, body.content_key,
    )
    return ContentResponse(
        text=text, generator=generator, locale=body.locale, cached=False
    )
