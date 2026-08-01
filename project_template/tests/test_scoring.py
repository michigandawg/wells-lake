import unittest

from sahara_location.models import Candidate, Evidence
from sahara_location.scoring import (
    DEFAULT_WEIGHTS,
    rank_candidates,
    score_candidate,
    sensitivity_analysis,
)


def evidence(
    family: str,
    funnel: str,
    group: str,
    support: float = 1.0,
    contradiction: float = 0.0,
) -> Evidence:
    return Evidence(
        family=family,
        funnel=funnel,
        source="test_sensor",
        independence_group=group,
        support=support,
        contradiction=contradiction,
        reliability=1.0,
        time_slice="chronology_unresolved",
        observation="test observation",
    )


def candidate(
    candidate_id: str = "candidate_a",
    hypothesis: str = "palaeolake_outlet",
    records: tuple[Evidence, ...] | None = None,
    matched_control: bool = True,
    falsification_test: str | None = "Check historical imagery",
) -> Candidate:
    return Candidate(
        candidate_id=candidate_id,
        hypothesis=hypothesis,
        shoreline_distance_km=200.0,
        shoreline_uncertainty_km=0.0,
        evidence=records
        or (
            evidence("palaeowater", "environmental", "dem"),
            evidence("geometry", "anthropogenic", "corona"),
            evidence("surface_texture", "anthropogenic", "nisar"),
        ),
        has_matched_control=matched_control,
        falsification_test=falsification_test,
    )


class CandidateScoringTests(unittest.TestCase):
    def test_confluence_is_not_an_eligibility_gate(self):
        result = score_candidate(candidate(hypothesis="palaeolake_outlet"), DEFAULT_WEIGHTS)

        self.assertTrue(result.eligible)
        self.assertEqual(result.confidence_tier, "top")

    def test_correlated_products_count_as_one_independent_group(self):
        records = (
            evidence("palaeowater", "environmental", "same_acquisition"),
            evidence("geometry", "anthropogenic", "same_acquisition"),
            evidence("surface_texture", "anthropogenic", "same_acquisition"),
        )

        result = score_candidate(candidate(records=records), DEFAULT_WEIGHTS)

        self.assertEqual(result.independent_evidence_count, 1)
        self.assertNotEqual(result.confidence_tier, "top")

    def test_contradictions_reduce_but_do_not_hide_support(self):
        records = (
            evidence("palaeowater", "environmental", "dem", support=0.8),
            evidence("geometry", "anthropogenic", "corona", support=0.9),
            evidence(
                "modern_disturbance",
                "anthropogenic",
                "landsat_time_series",
                support=0.1,
                contradiction=0.7,
            ),
        )

        result = score_candidate(candidate(records=records), DEFAULT_WEIGHTS)

        self.assertGreater(result.support_score, 0)
        self.assertGreater(result.contradiction_score, 0)
        self.assertLess(result.combined_score, result.support_score)

    def test_candidate_below_inland_rule_is_never_ranked_above_eligible_candidate(self):
        coastal = Candidate(
            candidate_id="coastal",
            hypothesis="confluence",
            shoreline_distance_km=100.0,
            shoreline_uncertainty_km=0.0,
            evidence=(
                evidence("palaeowater", "environmental", "dem", support=10.0),
                evidence("geometry", "anthropogenic", "corona", support=10.0),
            ),
            has_matched_control=True,
            falsification_test="Field check",
        )
        inland = candidate(candidate_id="inland")

        ranked = rank_candidates((coastal, inland), DEFAULT_WEIGHTS)

        self.assertEqual(ranked[0].candidate_id, "inland")
        self.assertFalse(ranked[1].eligible)

    def test_sensitivity_flags_rank_that_changes_by_more_than_one_position(self):
        candidates = (
            candidate(
                candidate_id="water_heavy",
                records=(
                    evidence("palaeowater", "environmental", "a", support=1.0),
                    evidence("geometry", "anthropogenic", "b", support=0.2),
                    evidence("surface_texture", "anthropogenic", "c", support=0.2),
                ),
            ),
            candidate(
                candidate_id="geometry_heavy",
                records=(
                    evidence("palaeowater", "environmental", "d", support=0.2),
                    evidence("geometry", "anthropogenic", "e", support=1.0),
                    evidence("surface_texture", "anthropogenic", "f", support=0.8),
                ),
            ),
            candidate(
                candidate_id="balanced",
                records=(
                    evidence("palaeowater", "environmental", "g", support=0.6),
                    evidence("geometry", "anthropogenic", "h", support=0.6),
                    evidence("surface_texture", "anthropogenic", "i", support=0.6),
                ),
            ),
        )
        weight_sets = (
            {"palaeowater": 5.0, "geometry": 0.1, "surface_texture": 0.1},
            {"palaeowater": 0.1, "geometry": 5.0, "surface_texture": 5.0},
        )

        stability = sensitivity_analysis(candidates, weight_sets)

        self.assertTrue(stability["water_heavy"].unstable)
        self.assertGreaterEqual(stability["water_heavy"].max_rank, 3)


if __name__ == "__main__":
    unittest.main()
