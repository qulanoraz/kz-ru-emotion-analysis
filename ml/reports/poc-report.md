# Proof of concept report (Capstone PA2)

**Date:** 27.12.2026 · **Issue:** DIP-26, DIP-27, DIP-47 · **Owner:** Nurgaly Ashkenov
**Code:** `ml-service/app`, `ml/src/poc` · **Tests:** `ml-service/tests`, `ml/tests` · **Raw results:** `poc-learning-curve.json`, `poc-latency.json`

## 1. Which risk is tested
The riskiest part is the ML inference service for Kazakh text: labelled data are scarce (R1), one review in five is typed without Kazakh letters (R15), and XLM-R may be too slow on a CPU (R7).

| Exp. | Question | Data | Answer |
|---|---|---|---|
| E1 | Is the planned corpus of 3,000 texts enough? | 147,591 real Kazakh reviews, **proxy task** | Yes for frequent classes: 97 % of the score reached with 30,000 texts |
| E2 | Does letter folding close the gap on texts without Kazakh letters? | same | Not proven: mean +0.001 at n = 3,000; first sample +0.010, 95 % CI -0.002 ... +0.022 |
| E3 | Does XLM-R-base meet NFR-01 / NFR-02 on a CPU? | XLM-R-base architecture, random weights | Yes with INT8: p95 63 ms for 160 tokens, 104 texts/s |

## 2. Why a proxy task
No Kazakh texts with emotion labels exist yet. E1 and E2 therefore use real polarity labels (positive / negative) of KazSAnDRA. The scores are **not** emotion scores and say nothing about MLR-06. They show how the amount of data and the spelling influence a text classifier on the same type of text.

## 3. Protocol
Official train and test split; duplicates removed inside and between splits after folding; TF-IDF (char 2-5-grams) + logistic regression with balanced classes; 5 random training samples per size; Macro-F1; paired bootstrap with 2,000 resamples on the first sample.

## 4. Results E1 and E2 (mean Macro-F1 of 5 samples; test set 16,205 texts, 2,928 without Kazakh letters)
| Training texts | All texts | Standard spelling | No Kazakh letters, raw | No Kazakh letters, folded |
|---|---|---|---|---|
| 300 | 0.682 ± 0.009 | 0.687 ± 0.008 | 0.656 ± 0.023 | 0.662 ± 0.016 |
| 1,000 | 0.715 ± 0.010 | 0.724 ± 0.012 | 0.679 ± 0.013 | 0.691 ± 0.016 |
| 3,000 | 0.741 ± 0.005 | 0.748 ± 0.007 | 0.711 ± 0.005 | 0.712 ± 0.011 |
| 10,000 | 0.757 ± 0.003 | 0.763 ± 0.003 | 0.730 ± 0.007 | 0.740 ± 0.009 |
| 30,000 | 0.766 ± 0.002 | 0.773 ± 0.002 | 0.737 ± 0.010 | 0.744 ± 0.007 |

Majority class baseline: 0.452.

Training only on correctly spelled texts gives nearly the same picture (raw 0.708, folded 0.719 on texts without Kazakh letters at n = 3,000; difference on the first sample +0.007, p = 0.256).

## 5. Results E3 (Intel(R) Xeon(R) Processor @ 2.30GHz, 2 threads)
| Engine | 1 x 16 tokens, p95 | 1 x 160 tokens, p95 | 64 x 32 tokens | Model size |
|---|---|---|---|---|
| PyTorch FP32 | 70.6 ms | 225.8 ms | 36.2 texts/s | - |
| ONNX FP32 | 60.9 ms | 351.8 ms | 19.5 texts/s | 1,112 MB |
| ONNX INT8 | 13.2 ms | 62.8 ms | 103.6 texts/s | 278 MB |

NFR-02 needs 11.1 texts/s. With INT8, 10,000 texts of 32 tokens take about 1.6 minutes of pure inference.

A second run (`poc-latency-run2.json`) gave p95 130 ms for FP32 and 62 ms for INT8 with 160 tokens: FP32 depends strongly on the load of the shared machine, INT8 is stable.

## 6. Language identification
47 of 54 guideline examples are correct: kk 18/18, ru 16/18, mixed 13/18. The mixed slice (72 %) is below the 85 % target of AC-02.3. Typical errors: loanwords used in both languages ("приложение", "заказ", "курьер"), and mixed texts with only one Russian word, which the rule "at least two words of each language" cannot catch. The examples are constructed, not real reviews; the real check is TC-ML-07 after annotation.

## 7. Consequences
1. Corpus size stays 3,000 texts, but sampling must enrich rare emotions.
2. Folding is used only for lookup, duplicate search and TF-IDF (ADR-06); the gap is handled with data and a separate test slice.
3. INT8 is the serving format (ADR-05); the accuracy loss is checked when the trained model exists.
4. The language identifier must be improved in DIP-21.

## 8. Limits
Proxy labels; ratings are noisy; one classical model; latency without tokenisation, HTTP and parallel load; 2 threads instead of 4 vCPU; the emotion classifier in the service is a keyword stub, not a trained model.
