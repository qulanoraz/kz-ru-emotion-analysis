# ADR-07. First learned model from emoji labels, combined with rules

**Status:** proposed, temporary until XLM-R is trained (DIP-28) · **Date:** 27.12.2026 · **Owner:** Nurgaly
**Requirements:** FR-01, FR-03, NFR-18

## Context
The midterm needs a working core, but the emotion corpus is not annotated yet. The keyword stub answers "neutral" for 48 % of the real test reviews.

## Alternatives
| Option | For | Against |
|---|---|---|
| A. Keep the keyword stub | Predictable | Not a learned model; 0.29 Macro-F1 on real reviews |
| B. Use star ratings as emotions | Much data | A rating is not an emotion; anger and sadness cannot be separated |
| **C. Use emoji as weak labels for joy, anger, sadness; rules for the rest (chosen)** | Real texts, no manual work | Noisy labels; only 3 emotions; Kazakh only |
| D. Ask an LLM to label the texts | Fast, all 6 labels | Data leave the machine; its errors on Kazakh are unknown; must not replace human labels |

## Decision
Option C. 10,188 training reviews with emoji of one group; the emoji are removed from the text; TF-IDF (char 2-4-grams) + logistic regression. The learned part is used only for Kazakh and mixed texts and only with probability ≥ 0.6. These values were fixed before the evaluation.

## Evidence (1,259 held-out real reviews, weak labels; `ml/reports/weak-model.json`)
| Classifier | Macro-F1 (joy, anger, sadness) | Accuracy | Answered neutral |
|---|---|---|---|
| Keyword stub | 0.293 | 0.504 | 48 % |
| **Hybrid v0.1** | **0.620** | **0.835** | 10 % |

On the 54 constructed guideline examples both are close (43 and 44 correct). The keywords were written with knowledge of these examples, so this check is biased and is not used as a result.

## Consequences
+ Real learned behaviour behind the same contract (ADR-01); XLM-R replaces it without changes in the backend.
- Sadness is weak (F1 0.38). fear, surprise, neutral and Russian texts depend on rules.
- These numbers must not be compared with MLR-06, which needs human labels.
