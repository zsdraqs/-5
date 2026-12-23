import unittest
from main import Point, Segment, Rect, clip_cohen_sutherland, clip_sequential, clip_midpoint


class ClippingTests(unittest.TestCase):
    def setUp(self):
        self.rect = Rect(-5, -4, 5, 4)

    def assertSegmentAlmostEqual(self, actual, expected, places=3):
        self.assertIsNotNone(actual)
        values_a = (actual.start.x, actual.start.y, actual.end.x, actual.end.y)
        values_e = (expected.start.x, expected.start.y, expected.end.x, expected.end.y)
        for a, e in zip(values_a, values_e):
            self.assertAlmostEqual(a, e, places=places)

    def test_fully_inside(self):
        s = Segment(Point(-1, 1), Point(2, 3))
        for fn in (clip_cohen_sutherland, clip_sequential, clip_midpoint):
            self.assertSegmentAlmostEqual(fn(s, self.rect), s)

    def test_fully_outside(self):
        s = Segment(Point(-8, 6), Point(-6, 7))
        for fn in (clip_cohen_sutherland, clip_sequential, clip_midpoint):
            self.assertIsNone(fn(s, self.rect))

    def test_horizontal_crossing(self):
        s = Segment(Point(-8, 2), Point(8, 2))
        expected = Segment(Point(-5, 2), Point(5, 2))
        self.assertSegmentAlmostEqual(clip_cohen_sutherland(s, self.rect), expected)
        self.assertSegmentAlmostEqual(clip_sequential(s, self.rect), expected)
        self.assertSegmentAlmostEqual(clip_midpoint(s, self.rect), expected, places=2)

    def test_vertical_crossing(self):
        s = Segment(Point(1, -7), Point(1, 7))
        expected = Segment(Point(1, -4), Point(1, 4))
        self.assertSegmentAlmostEqual(clip_cohen_sutherland(s, self.rect), expected)
        self.assertSegmentAlmostEqual(clip_sequential(s, self.rect), expected)
        self.assertSegmentAlmostEqual(clip_midpoint(s, self.rect), expected, places=2)

    def test_diagonal_crossing(self):
        s = Segment(Point(-7, -6), Point(7, 6))
        for fn in (clip_cohen_sutherland, clip_sequential, clip_midpoint):
            result = fn(s, self.rect)
            self.assertIsNotNone(result)
            self.assertGreaterEqual(result.start.x, -5.001)
            self.assertLessEqual(result.end.x, 5.001)
            self.assertGreaterEqual(result.start.y, -4.001)
            self.assertLessEqual(result.end.y, 4.001)


if __name__ == "__main__":
    unittest.main()
