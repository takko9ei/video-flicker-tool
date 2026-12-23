"""Unit tests for backend.ranges (stdlib only)."""

import unittest

from ranges import RangeNotSatisfiable, parse_range


class ParseRangeTest(unittest.TestCase):
    def test_closed_range_is_inclusive(self):
        self.assertEqual(parse_range("bytes=2-5", 10), (2, 5))
        self.assertEqual(parse_range("bytes=0-0", 10), (0, 0))

    def test_open_end(self):
        self.assertEqual(parse_range("bytes=3-", 10), (3, 9))

    def test_suffix(self):
        self.assertEqual(parse_range("bytes=-3", 10), (7, 9))
        self.assertEqual(parse_range("bytes=-15", 10), (0, 9))

    def test_end_clamped_to_last_byte(self):
        self.assertEqual(parse_range("bytes=8-25", 10), (8, 9))

    def test_start_at_or_beyond_eof(self):
        for header in ("bytes=10-", "bytes=15-20"):
            with self.subTest(header=header), self.assertRaises(RangeNotSatisfiable):
                parse_range(header, 10)

    def test_reversed_range(self):
        with self.assertRaises(ValueError):
            parse_range("bytes=6-5", 10)

    def test_malformed_ranges(self):
        for header in (
            "", "abc", "bytes=abc-", "bytes=1-x", "bytes=-", "bytes=1",
            "frames=0-1", "bytes=-1-2", "bytes=1--2", "bytes=+1-2",
        ):
            with self.subTest(header=header), self.assertRaises(ValueError):
                parse_range(header, 10)

    def test_multiple_ranges(self):
        with self.assertRaises(ValueError):
            parse_range("bytes=0-1,3-4", 10)

    def test_empty_file(self):
        for header in ("bytes=0-0", "bytes=0-", "bytes=-1"):
            with self.subTest(header=header), self.assertRaises(RangeNotSatisfiable):
                parse_range(header, 0)

    def test_zero_length_suffix(self):
        with self.assertRaises(RangeNotSatisfiable):
            parse_range("bytes=-0", 10)


if __name__ == "__main__":
    unittest.main()
