# Capstone Project Charter — KZ-RU Emotion Analysis (Week 1)

| Element | Content |
|---|---|
| Team | Nurgaly Ashkenov (ML/NLP), Ulan Orazbek (Backend/Integration), SE-2406 |
| Supervisor | Kamila Tanyrbergenova |
| Problem | No accessible, evaluated tool identifies *emotions* (not only polarity) in Kazakh, Russian and mixed KZ–RU feedback and fits organisational workflows |
| Stakeholders | Support/quality analysts, SMM analysts, public-service quality units, CRM/helpdesk developers; supervisor, instructor, committee; dataset owners (ISSAI, CEDR authors) |
| Objectives | CO1–CO9, see PA1 report §1.5 |
| Scope | In: text-only 6-class emotion (joy, sadness, anger, fear, surprise, neutral) for kk/ru/mixed; REST API single + batch; PostgreSQL; dashboard; Docker. Out: speech/image, other languages, sarcasm, aspect-level, streaming ingestion, PDF/roles (diploma phase) |
| Agreed MVP | Upload CSV/XLSX/TXT → async classification (fine-tuned XLM-R) → dashboard by emotion & language → CSV export; POST /analyze for single texts |
| Success criteria | SC1–SC8, see PA1 report §6.3 |
| Prior-work snapshot | Pre-defense-1 (Oct 2026): proposal, evidence plan, literature review, comparisons, requirements, architecture, OpenAPI, wireframes, verification plan, backlog, CI. No application code; interviews pending |
| Responsibilities | Nurgaly — data, annotation, preprocessing, models, evaluation, inference logic. Ulan — architecture, API, DB, async pipeline, UI, Docker, tests, CI |
| Budget | 2 × 150 h over 10 weeks |
