"""Profile local candidate data without choosing a scientific target or publishing rows.

Run from any directory: python audit_data_sources.py
Inputs stay under local/sources; the aggregate report stays under local/.
No download, imputation, date reconstruction, target construction or train/test split.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import subprocess
import zipfile


MISSING = {"", "nan", "na", "n/a", "null", "none"}


def finite_number(value: str | None, *, decimal_comma: bool = False):
    """A decimal comma is supported only when the source explicitly uses it.

    Thousands separators and mixed comma/dot strings are deliberately not guessed.
    """
    if value is None or value.strip().lower() in MISSING:
        return None
    text = value.strip()
    if decimal_comma and "," in text:
        if "." in text or text.count(",") != 1:
            return None
        text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def read_csv(text: str, delimiter: str = ","):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), delimiter=delimiter)
    columns = reader.fieldnames or []
    if not columns or len(columns) != len(set(columns)):
        raise ValueError("Missing or repeated column headers")
    rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError("CSV row width does not match its header")
    return columns, rows


def table_profile(columns, rows):
    fingerprints = Counter(tuple(row[c] for c in columns) for row in rows)
    return {
        "rows": len(rows),
        "columns": columns,
        "exact_duplicate_excess_rows": sum(n - 1 for n in fingerprints.values()),
        "missing_by_column": {
            c: sum(row[c].strip().lower() in MISSING for row in rows) for c in columns
        },
    }


def distribution(values):
    values = sorted(values)
    return {"min": min(values), "max": max(values), "sorted_counts": values} if values else None


def next_day_pairs(rows, feature_column, target_column):
    """Exact calendar-day join; never use a person's next available observation.

    This is a completeness check, not a claim that the two measures are aligned
    physiologically. Duplicate person/date keys fail rather than multiply rows.
    """
    lookup = {}
    for row in rows:
        key = row["id"], date.fromisoformat(row["date"])
        if key in lookup:
            raise ValueError("Repeated person/date; next-day join would be ambiguous")
        lookup[key] = row
    pairs = []
    for (person, day), row in lookup.items():
        tomorrow = lookup.get((person, day + timedelta(days=1)))
        if (tomorrow is not None and finite_number(row[feature_column]) is not None
                and finite_number(tomorrow[target_column]) is not None):
            pairs.append((row, tomorrow))
    return pairs


def profile_lifesnaps(path: Path):
    columns, rows = read_csv(path.read_text(encoding="utf-8-sig"))
    required = {"id", "date", "minutesAsleep", "resting_hr"}
    if not required <= set(columns):
        raise ValueError("LifeSnaps columns changed; review the schema before profiling")
    pairs = next_day_pairs(rows, "minutesAsleep", "resting_hr")
    counts = Counter(row["id"] for row, _ in pairs)
    return {
        "source": "https://zenodo.org/records/7229547",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "table": table_profile(columns, rows),
        "people": len({r["id"] for r in rows}),
        "date_start": min(r["date"] for r in rows),
        "date_end": max(r["date"] for r in rows),
        "finite_rows_by_measure": {
            c: sum(finite_number(r[c]) is not None for r in rows)
            for c in ["minutesAsleep", "resting_hr", "rmssd", "nremhr", "bpm", "steps"]
        },
        "sleep_to_next_calendar_day_rhr_pairs": len(pairs),
        "paired_people": len(counts),
        "paired_records_per_person": distribution(counts.values()),
        "pair_definition": "minutesAsleep at date d and resting_hr at date d+1 for the same id, both finite; no imputation.",
        "eligibility_limit": "No minimum-history or study-enrolment window filter applied. Export dates extend beyond the described study rounds.",
        "target_limit": "RHR is a candidate device-derived physiological measure, not the specification's grip/reaction/glucose tiredness composite.",
    }


def profile_rest(path: Path):
    with zipfile.ZipFile(path) as archive:
        # Read only named tabular members. No extraction of paths from the archive.
        columns, rows = read_csv(archive.read("REST/daily_responses.csv").decode("utf-8-sig"))
        initial_columns, initial = read_csv(
            archive.read("REST/initial_questionnaire.csv").decode("utf-8-sig"), ";"
        )
        sensor_files = [n for n in archive.namelist()
                        if n.startswith("REST/actigraphy/") and n.endswith(".csv")]
    if not {"id", "weekday", "total_sleep_time", "handgrip_kg"} <= set(columns):
        raise ValueError("REST columns changed; review the new schema before profiling")
    paired = [r for r in rows if finite_number(r["handgrip_kg"], decimal_comma=True) is not None
              and finite_number(r["total_sleep_time"]) is not None]
    groups = defaultdict(list)
    for row in rows:
        groups[row["id"]].append(row)
    weekday_keys = Counter((r["id"], r["weekday"]) for r in rows)
    return {
        "source": "https://zenodo.org/records/16937033",
        "archive_md5": hashlib.md5(path.read_bytes()).hexdigest(),
        "archive_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "daily": table_profile(columns, rows),
        "initial_questionnaire": table_profile(initial_columns, initial),
        "actigraphy_files": len(sensor_files),
        "daily_people": len(groups),
        "raw_rows_per_person": distribution(map(len, groups.values())),
        "grip_nonempty": sum(bool(r["handgrip_kg"].strip()) for r in rows),
        "grip_decimal_comma_cells": sum("," in r["handgrip_kg"] for r in rows),
        "grip_finite_with_decimal_comma": sum(
            finite_number(r["handgrip_kg"], decimal_comma=True) is not None for r in rows),
        "sleep_grip_same_record_pairs": len(paired),
        "paired_people": len({r["id"] for r in paired}),
        "paired_records_per_person": distribution(Counter(r["id"] for r in paired).values()),
        "repeated_person_weekday_excess_rows": sum(n - 1 for n in weekday_keys.values()),
        "consecutive_repeated_weekdays_in_file_order": sum(
            a["weekday"] == b["weekday"] for group in groups.values()
            for a, b in zip(group, group[1:])),
        "chronology": "Weekday is not a unique date. File order is not a verified day index.",
        "pairing_limit": "Same-record completeness only; next-morning alignment is not yet verified.",
    }


def profile_whoop(root: Path):
    profiles = []
    for path in sorted((root / "contributions").glob("*/*/physiological_cycles.csv")):
        columns, rows = read_csv(path.read_text(encoding="utf-8-sig"))
        required = {"Cycle start time", "Resting heart rate (bpm)",
                    "Heart rate variability (ms)", "Asleep duration (min)"}
        if not required <= set(columns):
            raise ValueError("WHOOP columns changed; review the new schema before profiling")
        timestamps = [datetime.fromisoformat(r["Cycle start time"]) for r in rows]
        complete = [r for r in rows if all(finite_number(r[c]) is not None for c in
                    ("Resting heart rate (bpm)", "Heart rate variability (ms)", "Asleep duration (min)"))]
        counts = Counter(r["Cycle start time"] for r in rows)
        day_counts = Counter(t.date() for t in timestamps)
        profiles.append({
            "contribution": str(path.parent.relative_to(root)),
            "device": path.parent.parent.name,
            "table": table_profile(columns, rows),
            "cycle_timestamp_duplicate_excess_rows": sum(n - 1 for n in counts.values()),
            "cycle_calendar_date_duplicate_excess_rows": sum(n - 1 for n in day_counts.values()),
            "cycle_date_start": min(timestamps).date().isoformat() if timestamps else None,
            "cycle_date_end": max(timestamps).date().isoformat() if timestamps else None,
            "sleep_rhr_hrv_complete_rows": len(complete),
            "workout_file_present": (path.parent / "workouts.csv").is_file(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    if not profiles:
        raise ValueError("No WHOOP physiological cycle tables found")
    commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                            check=True, capture_output=True, text=True).stdout.strip()
    return {
        "source": "https://github.com/tanarchytan/whoop-dataset",
        "commit": commit,
        "contributor_folders": len(profiles),
        "unique_people_limit": "Folder count; cross-folder identity has not been independently verified.",
        "cycles": sum(p["table"]["rows"] for p in profiles),
        "sleep_rhr_hrv_complete_rows": sum(p["sleep_rhr_hrv_complete_rows"] for p in profiles),
        "contributions": profiles,
        "target_limit": "Recovery is a vendor score containing RHR/HRV information, not an independent performance test.",
        "alignment_limit": "A cycle's sleep and recovery share a sleep association; do not assume these are independent next-day measurements.",
    }


def shareable_summary(report):
    """Explicit allowlist: counts and provenance, no rows or contributor labels."""
    rest, whoop, life = (report[k] for k in ("rest", "whoop", "lifesnaps"))
    return {
        "purpose": report["purpose"],
        "rest": {k: rest[k] for k in ["source", "archive_sha256", "archive_md5", "daily_people",
                 "grip_nonempty", "grip_decimal_comma_cells", "grip_finite_with_decimal_comma",
                 "sleep_grip_same_record_pairs", "paired_people", "paired_records_per_person",
                 "consecutive_repeated_weekdays_in_file_order", "chronology", "pairing_limit"]}
                | {"daily_rows": rest["daily"]["rows"],
                   "exact_duplicate_excess_rows": rest["daily"]["exact_duplicate_excess_rows"]},
        "whoop": {k: whoop[k] for k in ["source", "commit", "contributor_folders", "cycles",
                  "sleep_rhr_hrv_complete_rows", "unique_people_limit", "target_limit", "alignment_limit"]}
                 | {"cycle_calendar_date_duplicate_excess_rows": sum(
                     p["cycle_calendar_date_duplicate_excess_rows"] for p in whoop["contributions"])},
        "lifesnaps": {k: life[k] for k in ["source", "sha256", "people", "date_start", "date_end",
                      "finite_rows_by_measure", "sleep_to_next_calendar_day_rhr_pairs", "paired_people",
                      "paired_records_per_person", "pair_definition", "eligibility_limit", "target_limit"]}
                     | {"daily_rows": life["table"]["rows"],
                        "exact_duplicate_excess_rows": life["table"]["exact_duplicate_excess_rows"]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sandbox", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--summary", type=Path,
                        help="Also write an explicitly shareable aggregate summary (no rows or contributor IDs).")
    args = parser.parse_args()
    local = args.sandbox.resolve() / "local"
    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "Candidate-source audit, not a validated scientific result or a ready sandbox.",
        "rest": profile_rest(local / "sources" / "rest.zip"),
        "whoop": profile_whoop(local / "sources" / "whoop"),
        "lifesnaps": profile_lifesnaps(local / "sources" / "lifesnaps_daily.csv"),
    }
    output = local / "data-audit.json"
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    output.chmod(0o600)
    print("Saved aggregate audit to local/data-audit.json; no rows published.")
    if args.summary:
        args.summary.write_text(json.dumps(shareable_summary(report), indent=2, allow_nan=False) + "\n")
        print("Wrote the requested shareable aggregate summary.")


if __name__ == "__main__":
    main()
