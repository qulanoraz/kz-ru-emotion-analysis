# 12. Standards and National Requirements Check

**Document ID:** DOC-12 · **Version:** 1.0 · **Date:** 27.12.2026 · **YouTrack:** DIP-47 · **Owner:** Ulan Orazbek

## 12.1 Purpose
This document records which guidance was checked, what applies to the project and what was deliberately not applied. The project uses the standards as guidance and does **not** claim conformity. Editions: ISO/IEC/IEEE 29148:2018 (confirmed 2024; a revision is in preparation) and ISO/IEC/IEEE 42010:2022.

## 12.2 ISO/IEC/IEEE 29148 (requirements)
| Guidance | Checked on | Result | Action |
|---|---|---|---|
| Each requirement is identified and traceable | FR, NFR, MLR in DOC-06; matrix §6.7 | Applied | IDs are used in tests, commits and backlog |
| Requirement is verifiable | NFR-01, NFR-02, FR-05 | Applied | Number, load and hardware are stated |
| Requirement is singular | FR-12, FR-15 | Partly | CSV / PDF and login / roles were combined; each part has its own AC and priority |
| Requirement is feasible | NFR-01, NFR-02 | Was unknown | Checked by PoC experiment E3, see ADR-05 |
| Requirement is necessary | FR-06, FR-10, FR-13 | Open | Marked [A]; confirmed or dropped after interviews |
| Stakeholder needs before system requirements | DOC-02 → DOC-06 | Applied | Evidence column in §6.2 |
| Separate StRS, SyRS and SRS documents | — | Not applied | One SRS is enough for a two-person project |

## 12.3 ISO/IEC/IEEE 42010 (architecture description)
| Concept | Where | Result |
|---|---|---|
| Stakeholders and concerns | DOC-07 §7.2.1, §12.4 below | Applied |
| Views governed by viewpoints | C4 context, container, component; UML use case, sequence, state; ER; deployment | Applied |
| Correspondences between views | DOC-07 §7.13; same component names in all views | Applied |
| Decisions with rationale | `docs/adr/`, DOC-05 | Applied |
| Architecture description language definition | — | Not applied: C4 and UML are already defined |

## 12.4 Concerns and views
| Stakeholder | Concern | View |
|---|---|---|
| Analyst | What can I do with the system? | Use case, mockups |
| Integrator | What do I call? | Context, OpenAPI |
| Developers | Who owns which part, how do parts talk? | Component, sequence |
| Administrator | Where does it run, where is the data? | Deployment, ER |
| Data subject / public body | What happens to my text? | Sequence, ER (retention) |

## 12.5 National requirements of the Republic of Kazakhstan
This list was prepared by the team from public sources. It is **not legal advice** and has **not yet been confirmed by the supervisor** (question Q10, DOC-11).

| Act | Why it may apply | What we do | Requirement |
|---|---|---|---|
| Law No. 94-V of 21.05.2013 "On Personal Data and Their Protection" (amended in 2026, including rules on data from public sources) | Reviews and appeals can contain names, phones, IIN | Masking before annotation; no raw data in Git; single texts are not stored; batches deleted after 30 days | NFR-09, MLR-08, AC-16.2 |
| Law No. 230-VIII of 17.11.2025 "On Artificial Intelligence" (in force since 18.01.2026) | The system is an AI system; the owner classifies its risk level (minimal, medium, high) | Preliminary self-assessment: minimal risk, because it supports an analyst and decides nothing about a person. Model card, model version in every answer, AI notice in the UI | NFR-17, NFR-18, AC-01.2 |
| Digital Code No. 255-VIII of 09.01.2026 (in force since July 2026) | Digital rights: deletion and anonymisation of data, review of decisions made by algorithms | Batch deletion; no automatic decisions; an analyst checks the result | FR-16, NFR-18 |
| Law on Languages of 11.07.1997 No. 151-I | Public bodies work with Kazakh and Russian | Both languages are processed; UI in Russian and English, Kazakh UI is Could | NFR-14 |

If a customer uses the system to decide about people (for example, to refuse service), the risk assessment must be repeated.
