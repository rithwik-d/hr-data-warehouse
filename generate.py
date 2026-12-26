"""Rebuild the fictional university's three 2025 source extracts."""

import csv
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent
DEPTS = ["Arts & Sciences", "Engineering", "Student Affairs", "Libraries", "Finance", "Research"]


def write(folder, name, fields, rows):
    with (folder / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(rows)


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rng = Random(45204)
    departments = [(f"D{i+1}", name) for i, name in enumerate(DEPTS)]
    employees, appointments = [], []
    starts = [
        f"2025-{m:02}-01"
        for m, n in enumerate([6, 3, 2, 4, 2, 7, 7, 2, 4, 2, 3, 6], 1)
        for _ in range(n)
    ]
    exits = [
        f"2025-{m:02}-01" for m, n in enumerate([2, 2, 3, 3, 4, 3, 3, 2, 2], 4) for _ in range(n)
    ]
    for i in range(240):
        emp = f"E{i+1:03}"
        start = f"{2018+i%7}-{1+i%12:02}-01" if i < 192 else starts[i - 192]
        employees.append((emp, start))
        dept = rng.choices(range(6), weights=[25, 19, 17, 11, 13, 15])[0]
        fte = rng.choice([1, 1, 1, 1, 1, 0.75, 0.5])
        end = exits[i] if i < len(exits) else ""
        if 24 <= i < 48:
            change = f"2025-{1+i%12:02}-01"
            appointments.append((emp, departments[dept][0], start, change, fte))
            dept = (dept + rng.randint(1, 5)) % 6
            start = change
        appointments.append((emp, departments[dept][0], start, end, fte))
    appointments.extend(
        [
            appointments[0],
            ("E999", "D1", "2025-01-01", "", 1),
            ("E120", "D9", "2025-05-01", "", 1),
            ("E100", "D2", "2025-03-01", "2025-02-01", 1),
            ("E150", "D4", "2025-04-01", "", 0.5),
        ]
    )
    write(folder, "departments", "dept name", departments)
    write(folder, "employees", "employee hired", employees)
    write(folder, "appointments", "employee dept start end fte", appointments)


if __name__ == "__main__":
    generate(ROOT / "data")
