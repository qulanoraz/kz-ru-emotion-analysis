# ADR-02. Synchronous path for single texts, Celery + Redis queue for batches

**Status:** accepted by the team; supervisor confirmation pending (DOC-11, Q5) · **Date:** 27.12.2026 · **Owner:** Ulan
**Requirements:** FR-07, NFR-02, NFR-05, AC-07.3, AC-07.4

## Context
A single text needs an answer within 1 s. A file of 10,000 texts takes minutes, may meet a restart of the ML service, and must not lose or duplicate predictions.

## Alternatives
| Option | For | Against |
|---|---|---|
| A. Everything synchronous | Simplest | HTTP timeouts on batches; no progress; work is lost on failure |
| B. FastAPI BackgroundTasks + job table in PostgreSQL | No broker, less to deploy | Job dies with the API process; retries and concurrency are written by hand |
| **C. Celery + Redis (chosen)** | Retries, separate process, scalable workers, known tool | Two more containers; learning curve (R13) |

## Decision
Option C for batches; `/analyze` calls the ML service directly. Chunks of 64 texts, up to 3 retries, and `INSERT ... ON CONFLICT (item_id) DO NOTHING`, so a repeated chunk cannot create duplicates.

## Consequences
+ `/analyze` is independent of the queue length; progress is known after every chunk.
- Redis must be monitored in `/health`.
- **Fallback:** if the worker is not stable by the end of Week 6, option B is used. The public API does not change.
