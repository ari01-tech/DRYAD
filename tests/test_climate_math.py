import unittest
from backend.climate import _safe_mean, _sum

class ClimateMathTests(unittest.TestCase):
    def test_safe_mean_ignores_missing_values(self):
        self.assertEqual(_safe_mean([1, None, 3]), 2)

    def test_safe_mean_empty(self):
        self.assertIsNone(_safe_mean([None, None]))

    def test_sum_ignores_missing_values(self):
        self.assertEqual(_sum([1, None, 2.5]), 3.5)

if __name__ == "__main__":
    unittest.main()
