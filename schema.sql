PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS refresh(
 id INTEGER PRIMARY KEY, loaded_utc TEXT DEFAULT CURRENT_TIMESTAMP,
 source_rows INTEGER, accepted INTEGER, duplicates INTEGER, rejected INTEGER, snapshots INTEGER
);
CREATE TABLE IF NOT EXISTS exceptions(
 run_id INTEGER REFERENCES refresh, source_line INTEGER, reason TEXT, raw_record TEXT,
 PRIMARY KEY(run_id,source_line)
);
CREATE TABLE IF NOT EXISTS departments(dept TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS employees(employee TEXT PRIMARY KEY, hired TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS appointments(
 employee TEXT REFERENCES employees, dept TEXT REFERENCES departments,
 start TEXT NOT NULL, end TEXT, fte REAL NOT NULL CHECK(fte>0 AND fte<=1),
 PRIMARY KEY(employee,start), CHECK(end IS NULL OR start<end)
);
CREATE TABLE IF NOT EXISTS snapshots(
 month TEXT, employee TEXT REFERENCES employees, dept TEXT REFERENCES departments,
 fte REAL, previous_dept TEXT, PRIMARY KEY(month,employee)
);
