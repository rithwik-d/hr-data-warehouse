"""Validate, refresh SQLite atomically and export the reporting contract."""

import argparse
import csv
import json
import math
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(folder, name, columns):
    with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        if next(rows, None) != columns.split():
            raise ValueError(f"Unexpected columns in {name}")
        return list(map(tuple, rows))


def iso(value):
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("expected ISO date")
    return value


def validate(row, employees, departments, periods):
    if len(row) != 5:
        return "wrong field count"
    emp, dept, start, end, fte = row
    if emp not in employees:
        return "unknown employee"
    if dept not in departments:
        return "unknown department"
    try:
        if iso(start) < employees[emp] or (end and iso(end) <= start):
            return "invalid period"
    except ValueError:
        return "invalid date"
    try:
        if not math.isfinite(float(fte)) or not 0 < float(fte) <= 1:
            return "invalid FTE"
    except ValueError:
        return "invalid FTE"
    if any((not end or s < end) and (not e or start < e) for s, e in periods.get(emp, [])):
        return "overlapping appointment"
    return None


def refresh(source, out):
    out.mkdir(parents=True, exist_ok=True)
    depts = read(source, "departments", "dept name")
    people = read(source, "employees", "employee hired")
    records = read(source, "appointments", "employee dept start end fte")
    employees = {key: iso(hired) for key, hired in people}
    if any(not key.strip() or not val.strip() for key, val in depts + people):
        raise ValueError("blank dimension field")
    departments = dict(depts)
    seen, periods, clean, issues = set(), {}, [], []
    duplicates = 0
    for line, row in enumerate(records, 2):
        if row in seen:
            reason = "duplicate"
            duplicates += 1
        else:
            seen.add(row)
            reason = validate(row, employees, departments, periods)
        if reason:
            issues.append((line, reason, json.dumps(row)))
            continue
        emp, dept, start, end, fte = row
        periods.setdefault(emp, []).append((start, end))
        clean.append((emp, dept, start, end or None, float(fte)))
    db = sqlite3.connect(out / "warehouse.sqlite")
    try:
        db.executescript((ROOT / "schema.sql").read_text())
        with db:
            for table in ("snapshots", "appointments", "employees", "departments"):
                db.execute("DELETE FROM " + table)
            db.executemany("INSERT INTO departments VALUES (?,?)", depts)
            db.executemany("INSERT INTO employees VALUES (?,?)", people)
            db.executemany("INSERT INTO appointments VALUES (?,?,?,?,?)", clean)
            db.execute((ROOT / "snapshots.sql").read_text())
            count = db.execute(
                "SELECT count(*) FROM snapshots WHERE month LIKE '2025-%'"
            ).fetchone()[0]
            stats = dict(
                source_rows=len(records),
                accepted=len(clean),
                duplicates=duplicates,
                rejected=len(issues) - duplicates,
                snapshots=count,
            )
            run = db.execute(
                "INSERT INTO refresh(source_rows,accepted,duplicates,rejected,snapshots) VALUES (?,?,?,?,?)",
                tuple(stats.values()),
            ).lastrowid
            db.executemany("INSERT INTO exceptions VALUES (?,?,?,?)", [(run, *i) for i in issues])
        for name, query in {
            "snapshots": "SELECT month,employee,dept,name,fte FROM snapshots JOIN departments USING(dept) ORDER BY month,employee",
            "exceptions": "SELECT * FROM exceptions ORDER BY run_id,source_line",
            "refresh": "SELECT * FROM refresh ORDER BY id",
        }.items():
            cursor = db.execute(query)
            temp = out / (name + ".tmp")
            with temp.open("w", newline="", encoding="utf8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow([col[0] for col in cursor.description])
                writer.writerows(cursor)
            temp.replace(out / (name + ".csv"))
        return stats
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "data")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    args = parser.parse_args()
    print(json.dumps(refresh(args.source, args.out), indent=2))
