"""Single source of truth for the Capstone plan of PA2 (DOC-10 §10.12): effort, sprints, risks.

Generates docs/pm/capstone-backlog.csv and docs/pm/risk-register.csv and checks that dependencies come
first, that the weekly load is feasible and that all backlog IDs exist.

    python scripts/capstone_plan.py            # write files and print totals
    python scripts/capstone_plan.py --check    # checks only (used by pytest)
"""
import csv
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
N, U = "Nurgaly", "Ulan"
CAPACITY = 15            # hours per person per week (150 h / 10 weeks)
RATE = 2500              # KZT per hour, planning assumption for valuing student work, not a market quote
USD = 456.73             # official KZT/USD rate of the National Bank for 26-28.12.2026
WEEKS = {4: "28.12-03.01", 5: "04.01-10.01", 6: "11.01-17.01", 7: "18.01-24.01",
         8: "25.01-31.01", 9: "01.02-07.02", 10: "08.02-14.02"}

# priority, key, task, owner, (optimistic, likely, pessimistic) h, first week, last week, depends on, requirements, result
TASKS = [
 (1, "DIP-22a", "Calibration round (100 texts), guidelines v1", N, (3, 5, 8), 4, 4, "", "MLR-02", "κ on calibration"),
 (2, "DIP-20", "Sampling and anonymisation pipeline", N, (3, 5, 9), 4, 4, "", "MLR-08", "pool of 3,000+ texts"),
 (3, "DIP-4a", "Interviews INT-02, INT-04", N, (2, 3, 5), 4, 5, "", "H1-H5", "anonymised notes"),
 (4, "DIP-22b", "Annotate 3,000 kk / mixed texts", N, (17, 21, 32), 5, 6, "DIP-20,DIP-22a", "MLR-02", "corpus v1, κ report"),
 (5, "DIP-21", "Language ID to AC-02.3 target, normaliser", N, (3, 5, 9), 5, 6, "DIP-20", "FR-02, FR-23", "TC-ML-07 passes"),
 (6, "DIP-24", "Splits, frozen test set", N, (1, 2, 4), 6, 6, "DIP-22b", "MLR-03, MLR-04", "SHA-256 of test set"),
 (7, "DIP-25", "TF-IDF and mBERT baselines, report generator", N, (6, 9, 14), 7, 7, "DIP-24", "MLR-05", "per-slice tables"),
 (8, "DIP-28", "Fine-tune XLM-R-base, 3 seeds", N, (8, 12, 21), 7, 8, "DIP-24", "MLR-01, MLR-06", "model v0.1.0"),
 (9, "DIP-26", "INT8 export, real model in the ML service", N, (4, 6, 11), 8, 8, "DIP-28", "FR-01, FR-03, NFR-01", "stub replaced"),
 (10, "DIP-42", "Final evaluation, error analysis, model card", N, (5, 7, 11), 9, 9, "DIP-25,DIP-26", "MLR-05, NFR-17", "evaluation report"),
 (11, "DIP-47a", "Course reports, supervisor reviews (ML)", N, (4, 6, 9), 4, 10, "", "-", "reports, DOC-11"),
 (12, "DIP-43a", "Usability sessions, final fixes (ML)", N, (4, 6, 10), 10, 10, "DIP-37", "NFR-13", "session notes"),
 (1, "DIP-4b", "Interviews INT-01, INT-03, INT-05", U, (3, 5, 8), 4, 5, "", "H1-H5", "anonymised notes"),
 (2, "DIP-30", "Database schema and migration", U, (3, 5, 8), 4, 4, "", "FR-05, FR-08", "Alembic 0001"),
 (3, "DIP-31", "API skeleton, errors, /analyze, /health", U, (6, 9, 14), 4, 5, "DIP-30", "FR-01, FR-04, FR-18", "TC-INT-01, 02, 16"),
 (4, "DIP-22c", "Second annotator (100 + 450 texts)", U, (3, 4, 6), 4, 6, "DIP-20", "MLR-02", "double labels"),
 (5, "DIP-32", "Batch upload and file parser", U, (5, 7, 12), 5, 5, "DIP-31", "FR-05", "TC-INT-03, 04"),
 (6, "DIP-33", "Celery worker, states, retries", U, (7, 11, 19), 6, 6, "DIP-32", "FR-07, NFR-05", "TC-INT-05, 09"),
 (7, "DIP-34", "Results and statistics endpoints", U, (4, 6, 10), 7, 7, "DIP-33", "FR-08, FR-09", "TC-INT-06, 07"),
 (8, "DIP-35", "API keys and login", U, (4, 6, 10), 8, 8, "DIP-31", "FR-14, FR-15", "TC-INT-12, 13"),
 (9, "DIP-37", "Web UI: upload, progress, dashboard, table", U, (12, 16, 27), 7, 9, "DIP-34", "FR-11, NFR-14", "TC-E2E-01"),
 (10, "DIP-38", "CSV export", U, (1, 2, 4), 9, 9, "DIP-34", "FR-12", "TC-INT-10"),
 (11, "DIP-39", "Docker Compose, Nginx, CI", U, (4, 6, 10), 9, 9, "DIP-33", "NFR-07, NFR-10-12", "clean-host start"),
 (12, "DIP-40", "Load tests, fixes", U, (3, 5, 9), 10, 10, "DIP-26,DIP-39", "NFR-01-03", "TC-LOAD-01, 02"),
 (13, "DIP-43b", "Usability sessions, release", U, (3, 4, 7), 10, 10, "DIP-37", "NFR-13", "SUS, tag"),
 (14, "DIP-47b", "Course reports, board, supervisor log", U, (4, 6, 9), 4, 10, "", "-", "reports, DOC-11"),
]

P_PCT = {1: 5, 2: 15, 3: 35, 4: 60, 5: 85}      # probability scale -> planning percentage
# id, category, risk, P, I, hours lost, direct cost KZT, owner, strategy, response, trigger
RISKS = [
 ("R1", "Data", "Fewer than 3,000 emotion-labelled kk/mixed texts, rare classes (fear, surprise) almost empty", 4, 5, 25, 0, N,
  "Mitigate", "Pool enriched by keywords and low ratings; weekly count; fallback: 4 classes after supervisor approval", "< 1,500 texts by 12.01"),
 ("R2", "Data", "Inter-annotator agreement κ < 0.60", 3, 4, 12, 0, N,
  "Mitigate", "Calibration round before bulk labelling; adjudication; merge inseparable classes", "κ < 0.50 on calibration"),
 ("R3", "ML", "XLM-R does not beat TF-IDF on the mixed slice", 3, 4, 14, 0, N,
  "Mitigate / accept", "At least 200 mixed test texts; mDeBERTa run; honest negative result is reported", "pilot ΔF1 ≤ 0"),
 ("R4", "Financial", "Free GPU quota is not enough, paid GPU units are needed", 3, 3, 4, round(3 * 9.99 * USD), N,
  "Accept with budget", "University GPU first, then Kaggle / Colab free; cap of 3 Colab packs (3 x 100 units, $9.99 each)", "no GPU run by 18.01"),
 ("R5", "Evidence", "Interviews are not held, H1-H5 stay assumptions", 4, 3, 8, 0, U,
  "Mitigate", "20-minute online format; alumni and internship contacts; data analysis as second evidence", "< 2 interviews by 10.01"),
 ("R6", "Schedule", "Backend and ML service do not fit together", 1, 4, 12, 0, U,
  "Mitigate", "Both services run together since the midterm prototype; integration tests in CI", "contract test fails"),
 ("R7", "Technical", "CPU latency of XLM-R breaks NFR-01 / NFR-02", 1, 3, 10, 0, N,
  "Mitigated by PoC", "INT8 export (ADR-05); check accuracy loss ≤ 0.01 Macro-F1; fallback distilled model", "p95 > 800 ms"),
 ("R9", "Team", "A member is unavailable for more than one week", 2, 5, 30, 0, U,
  "Mitigate", "Cross-review of every PR; drop Should items first; other member takes Must tasks", "two missed syncs"),
 ("R10", "Legal", "Personal data in texts, or source terms forbid reuse", 2, 4, 14, 0, N,
  "Avoid", "Only licensed corpora; masking before annotation; no raw data in Git; supervisor confirms legal list", "IIN or phone found in sample"),
 ("R15", "ML", "Weaker quality on Kazakh typed without Kazakh letters", 4, 3, 10, 0, N,
  "Mitigate / accept", "At least 20 % of such texts in the corpus; separate test slice; folding only as a feature (ADR-06)", "slice gap > 0.05"),
 ("R16", "Schedule", "Holidays and exam period reduce capacity, MVP is late", 3, 4, 20, 0, U,
  "Mitigate", "Critical tasks first; Celery -> BackgroundTasks fallback; UI limited to 3 screens", "< 60 % of sprint done"),
 ("R19", "Team", "A member cannot explain a part that was written with AI help (graded 0)", 3, 4, 12, 0, U,
  "Mitigate", "Code walkthrough by both members before every review; each owner changes and tests own module", "open question after a walkthrough"),
 ("R20", "ML", "The first model (weak labels) is taken for the final result, or its errors hurt trust", 2, 3, 6, 0, N,
  "Mitigate", "AI notice in UI; model_version in every answer; weak-label scores reported separately", "score quoted without its limits"),
 ("R17", "Financial", "Demo server (4 vCPU, 16 GB) has to be rented for 2 months", 2, 2, 3, 60000, U,
  "Avoid", "Demo on own laptop with Docker; university server as second option; rent only for load tests", "laptop < 16 GB RAM"),
 ("R18", "Financial", "Paid annotators are needed to reach the corpus size", 2, 3, 4, 45000, N,
  "Avoid", "Own annotation first; buy at most 1,500 labels (planning price 30 KZT per label)", "R1 trigger fires"),
]


def pert(t):
    return (t[0] + 4 * t[1] + t[2]) / 6


def sd(t):
    return (t[2] - t[0]) / 6


def summary():
    out = {}
    for who in (N, U):
        ts = [t[4] for t in TASKS if t[3] == who]
        out[who] = {"likely": sum(t[1] for t in ts), "pert": sum(map(pert, ts)),
                    "sd": math.sqrt(sum(sd(t) ** 2 for t in ts))}
    return out


def weekly_load():
    load = {w: {N: 0.0, U: 0.0} for w in WEEKS}
    for _, _, _, who, h, a, b, *_ in TASKS:
        for w in range(a, b + 1):
            load[w][who] += pert(h) / (b - a + 1)
    return load


def risk_rows():
    rows = []
    for rid, cat, text, p, i, hours, direct, owner, strat, resp, trig in RISKS:
        cost = hours * RATE + direct
        rows.append({"ID": rid, "Category": cat, "Risk": text, "P": p, "I": i, "Score": p * i, "P %": P_PCT[p],
                     "Hours": hours, "Direct cost, KZT": direct, "Cost if it happens, KZT": cost,
                     "Expected value, KZT": round(cost * P_PCT[p] / 100), "Owner": owner, "Strategy": strat,
                     "Response": resp, "Trigger": trig})
    return sorted(rows, key=lambda r: -r["Score"])


def check():
    errors = []
    by_key = {t[1]: t for t in TASKS}
    known = {row["Issue ID"] for row in csv.DictReader(open(ROOT / "docs/pm/backlog.csv", encoding="utf-8-sig"))}
    for t in TASKS:
        if t[1].rstrip("abc") not in known:
            errors.append(f"{t[1]} not in backlog.csv")
        if not t[4][0] <= t[4][1] <= t[4][2]:
            errors.append(f"{t[1]}: bad estimate")
        for d in filter(None, t[7].split(",")):
            if d not in by_key:
                errors.append(f"{t[1]}: unknown dependency {d}")
            elif by_key[d][5] > t[5] or by_key[d][6] > t[6]:
                errors.append(f"{t[1]} is planned before {d}")
    for w, load in weekly_load().items():
        for who, h in load.items():
            if h > CAPACITY * 1.25:
                errors.append(f"week {w}: {who} has {h:.1f} h")
    for who, s in summary().items():
        if s["pert"] > CAPACITY * len(WEEKS):
            errors.append(f"{who}: {s['pert']:.0f} h > capacity")
    return errors


def main():
    errors = check()
    if errors:
        sys.exit("\n".join(errors))
    if "--check" in sys.argv:
        return
    with open(ROOT / "docs/pm/capstone-backlog.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Owner", "Priority", "Issue", "Task", "Optimistic h", "Likely h", "Pessimistic h", "PERT h", "SD h",
                    "Start week", "End week", "Depends on", "Requirements", "Result"])
        for p, k, title, who, h, a, b, dep, req, res in TASKS:
            w.writerow([who, p, k, title, *h, round(pert(h), 1), round(sd(h), 1), a, b, dep, req, res])
    rows = risk_rows()
    with open(ROOT / "docs/pm/risk-register.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for who, s in summary().items():
        print(f"{who}: likely {s['likely']} h, PERT {s['pert']:.1f} h, SD {s['sd']:.1f} h, capacity {CAPACITY * len(WEEKS)} h")
    for w, load in weekly_load().items():
        print(f"W{w} {WEEKS[w]}: " + ", ".join(f"{k} {v:.1f}" for k, v in load.items()))
    print("Expected risk cost:", sum(r["Expected value, KZT"] for r in rows), "KZT;",
          "direct only:", round(sum(r["Direct cost, KZT"] * r["P %"] / 100 for r in rows)), "KZT")


if __name__ == "__main__":
    main()
