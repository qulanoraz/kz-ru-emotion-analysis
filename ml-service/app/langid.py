"""Token-level language identification kk / ru / mixed (FR-02, AC-02.2).

A token with a Kazakh-specific letter is Kazakh. Any other Cyrillic token is compared in two
frequency lists: folded Kazakh words counted in the KazSAnDRA training split and Russian words
from the ``wordfreq`` package. A text is ``mixed`` if it has >= 2 Kazakh and >= 2 Russian tokens.
"""
import json
import math
import pathlib
import re
from functools import lru_cache

from wordfreq import zipf_frequency

from .normalizer import clean, fold, has_kazakh_letters

_WORD = re.compile(r"[а-яёәғқңөұүһі]+", re.I)
_RES = pathlib.Path(__file__).parent / "resources" / "kk_folded_freq.json"
MIN_TOKENS = 2


@lru_cache(maxsize=1)
def _kazakh_freq() -> dict[str, float]:
    return json.loads(_RES.read_text(encoding="utf-8"))["zipf"]


@lru_cache(maxsize=50_000)
def token_language(token: str) -> str | None:
    """'kk', 'ru' or None (unknown to both lists)."""
    if has_kazakh_letters(token):
        return "kk"
    kk = _kazakh_freq().get(fold(token), 0.0)
    ru = zipf_frequency(token.lower(), "ru")
    if kk == 0 and ru == 0:
        return None
    return "ru" if ru >= kk else "kk"


def identify(text: str) -> str:
    tokens = [token_language(t) for t in _WORD.findall(clean(text))]
    kk, ru = tokens.count("kk"), tokens.count("ru")
    if kk >= MIN_TOKENS and ru >= MIN_TOKENS:
        return "mixed"
    return "ru" if ru > kk else "kk"


def zipf(count: int, total: int) -> float:
    return round(math.log10(count / total * 1e9), 2)
