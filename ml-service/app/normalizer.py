"""Text normalisation for Kazakh, Russian and mixed texts (FR-02, FR-23, AC-02.4).

Two separate outputs are used on purpose:

* ``clean(text)``  keeps every Kazakh letter; it is what a transformer and the user see;
* ``fold(text)``   maps Kazakh-specific letters to the Russian letters people type instead of
  them ("қызмет" -> "кызмет"), so both spellings of one word get the same features.

``fold`` loses information, so it is only used for features and dictionary lookup, never stored.
"""
import re
import unicodedata

KAZAKH_LETTERS = "әғқңөұүһі"
_FOLD = str.maketrans({"ә": "а", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у", "ү": "у", "һ": "х", "і": "и"})

# Latin "i" is often typed instead of Kazakh "і" inside Cyrillic words
_LATIN_I = re.compile(r"(?<=[а-яёәғқңөұүһі])[iı]|[iı](?=[а-яёәғқңөұүһі])", re.I)
_URL = re.compile(r"https?://\S+|www\.\S+", re.I)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
_PHONE = re.compile(r"(?<!\d)(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}(?!\d)")
_LONG = re.compile(r"([^\W\d_])\1{2,}")
_SPACE = re.compile(r"\s+")


def clean(text: str) -> str:
    """Unicode NFC, masking of contacts, letter elongation (3+ -> 2), whitespace. Keeps Kazakh letters."""
    text = unicodedata.normalize("NFC", text)
    text = _URL.sub("[URL]", text)
    text = _EMAIL.sub("[EMAIL]", text)
    text = _PHONE.sub("[PHONE]", text)
    text = _LATIN_I.sub("і", text)
    text = _LONG.sub(r"\1\1", text)
    return _SPACE.sub(" ", text).strip()


def fold(text: str) -> str:
    """Lower-case and replace Kazakh-specific letters by the Russian letters typed instead of them."""
    return clean(text).lower().translate(_FOLD)


def has_kazakh_letters(text: str) -> bool:
    return any(ch in KAZAKH_LETTERS for ch in text.lower())
