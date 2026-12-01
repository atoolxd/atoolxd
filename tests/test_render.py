import datetime
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import render_cards as rc  # noqa: E402

WIDTHS = {
    "hero.svg": 880, "heatmap.svg": 880, "title-building.svg": 880,
    "tile-ship.svg": 284, "tile-code.svg": 284, "tile-research.svg": 284,
    "project-zubbla.svg": 434, "project-rocketeers.svg": 434,
    "project-wavense.svg": 434, "project-wasm.svg": 434,
}


def fixture(empty=False):
    start = datetime.date(2025, 11, 30)
    days = [] if empty else [
        {"date": (start + datetime.timedelta(i)).isoformat(), "count": i % 5, "level": i % 5} for i in range(371)
    ]
    return {
        "user": "atoolxd", "updated": "2026-12-01",
        "total": 0 if empty else 683,
        "current_streak": 0 if empty else 5,
        "longest_streak": 0 if empty else 12,
        "busiest": {"date": None, "count": 0} if empty else {"date": "2026-01-11", "count": 25},
        "days": days,
    }


PORTRAIT = ["#" * 60] * 34


class Wrap(unittest.TestCase):
    def test_wrap_breaks_at_separator(self):
        self.assertEqual(rc.wrap("WASM inference benchmark · M.Sc. AI/ML", 13.5, 236),
                         ["WASM inference benchmark", "M.Sc. AI/ML"])

    def test_wrap_joins_short_segments(self):
        self.assertEqual(rc.wrap("a · b", 14, 400), ["a · b"])


class Render(unittest.TestCase):
    def render(self, data):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return rc.render_all(data, PORTRAIT, self.tmp.name)

    def read(self, name):
        with open(os.path.join(self.tmp.name, name), encoding="utf-8") as f:
            return f.read()

    def test_files(self):
        paths = self.render(fixture())
        self.assertEqual(sorted(os.path.basename(p) for p in paths), sorted(WIDTHS))
        self.assertTrue(all(os.path.exists(p) for p in paths))

    def test_valid_xml(self):
        self.render(fixture())
        for name, width in WIDTHS.items():
            svg = self.read(name)
            self.assertNotIn("<script", svg, name)
            self.assertEqual(ET.fromstring(svg).get("width"), str(width), name)

    def test_copy(self):
        self.render(fixture())
        self.assertIn("Atul Ballav Kharel", self.read("hero.svg"))
        self.assertIn("683", self.read("tile-code.svg"))
        self.assertIn("Lead Dev &amp; PM", self.read("project-rocketeers.svg"))

    def test_empty_data(self):
        paths = self.render(fixture(empty=True))
        self.assertEqual(len(paths), 10)
        for name in WIDTHS:
            ET.fromstring(self.read(name))
        self.assertNotIn("best day", self.read("heatmap.svg"))


if __name__ == "__main__":
    unittest.main()
