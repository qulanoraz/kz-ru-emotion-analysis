"""Earned value, velocity and burndown for the Capstone (DOC-10 §10.13).

Input: docs/pm/progress.csv. Baseline = effort budget of PA1 (300 h, 10 weeks), planned evenly over the
weeks of each activity. "Done %" is set by both members from the evidence column, not from hours spent.
Actual cost: docs/pm/actual-hours.csv, hours of each member by kind of work. For Weeks 1-3 they were
estimated from memory, not tracked, so cost variance is known per member but not per activity.

    python scripts/progress.py            # prints the table and draws docs/pm/burndown.png (needs matplotlib)
    python scripts/progress.py --json
"""
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
WEEKS = 10


def load():
    with open(ROOT / "docs" / "pm" / "progress.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def actual_hours():
    with open(ROOT / "docs" / "pm" / "actual-hours.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {o: sum(float(r[o]) for r in rows) for o in ("Nurgaly", "Ulan")}


def planned(row, week):
    start, end = int(row["Start week"]), int(row["End week"])
    share = min(max((week - start + 1) / (end - start + 1), 0), 1)
    return float(row["Budget h"]) * share


def compute():
    rows = load()
    snapshots = sorted(int(m.group(1)) for m in (re.match(r"Done % W(\d+)$", c) for c in rows[0]) if m)
    week = snapshots[-1]
    bac = sum(float(r["Budget h"]) for r in rows)

    def ev(sel, w):
        return sum(float(r["Budget h"]) * float(r[f"Done % W{w}"]) / 100 for r in sel)

    hours = actual_hours()

    def metrics(sel, ac=None):
        pv, e = sum(planned(r, week) for r in sel), ev(sel, week)
        m = {"BAC": sum(float(r["Budget h"]) for r in sel), "PV": pv, "EV": e, "AC": ac, "SV": e - pv, "SPI": e / pv if pv else None,
             "CV": None if ac is None else e - ac, "CPI": e / ac if ac else None}
        return {k: None if v is None else round(v, 2) for k, v in m.items()}

    history = {0: bac, **{w: round(bac - ev(rows, w), 1) for w in snapshots}}
    return {"week": week, "total": metrics(rows, sum(hours.values())),
            "by_owner": {o: metrics([r for r in rows if r["Owner"] == o], hours[o]) for o in ("Nurgaly", "Ulan")},
            "activities": [{"name": r["Activity"], "owner": r["Owner"], "done": float(r[f"Done % W{week}"]),
                            "evidence": r["Evidence"], **metrics([r])} for r in rows],
            "planned_remaining": [round(bac - sum(planned(r, w) for r in rows), 1) for w in range(WEEKS + 1)],
            "remaining": history, "velocity_h_per_week": round(ev(rows, week) / week, 1)}


def chart(d):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3), dpi=200)
    ax.plot(range(WEEKS + 1), d["planned_remaining"], color="#8a919c", ls="--", lw=1.6)
    xs, ys = list(d["remaining"]), list(d["remaining"].values())
    ax.plot(xs, ys, color="#2f5bd3", marker="o", lw=2.2)
    for x, y in zip(xs, ys):
        ax.annotate(f"{y:.0f} h", (x, y), textcoords="offset points", xytext=(6, 6), color="#2f5bd3", fontsize=9)
    ax.annotate("planned", (7, d["planned_remaining"][7]), textcoords="offset points", xytext=(6, 6), color="#5c636e", fontsize=9)
    ax.annotate("remaining work", (xs[-1], ys[-1]), textcoords="offset points", xytext=(-10, -14), ha="right", color="#2f5bd3", fontsize=9)
    ax.set(xlabel="Course week", ylabel="Remaining budget, h", xticks=range(WEEKS + 1), ylim=(0, d["total"]["BAC"] * 1.1))
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e8eaee")
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "pm" / "burndown.png")


if __name__ == "__main__":
    data = compute()
    if "--json" in sys.argv:
        print(json.dumps(data))
    else:
        chart(data)
        print("week", data["week"], "| velocity", data["velocity_h_per_week"], "h/week |", data["total"])
        for name, m in data["by_owner"].items():
            print(name, m)
        for a in data["activities"]:
            print(f"{a['owner']:8}{a['name'][:42]:44}{a['done']:4.0f} %  EV {a['EV']:5.1f}  PV {a['PV']:5.1f}  SV {a['SV']:+6.1f}")
