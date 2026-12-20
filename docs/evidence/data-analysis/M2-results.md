# M2 — Public-data analysis of KazSAnDRA (PA1 evidence)

Run: `python kazsandra_analysis.py <dir with 06_sc_train_ib.csv, 09_sc_valid.csv, 10_sc_test.csv> M2-results.json`
Data: https://github.com/IS2AI/KazSAnDRA (CC BY 4.0). Raw files are not committed (`ml/data/raw/` is gitignored).
Date of run: 20.12.2026. Heuristics: see the script docstring and PA1 report, Appendix A. Figures are estimates, not gold labels.

| Indicator | Value |
|---|---|
| Reviews analysed | 175,158 |
| Domains | appstore 132,573, market 29,097, mapping 8,492, bookstore 4,996 |
| Score distribution 1–5★ (%) | 14.3 / 2.8 / 4.1 / 6.5 / 72.3 |
| Words: median / p90 / p99 / mean | 6 / 17 / 50 / 8.6 |
| With Kazakh-specific letters | 80.8 % |
| Without Kazakh-specific letters | 19.2 % (by domain: {'appstore': 23.1, 'bookstore': 17.2, 'mapping': 19.5, 'market': 2.1}) |
| Code-switching lower bound (KZ letters + RU function word) | 1.0 % (by domain: {'appstore': 1.2, 'bookstore': 0.2, 'mapping': 1.1, 'market': 0.2}) |
| Latin + Cyrillic in one text / Latin only | 3.9 % / 1.5 % |
| Informal markers (emoji, elongation, repeated punctuation) | 20.4 % (emoji 16.5 %) |
| Exact duplicates | 1.4 % |

## Interpretation
- ~1 in 5 Kazakh reviews is typed without Kazakh-specific letters → normaliser + separate evaluation subset.
- Code-switching present even in a Kazakh-filtered corpus; the rule misses loanwords → lower bound only.
- 72 % five-star → class imbalance; use Macro-F1 and stratified sampling.
- Median 6 words → max_seq_length 128 is sufficient.
