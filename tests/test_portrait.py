import os
import sys
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import make_portrait as mp  # noqa: E402


class ToAscii(unittest.TestCase):
    def test_shape(self):
        lines = mp.to_ascii(Image.new("L", (100, 100), 128), cols=10, rows=5)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(len(line) == 10 for line in lines))

    def test_extremes(self):
        self.assertEqual(mp.to_ascii(Image.new("L", (40, 40), 0), 8, 4), [" " * 8] * 4)
        self.assertEqual(mp.to_ascii(Image.new("L", (40, 40), 255), 8, 4), ["@" * 8] * 4)


if __name__ == "__main__":
    unittest.main()
