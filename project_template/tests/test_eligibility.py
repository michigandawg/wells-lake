import unittest
from pathlib import Path

from sahara_location.eligibility import evaluate_inland_eligibility


class InlandEligibilityTests(unittest.TestCase):
    def test_rejects_candidate_below_one_hundred_miles(self):
        result = evaluate_inland_eligibility(160.933, 0.0)

        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "below_minimum_inland_distance")

    def test_accepts_candidate_at_exact_boundary(self):
        result = evaluate_inland_eligibility(160.934, 0.0)

        self.assertTrue(result.eligible)
        self.assertEqual(result.reason, "eligible")

    def test_borderline_uncertainty_requires_precise_review(self):
        result = evaluate_inland_eligibility(162.0, 2.0)

        self.assertFalse(result.eligible)
        self.assertEqual(result.reason, "shoreline_distance_uncertain")

    def test_negative_uncertainty_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "uncertainty"):
            evaluate_inland_eligibility(200.0, -1.0)

    def test_methodology_config_has_four_hypotheses_and_five_time_slices(self):
        config_path = Path(__file__).parents[1] / "config" / "methodology.yml"
        config = config_path.read_text(encoding="utf-8")

        self.assertIn("final_inland_distance_km: 160.934", config)
        self.assertIn("screening_distance_km: 165.0", config)
        self.assertEqual(config.count("    hypothesis_"), 4)
        self.assertEqual(config.count("    time_slice_"), 5)
        self.assertIn("minimum_independent_evidence_groups: 3", config)


if __name__ == "__main__":
    unittest.main()
