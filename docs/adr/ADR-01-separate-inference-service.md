# ADR-01. Separate ML inference service behind a small internal contract

**Status:** accepted by the team; supervisor confirmation pending (DOC-11, Q5) · **Date:** 27.12.2026 · **Owner:** Ulan (backend side), Nurgaly (service)
**Requirements:** FR-01, FR-07, AC-07.3, MLR-07, NFR-05

## Context
The classifier is a 278M-parameter transformer. The API must stay responsive while batches run, the model will be replaced several times, and two people work in parallel.

## Alternatives
| Option | For | Against |
|---|---|---|
| A. Model inside the API process | One container, no network hop | Every API worker loads its own copy of the model; inference blocks requests; model release = API release |
| **B. One separate inference service (chosen)** | Isolation, one copy of the model, own release cycle, can be replaced by a stub | One more container; 1 network hop; contract must be maintained |
| C. Fine-grained microservices (auth, stats, language ID ...) | Independent scaling | Too much deployment work for two people; no requirement needs it |

## Decision
Option B. Contract: `POST /predict` (1-64 texts), `GET /model`, `GET /health` (DOC-07 §7.5.1).

## Consequences
+ Backend and UI are developed against the keyword stub, which already runs (PoC).
+ The model is replaced by passing another classifier to `create_app()`; a test proves it.
- The API needs timeout, retry and a 503 path (AC-04.5).
- Preprocessing and language ID live in the ML service, so its owner must keep them backward compatible.
