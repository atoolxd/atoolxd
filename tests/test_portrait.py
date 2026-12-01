import os
import sys
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import make_portrait as mp  # noqa: E402


def flat(v):
    return Image.new("L", (40, 40), v)


class ToAscii(unittest.TestCase):
    def test_shape(self):
        lines = mp.to_ascii(flat(128), flat(255), cols=10, rows=5)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(len(line) == 10 for line in lines))

    def test_extremes(self):
        self.assertEqual(mp.to_ascii(flat(255), flat(0), 8, 4), [" " * 8] * 4)  # outside the subject: blank
        self.assertEqual(mp.to_ascii(flat(0), flat(255), 8, 4), ["." * 8] * 4)  # darkest subject still outlined
        self.assertEqual(mp.to_ascii(flat(255), flat(255), 8, 4), ["@" * 8] * 4)

    def test_glyphs_brighten_in_order(self):
        b = mp.glyph_brightness()
        self.assertTrue(all(b[i] < b[i + 1] for i in range(len(b) - 1)), b)


if __name__ == "__main__":
    unittest.main()
