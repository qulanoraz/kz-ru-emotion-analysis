"""TC-UNIT-05: normaliser and language identifier (FR-02, FR-23, AC-02.2, AC-02.4)."""
import pathlib

import pytest
from app.langid import identify
from app.normalizer import KAZAKH_LETTERS, clean, fold

GUIDELINES = pathlib.Path(__file__).resolve().parents[2] / "ml" / "annotation" / "guidelines.md"


def test_clean_preserves_kazakh_letters():                         # AC-02.4
    letters = KAZAKH_LETTERS + KAZAKH_LETTERS.upper()
    assert clean(letters) == letters


@pytest.mark.parametrize("standard,typed", [("қызмет", "кызмет"), ("өте жақсы", "оте жаксы"), ("ұнады", "унады")])
def test_fold_joins_both_spellings(standard, typed):               # FR-23
    assert fold(standard) == fold(typed)


def test_contacts_are_masked():                                    # NFR-09
    out = clean("Звоните +7 701 123 45 67, a.b@mail.kz, https://x.kz/a?b=1")
    assert "[PHONE]" in out and "[EMAIL]" in out and "[URL]" in out and "701" not in out


def test_noise():
    assert clean("оооочень   кереееемет") == "оочень кереемет"
    assert clean("тиiмдi") == "тиімді"                             # Latin i -> Kazakh і


@pytest.mark.parametrize("text,lang", [
    ("Маған өте ұнады, рахмет", "kk"),
    ("маган оте унады", "kk"),                                     # typed without Kazakh letters
    ("Очень плохое приложение, не работает", "ru"),
    ("ойын қызық но очень много рекламы", "mixed"),
])
def test_language(text, lang):
    assert identify(text) == lang


def guideline_examples():
    section = GUIDELINES.read_text(encoding="utf-8").split("## 5.")[1].split("## 6.")[0]
    for line in section.splitlines():
        if line.startswith("|") and "---" not in line and not line.startswith("| kk"):
            yield from zip(("kk", "ru", "mixed"), (c.strip() for c in line.strip("|").split("|")))


def test_language_on_guideline_examples():
    """Regression floor only. 47/54 now; the acceptance target of AC-02.3 is checked by TC-ML-07."""
    items = list(guideline_examples())
    assert len(items) == 54
    assert sum(identify(t) == lang for lang, t in items) >= 47
