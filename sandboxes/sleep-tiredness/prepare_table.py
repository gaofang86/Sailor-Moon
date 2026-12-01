"""Prepare strictly next-calendar-day self-reported tiredness records.

No physiological composite or clinical fatigue label is constructed. All outputs
remain local until the creator approves the scientific specification.
"""
import csv
import hashlib
from datetime import date, timedelta
import json
import math
from pathlib import Path
import secrets
import numpy as np
from models import FEATURES, metrics, predict

ROOT = Path(__file__).resolve().parent
MOODS = ["ALERT", "HAPPY", "NEUTRAL", "RESTED/RELAXED", "SAD", "TENSE/ANXIOUS", "TIRED"]
METHODS = ["chance", "usual", "persistence", "ridge_sleep", "logistic_sleep", "ridge_full", "logistic_full"]


def number(text):
    try:
        value = float(text)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def records(source):
    expected = '82c84ee495be4b0ff636a8a44271ffb124e2358d9dd52012b529b897f3d54963'
    if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
        raise ValueError('Source differs from the reviewed LifeSnaps v4 daily export; review it before refitting')
    raw = list(csv.DictReader(source.open(encoding="utf-8-sig", newline="")))
    lookup = {}
    for row in raw:
        key = row["id"], date.fromisoformat(row["date"])
        if key in lookup:
            raise ValueError("Duplicate person/calendar date")
        lookup[key] = row
    keyfile = ROOT / "local" / "person_key.json"
    if keyfile.exists():
        codes = json.loads(keyfile.read_text())
    else:
        ids = sorted({r["id"] for r in raw})
        secrets.SystemRandom().shuffle(ids)
        codes = {identifier: f"P{i+1:03d}" for i, identifier in enumerate(ids)}
        keyfile.write_text(json.dumps(codes))
        keyfile.chmod(0o600)
    output = []
    for (person, previous_day), previous in lookup.items():
        target_day = previous_day + timedelta(days=1)
        target = lookup.get((person, target_day))
        if target is None or number(previous["minutesAsleep"]) is None:
            continue
        # Source dummy columns are max-pooled across a day. Place-only responses
        # produce all-zero moods and are not valid negative tiredness reports.
        if not any(number(target[m]) == 1 for m in MOODS):
            continue
        value = number(target["TIRED"])
        if value not in (0, 1):
            continue
        if not (date(2021, 5, 24) <= target_day <= date(2021, 7, 26)
                or date(2021, 11, 15) <= target_day <= date(2022, 1, 17)):
            continue
        output.append({"person": codes[person], "day": target_day.toordinal(), "outcome": value,
                       "features": {c: number(previous[c]) for c in FEATURES}})
    groups = {}
    for row in output:
        groups.setdefault(row["person"], []).append(row)
    # History-length eligibility is chosen before inspecting model scores.
    return [r for person in sorted(groups) if len(groups[person]) >= 20
            for r in sorted(groups[person], key=lambda x: x["day"])]


def split(rows, fraction=.2):
    train, test, gap = [], [], []
    for person in sorted({r["person"] for r in rows}):
        part = sorted([r for r in rows if r["person"] == person], key=lambda r: r["day"])
        n = max(4, int(np.ceil(len(part) * fraction)))
        held = part[-n:]
        cutoff = held[0]["day"] - 1
        train.extend(r for r in part[:-n] if r["day"] < cutoff)
        gap.extend(r for r in part[:-n] if r["day"] >= cutoff)
        test.extend(held)
    return train, test, gap


def purchase(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["person"], []).append(row)
    # Fixed equal-coverage sampling, not selected using outcome values.
    bought = []
    for group in groups.values():
        group = sorted(group, key=lambda r: r["day"])
        count = max(1, len(group) // 3)
        bought.extend(group[i] for i in np.linspace(0, len(group)-1, count, dtype=int))
    return bought


def run():
    rows = records(ROOT / "local/sources/lifesnaps_daily.csv")
    train, test, gap = split(rows)
    queried = purchase(train)
    development, validation, _ = split(train)
    development_queried = purchase(development)
    results = {"target": "Any recorded TIRED endorsement on the next calendar day; self-report",
               "selection": "At least 20 paired days; official study windows; observed mood day",
               "people": len({r['person'] for r in rows}), "rows": len(rows),
               "queryable": len(train), "held_out": len(test), "gap_rows": len(gap),
               "budget": len(queried), "development_budget": len(development_queried),
               "development": {}, "final": {}}
    for method in METHODS:
        results["development"][method] = metrics(validation, predict(development_queried, validation, method))
        results["final"][method] = metrics(test, predict(queried, test, method))
    # Participant-cluster bootstrap of a prespecified comparison. This reports
    # uncertainty, not an opportunity to pick a favourable split or threshold.
    reference = predict(queried, test, 'usual')
    candidate = predict(queried, test, 'logistic_sleep')
    y = np.array([r['outcome'] for r in test])
    difference = (candidate-y)**2 - (reference-y)**2
    people = sorted({r['person'] for r in test})
    sums = np.array([sum(difference[i] for i,r in enumerate(test) if r['person']==p) for p in people])
    counts = np.array([sum(r['person']==p for r in test) for p in people])
    draws = np.random.default_rng(20261201).integers(0,len(people),size=(2000,len(people)))
    boot = sums[draws].sum(axis=1)/counts[draws].sum(axis=1)
    results['sleep_vs_usual_brier'] = {'difference':float(difference.mean()),
        'participant_bootstrap_95_interval':np.percentile(boot,[2.5,97.5]).tolist(),
        'resamples':2000,'negative_favours_sleep':True}
    # Freeze individual records and split locally for reproducing the exact run.
    (ROOT / "local/prepared.json").write_text(json.dumps({"rows": rows, "train": train, "test": test,
          "gap": gap, "purchased": queried}, allow_nan=False))
    (ROOT / "local/model-results.json").write_text(json.dumps(results, indent=2, allow_nan=False))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    run()
