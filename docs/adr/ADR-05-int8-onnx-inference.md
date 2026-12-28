# ADR-05. Serve XLM-R-base on CPU as an ONNX INT8 model

**Status:** proposed; final after the accuracy check with the trained model (DIP-26) · **Date:** 27.12.2026 · **Owner:** Nurgaly
**Requirements:** NFR-01 (p95 ≤ 1,000 ms, 5 clients), NFR-02 (10,000 texts ≤ 15 min), CON-2 (no GPU in production)

## Context
CPU latency was risk R7. PoC experiment E3 measured the XLM-R-base architecture on 2 CPU threads (`ml/reports/poc-latency.json`).

| Engine | 1 text, 16 tokens, p95 | 1 text, 160 tokens, p95 | Chunk 64 x 32 tokens | Size |
|---|---|---|---|---|
| PyTorch FP32 | 71 / 38 ms | 226 / 130 ms | 36 / 50 texts/s | about 1,112 MB |
| ONNX FP32 | 61 / 47 ms | 352 / 236 ms | 20 / 20 texts/s | 1,112 MB |
| **ONNX INT8** | **13 / 11 ms** | **63 / 62 ms** | **104 / 94 texts/s** | **278 MB** |

Values are run 1 / run 2 on a shared cloud CPU. FP32 varied a lot between the runs, INT8 did not.

## Alternatives
| Option | For | Against |
|---|---|---|
| A. PyTorch FP32 | No conversion | With 5 requests waiting in one queue: 0.65-1.13 s, no reliable margin to the 1 s limit of NFR-01 |
| **B. ONNX Runtime + dynamic INT8 (chosen)** | 5 x 63 = 0.32 s; 4 times smaller | Extra export step; possible accuracy loss |
| C. Distilled smaller model | Fast as well | Second training project; more accuracy risk |
| D. GPU server | Fastest | Money every month; against self-hosting on a normal server |

## Decision
Option B, **if** INT8 loses ≤ 0.01 Macro-F1 on every language slice compared with FP32. Otherwise option A with 2 replicas, then option C.

## Consequences
+ NFR-01 and NFR-02 become realistic without a GPU.
- Export and accuracy comparison are added to DIP-26.
- Limits of the evidence: random weights (latency only), 2 threads instead of the 4 vCPU reference server, tokenisation and HTTP not included. TC-LOAD-01/02 repeat the measurement on the full stack.
