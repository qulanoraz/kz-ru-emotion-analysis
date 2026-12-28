# ADR-06. Kazakh letter folding is used for lookup and features, the original text goes to the model

**Status:** proposed; revisited after the XLM-R pilot (DIP-23) · **Date:** 27.12.2026 · **Owner:** Nurgaly
**Requirements:** FR-02, FR-23, AC-02.4, NFR-16

## Context
19.2 % of the reviews analysed in PA1 contain no Kazakh-specific letter ("кызмет" instead of "қызмет"). PoC experiment E2 tested whether mapping both spellings to one form removes the quality gap (`ml/reports/poc-report.md`).

**Result:** the gap exists (Macro-F1 0.711 against 0.748 with 3,000 training texts). With 3,000 training texts folding changed the mean score on these texts by only +0.001 (5 samples); on the first sample the difference was +0.010 (95 % CI -0.002 ... +0.022, p = 0.095). An improvement is **not proven**.

## Alternatives
| Option | For | Against |
|---|---|---|
| A. No normalisation | Simplest | Language ID cannot recognise "маган оте унады" as Kazakh |
| B. Fold every text before the model | One spelling | Loses information (ұ, ү, у become one letter); differs from the text XLM-R was pre-trained on; benefit not proven |
| C. Restore Kazakh letters with a model | Best input for XLM-R | A separate research task; out of the 10-week scope |
| **D. Keep the original text for the model, use folding only for dictionary lookup, duplicate search and TF-IDF (chosen)** | Language ID works for both spellings; duplicates are found across spellings; nothing is lost | The gap of the model itself stays and must be measured |

## Decision
Option D. The gap is handled with data: at least 20 % of the annotated corpus are texts without Kazakh letters, and they form a separate test slice.

## Consequences
+ AC-02.4 holds: Kazakh letters are never changed in stored or displayed text.
- PA1 hypothesis RH3 (the normaliser reduces the gap) is not supported so far; it is tested again with XLM-R.
