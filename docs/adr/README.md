# Architecture decision records

| ADR | Decision | Status |
|---|---|---|
| [ADR-01](ADR-01-separate-inference-service.md) | Separate ML inference service behind a small contract | Accepted by the team |
| [ADR-02](ADR-02-async-batch-queue.md) | Celery + Redis for batches, direct call for single texts | Accepted by the team |
| ADR-03 | Pre-aggregated `batch_stats` (described in DOC-07 §7.8) | Accepted by the team |
| ADR-04 | Training pipeline outside the runtime system (DOC-07 §7.11) | Accepted by the team |
| [ADR-05](ADR-05-int8-onnx-inference.md) | XLM-R-base served as ONNX INT8 on CPU | Proposed, accuracy check pending |
| [ADR-06](ADR-06-folding-as-feature.md) | Letter folding only for lookup and features | Proposed, pilot pending |
| [ADR-07](ADR-07-weak-labels.md) | First learned model from emoji labels + rules | Proposed, temporary |

Technology choices with weighted matrices are in DOC-05. A decision is changed by a new ADR that replaces the old one.
