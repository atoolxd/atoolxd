import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fetch_contributions as fc  # noqa: E402


def cell(date, level, tip, idx):
    cid = f"contribution-day-component-{idx}"
    return (
        f'<td data-date="{date}" id="{cid}" data-level="{level}" class="ContributionCalendar-day"></td>'
        f'<tool-tip for="{cid}" class="sr-only">{tip}</tool-tip>'
    )


def days(counts):
    return [{"date": f"2026-05-{i + 1:02d}", "count": c, "level": min(c, 4)} for i, c in enumerate(counts)]


class ParseDays(unittest.TestCase):
    def test_parse_days(self):
        # GitHub emits cells row by row (weekday-major), so input order is not date order
        html = cell("2026-05-02", 0, "No contributions on May 2nd.", 1) + cell(
            "2026-05-01", 2, "3 contributions on May 1st.", 0
        )
        self.assertEqual(
            fc.parse_days(html),
            [
                {"date": "2026-05-01", "count": 3, "level": 2},
                {"date": "2026-05-02", "count": 0, "level": 0},
            ],
        )

    def test_parse_comma(self):
        html = cell("2026-05-01", 4, "1,024 contributions on May 1st.", 0)
        self.assertEqual(fc.parse_days(html)[0]["count"], 1024)

    def test_parse_empty(self):
        self.assertEqual(fc.parse_days("<html></html>"), [])


class Stats(unittest.TestCase):
    def test_stats(self):
        s = fc.compute_stats(days([1, 2, 0, 3, 4, 0]))
        self.assertEqual(s["total"], 10)
        self.assertEqual(s["current_streak"], 2)
        self.assertEqual(s["longest_streak"], 2)
        self.assertEqual(s["busiest"], {"date": "2026-05-05", "count": 4})

    def test_streak_skips_today(self):
        self.assertEqual(fc.compute_stats(days([0, 1, 1, 0]))["current_streak"], 2)
        self.assertEqual(fc.compute_stats(days([0, 1, 1]))["current_streak"], 2)

    def test_stats_empty(self):
        s = fc.compute_stats([])
        self.assertEqual((s["total"], s["current_streak"], s["longest_streak"]), (0, 0, 0))
        self.assertEqual(s["busiest"]["count"], 0)


class Main(unittest.TestCase):
    def test_main_keeps_old_json(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "contributions.json")
            with open(out, "w", encoding="utf-8") as f:
                f.write('{"total": 683}')
            resp = mock.Mock(text="<html></html>")
            with mock.patch.object(fc.requests, "get", return_value=resp):
                self.assertEqual(fc.main(out), 1)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), '{"total": 683}')


if __name__ == "__main__":
    unittest.main()
