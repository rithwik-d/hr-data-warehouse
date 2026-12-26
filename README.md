# HR Data Warehouse & ETL Pipeline

A reproducible SQLite warehouse for a fictional university. A department transfer should preserve an employee's historical assignment and never look like a resignation. This project models each appointment as an effective-dated interval, then resolves one assignment per employee at each month-end.

## Run locally

Python 3.9+ with its standard SQLite module. No account or package installation required.

```sh
python3 pipeline.py
python3 -m unittest -v
```

The three inputs are committed under `data/`. Run `python3 generate.py` to regenerate them with the same seed. To use a separate input folder, run `python3 pipeline.py --source data --out build`. Use the exact column headers from the example files.

## Data contract and quality controls

- **employees.csv** has one row per employee and an ISO hire date. **departments.csv** maps department codes to unique names. Broken dimension keys fail the refresh.
- **appointments.csv** uses an inclusive start and exclusive end. An empty end is open. FTE must be above zero and at most one. One primary appointment is allowed at a time. The first valid interval wins if later intervals overlap.
- Exact repeated rows are suppressed. Unknown keys, invalid periods, invalid FTE and overlaps are recorded with the source line and original values. The demo has 269 input rows, 264 accepted rows, one duplicate and four other exceptions.
- A transaction replaces the dimensions, appointments and snapshot facts together. Each successful refresh appends a run and its exceptions. A failed database load rolls back. CSV exports follow the commit.
- The month-end join in [snapshots.sql](snapshots.sql) uses a recursive calendar and a lag window to track consecutive assignments. December 2024 contributes 192 opening rows. January–December 2025 contributes 2,496 employee-months across six departments and 240 distinct employees.

## Inspect the result

`build/warehouse.sqlite` is the local database. Open it with a SQLite client or use the exported files `refresh.csv`, `exceptions.csv` and `snapshots.csv` in the same folder.

```sql
SELECT month, previous_dept, dept, count(*) AS transfers
FROM snapshots
WHERE previous_dept <> dept
GROUP BY month, previous_dept, dept
ORDER BY month, previous_dept, dept;
```

The 24 internal moves appear once each. Pass the snapshot CSV to the [workforce dashboard](https://github.com/rithwik-d/university-workforce-dashboard) for reports. This educational dataset contains no university records. The model does not cover concurrent jobs or within-month changes that disappear before month-end.
