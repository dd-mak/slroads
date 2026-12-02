import unittest
from scripts import build_data as b

class AnalyticsTests(unittest.TestCase):
    def test_speed(self):
        self.assertEqual(b.num("30 mph"), 48)
        self.assertEqual(b.num("50 km/h"), 50)
        self.assertIsNone(b.num("50;70"))
        self.assertIsNone(b.num("signals"))

    def test_surface(self):
        self.assertEqual(b.surface_class("asphalt"), "paved")
        self.assertEqual(b.surface_class("gravel"), "unpaved")
        self.assertEqual(b.surface_class("unrecognized"), "unknown")

    def test_coverage(self):
        f = b.feature({"id": 1, "tags": {"highway": "primary", "surface": "unrecognized",
              "maxspeed": "signals", "lit": "automatic"},
              "geometry": [{"lon": -12, "lat": 8}, {"lon": -12.01, "lat": 8}]}, {"primary"})
        p = b.profile()
        b.record(p, f["properties"])
        self.assertEqual(p["total"]["ways"], 1)
        self.assertEqual(p["coverage"]["surface"]["tagged"]["ways"], 1)
        self.assertEqual(p["coverage"]["surface"]["usable"]["ways"], 0)
        self.assertEqual(p["coverage"]["track_grade"]["eligible"]["ways"], 0)

    def test_reject_partial(self):
        with self.assertRaises(ValueError):
            b.validate_features([], "test", 100)

if __name__ == "__main__":
    unittest.main()
