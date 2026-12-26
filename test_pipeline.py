import sqlite3
import tempfile
import unittest
from pathlib import Path
from generate import generate
from pipeline import refresh, validate


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        generate(self.base)
        self.out = self.base / "out"
        self.stats = refresh(self.base, self.out)
        self.db = sqlite3.connect(self.out / "warehouse.sqlite")
        self.addCleanup(self.db.close)

    def test_control_totals_and_referential_integrity(self):
        self.assertEqual(
            self.stats,
            dict(source_rows=269, accepted=264, duplicates=1, rejected=4, snapshots=2496),
        )
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())
        self.assertEqual(self.db.execute("SELECT count(*) FROM employees").fetchone()[0], 240)
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM snapshots WHERE month='2024-12'").fetchone()[0],
            192,
        )

    def test_rejection_reasons_and_invalid_inputs(self):
        self.assertEqual(
            {r[0] for r in self.db.execute("SELECT reason FROM exceptions")},
            {
                "unknown employee",
                "unknown department",
                "invalid period",
                "overlapping appointment",
                "duplicate",
            },
        )
        for start, fte, reason in [
            ("2025-02-29", "1", "invalid date"),
            ("2025-02-01", "nan", "invalid FTE"),
            ("2025-02-01", "1.1", "invalid FTE"),
            ("2010-01-01", "1", "invalid period"),
        ]:
            self.assertEqual(
                validate(("A", "D", start, "", fte), {"A": "2020-01-01"}, {"D"}, {}), reason
            )

    def test_effective_dates_and_transfers(self):
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM snapshots WHERE previous_dept<>dept").fetchone()[
                0
            ],
            24,
        )
        months = self.db.execute(
            "SELECT month FROM snapshots WHERE employee='E001' ORDER BY month"
        ).fetchall()
        self.assertEqual(months, [("2024-12",), ("2025-01",), ("2025-02",), ("2025-03",)])

    def test_refresh_preserves_history_without_duplicating_facts(self):
        before = (self.out / "snapshots.csv").read_bytes()
        self.assertEqual(refresh(self.base, self.out), self.stats)
        self.assertEqual(before, (self.out / "snapshots.csv").read_bytes())
        self.assertEqual(self.db.execute("SELECT count(*) FROM exceptions").fetchone()[0], 10)

    def test_failed_refresh_rolls_back(self):
        with (self.base / "departments.csv").open("a") as f:
            f.write("D1,Duplicate key\n")
        with self.assertRaises(sqlite3.IntegrityError):
            refresh(self.base, self.out)
        self.assertEqual(self.db.execute("SELECT count(*) FROM appointments").fetchone()[0], 264)
        self.assertEqual(self.db.execute("SELECT count(*) FROM refresh").fetchone()[0], 1)
