# AI use log

| Date | Tool | Who | Purpose | Key prompt (verbatim or summary) | Output used in |
|---|---|---|---|---|---|
| 20.12.2026 | Claude (Anthropic) | Nurgaly Ashkenov | Draft PA1 report from existing repository documents; verify sources and cloud-API facts; write KazSAnDRA analysis script; recompute decision matrices | "сделай пж ассаймент 1 (файл скинул) по нашей дипломке" + PA1 assignment file attached | PA1 report (all sections, draft), docs/evidence/data-analysis/kazsandra_analysis.py, M2-results.md, docs/capstone/charter.md |
| 27.12.2026 | Claude (Anthropic) | Nurgaly Ashkenov | PA2: write the PoC code and tests, run experiments E1-E3, draft ADRs, standards check, effort estimate, risk register and the PA2 report; check laws, standards, GPU price and exchange rate | "Бро сделай следующий ассаймент" + PA2 assignment file attached | ml-service/app, ml-service/tests, ml/src/poc, ml/tests, ml/reports/poc-*, docs/adr, docs/12-standards-check.md, scripts/capstone_plan.py, docs/diagrams/src/pa2, updates of DOC-06, -07, -09, -10, -11, README, PA2 report |
| 27.12.2026 | Claude (Anthropic) | Nurgaly Ashkenov | Midterm: write backend, prototype UI, first learned model, demo and progress scripts and tests; run tests and load measurements; propose "Done %" values and risk changes; draft the progress report and questions for self-preparation | "Теперь еще этот по братский" + MTR assignment file attached | backend/, ml-service/app (weak_model, classifier), ml/src/training, scripts (run_demo, progress, build_demo_file), demo/, docs/pm/progress.csv, ADR-07, updates of DOC-09, DOC-10, README, MTR report |
| 28.12.2026 | Claude (Anthropic) | Nurgaly Ashkenov | Reduce the midterm scope to a smaller core that the team can explain: Celery, PostgreSQL, API keys, export and recovery taken out of the draft and left for the next trimester; tests, progress values and report updated | "сделать чтобы было готово только 25% или 32%" | backend/, scripts/, docs, MTR report |

Human review of PA1: the team checked every section and contribution records; the analysis script is reproducible from the public dataset; interviews are scheduled for Weeks 2–3. No interview content or experimental result was produced by AI.

PA2: effort estimates, risk probabilities and costs are planning assumptions proposed with AI help. Experiment results come from running the code in this repository (first run in the AI workspace) and can be reproduced with the commands in README §5.1.

Midterm: actual hours of Weeks 1-3 were given by the team from memory on 28.12.2026 (`docs/pm/actual-hours.csv`), Claude only added them up. "Done %" values were proposed from the state of the code and have to be confirmed by both members.
