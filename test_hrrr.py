import unittest
from hrrr import config

class ConfigTest(unittest.TestCase):
    def test_download(self):
        cfg = config(__file__, "America/Denver", "out")
        self.assertIn("wx_model_type = NOMADS-HRRR-CONUS-3-KM", cfg)
        self.assertNotIn("forecast_filename", cfg)

    def test_cached(self):
        cfg = config(__file__, "America/Denver", "out", __file__, "2026-06-01T18Z")
        self.assertIn("forecast_time = 20260601T180000", cfg)
        self.assertNotIn("wx_model_type", cfg)
        self.assertNotIn("forecast_duration", cfg)

    def test_missing_time(self):
        with self.assertRaises(ValueError):
            config(__file__, "America/Denver", "out", __file__)
