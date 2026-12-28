# Data sources and handling (MLR-08)

Raw, interim and processed data are **not committed** (see `.gitignore`). This file documents where the data comes from and how to reproduce it.

| Source | Content | Licence | Use | Status |
|---|---|---|---|---|
| KazSAnDRA (ISSAI, Yeshpanov & Varol, 2024) | 180,064 Kazakh reviews with 1–5 ratings | CC BY 4.0 | Pool of Kazakh texts for emotion re-annotation; polarity as sanity check; word list `ml-service/app/resources/kk_folded_freq.json` is derived from its training split | Used in PoC; annotation planned (DIP-20) |
| CEDR (Sboev et al., 2021) | 9,410 Russian sentences, 5 emotions + no emotion | See dataset card | Russian emotion training data; `no emotion` → `neutral` | Planned (DIP-20) |
| Emoji labels | 11,447 KazSAnDRA reviews with emoji of one group (joy, anger, sadness) | CC BY 4.0 (KazSAnDRA) | Weak labels of the first model; weights in `ml-service/app/resources/weak_kk_v0.1.json.gz` | Used in the midterm prototype |
| Demo file | 400 KazSAnDRA test reviews (rude words filtered) + 54 constructed examples | CC BY 4.0 / own | `demo/reviews_demo.csv` | Demo only |
| `wordfreq` package | Russian word frequencies | Code Apache-2.0, data CC BY-SA 4.0 | Language identifier (runtime dependency, not copied) | Used in PoC |
| Own public sample | Public reviews / comments (app stores, review services) in kk / ru / mixed | Public content; anonymised | Evidence (DIP-06) and annotation (DIP-22) | In progress |

## Anonymisation (before annotation)
Remove or mask: person names, phone numbers, IIN (12-digit national ID), e-mail addresses, account / card numbers, user handles. Implemented in `ml/src/preprocessing/anonymise.py` (DIP-20).

## Folder layout
- `raw/` — original downloads and exports (local only)
- `interim/` — cleaned, anonymised, deduplicated JSONL
- `processed/` — labelled train / validation / test splits; `ml/reports/test_set.sha256` stores the frozen test-set hash
