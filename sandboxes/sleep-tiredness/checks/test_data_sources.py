"""Regression tests with invented fixtures. No participant records are embedded."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("audit", Path(__file__).parents[1] / "audit_data_sources.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def test_decimal_comma_is_explicit(self):
        self.assertEqual(audit.finite_number("12,75", decimal_comma=True), 12.75)
        self.assertIsNone(audit.finite_number("12,75"))
        self.assertIsNone(audit.finite_number("1,234.5", decimal_comma=True))
        self.assertIsNone(audit.finite_number("1,2,3", decimal_comma=True))

    def test_missing_and_nonfinite_are_not_measurements(self):
        for text in [None, "", " NA ", "nan", "inf", "-inf", "invalid"]:
            self.assertIsNone(audit.finite_number(text, decimal_comma=True))
        self.assertEqual(audit.finite_number("0"), 0)

    def test_quoted_comma_stays_in_one_cell(self):
        cols, rows = audit.read_csv('id,grip\na,"12,75"\n')
        self.assertEqual(cols, ["id", "grip"])
        self.assertEqual(rows[0]["grip"], "12,75")

    def test_semicolon_header_can_contain_commas(self):
        cols, rows = audit.read_csv('id;value, units\na;1\n', ";")
        self.assertEqual(cols, ["id", "value, units"])
        self.assertEqual(len(rows), 1)

    def test_bad_row_width_fails_instead_of_silent_data_loss(self):
        for text in ['id,value\na,1,2\n', 'id,value\na\n', 'id,id\na,b\n']:
            with self.assertRaises(ValueError):
                audit.read_csv(text)

    def test_duplicate_excess_and_missing_denominators(self):
        cols, rows = audit.read_csv('id,value\na,1\na,1\nb,NA\nc,\n')
        p = audit.table_profile(cols, rows)
        self.assertEqual(p["rows"], 4)
        self.assertEqual(p["exact_duplicate_excess_rows"], 1)
        self.assertEqual(p["missing_by_column"]["value"], 2)

    def test_exact_next_day_does_not_bridge_missing_dates(self):
        rows = [{"id": "fixture", "date": "2000-01-01", "sleep": "4", "rhr": "60"},
                {"id": "fixture", "date": "2000-01-03", "sleep": "5", "rhr": "61"}]
        self.assertEqual(audit.next_day_pairs(rows, "sleep", "rhr"), [])

    def test_next_day_join_does_not_cross_people(self):
        rows = [{"id": "a", "date": "2000-01-01", "sleep": "4", "rhr": "60"},
                {"id": "b", "date": "2000-01-02", "sleep": "5", "rhr": "61"}]
        self.assertEqual(audit.next_day_pairs(rows, "sleep", "rhr"), [])

    def test_next_day_join_rejects_duplicate_keys(self):
        row = {"id": "fixture", "date": "2000-01-01", "sleep": "4", "rhr": "60"}
        with self.assertRaises(ValueError):
            audit.next_day_pairs([row, row], "sleep", "rhr")

    def test_next_day_join_checks_both_measurements(self):
        rows = [{"id": "fixture", "date": "2000-01-01", "sleep": "4", "rhr": "60"},
                {"id": "fixture", "date": "2000-01-02", "sleep": "5", "rhr": "61"}]
        self.assertEqual(len(audit.next_day_pairs(rows, "sleep", "rhr")), 1)
        rows[1]["rhr"] = "nan"
        self.assertEqual(audit.next_day_pairs(rows, "sleep", "rhr"), [])


if __name__ == "__main__":
    unittest.main()
