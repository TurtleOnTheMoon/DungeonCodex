import logging
import random
import re
from functools import lru_cache

logger = logging.getLogger(__name__)

_SUPPORTED_LOCALES = ("en_US", "en_GB", "es_MX", "ko_KR", "ja_JP", "zh_CN")
_MAX_DEPTH = 20


class GrammarEngine:
    def __init__(self, rules: dict, locale: str) -> None:
        self.rules = rules
        self.locale = locale
        logger.debug(
            "GrammarEngine ready locale=%s rule_count=%d", locale, len(rules)
        )

    def generate(self, key: str, seed: int | None = None) -> str:
        rng = random.Random(seed)
        logger.debug(
            "Grammar generate key=%r seed=%s locale=%s", key, seed, self.locale
        )
        result = self._expand(key, rng, depth=0)
        logger.debug("Grammar result key=%r text=%r", key, result)
        return result

    def _expand(self, key: str, rng: random.Random, depth: int) -> str:
        if depth > _MAX_DEPTH:
            logger.warning("Max recursion depth hit key=%r locale=%s", key, self.locale)
            return ""
        if key not in self.rules:
            logger.debug("Literal passthrough key=%r", key)
            return key
        template = rng.choice(self.rules[key])
        return re.sub(
            r"#(\w+)#",
            lambda m: self._expand(m.group(1), rng, depth + 1),
            template,
        )


@lru_cache(maxsize=len(_SUPPORTED_LOCALES))
def get_engine(locale: str) -> GrammarEngine:
    logger.debug("Loading grammar rules for locale=%s", locale)
    if locale not in _SUPPORTED_LOCALES:
        logger.warning("Unsupported locale=%s — falling back to en_US", locale)
        locale = "en_US"

    if locale == "en_US":
        from grammar.en_US import grammar
    elif locale == "en_GB":
        from grammar.en_GB import grammar
    elif locale == "es_MX":
        from grammar.es_MX import grammar
    elif locale == "ko_KR":
        from grammar.ko_KR import grammar
    elif locale == "ja_JP":
        from grammar.ja_JP import grammar
    elif locale == "zh_CN":
        from grammar.zh_CN import grammar

    engine = GrammarEngine(grammar, locale)
    logger.info("Grammar engine cached locale=%s", locale)
    return engine
