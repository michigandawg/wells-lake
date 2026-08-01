"""Interpretable evidence scoring and weight sensitivity analysis."""

from collections.abc import Mapping, Sequence

from .eligibility import evaluate_inland_eligibility
from .models import Candidate, CandidateScore, RankStability

DEFAULT_WEIGHTS: dict[str, float] = {
    "palaeowater": 1.0,
    "flood_safety": 1.0,
    "groundwater": 1.0,
    "route_centrality": 1.0,
    "resources": 1.0,
    "geometry": 1.0,
    "surface_texture": 1.0,
    "settlement_network": 1.0,
    "historical_persistence": 1.0,
    "modern_disturbance": 1.0,
}


def _confidence_tier(
    candidate: Candidate,
    eligible: bool,
    environmental_score: float,
    anthropogenic_score: float,
    independent_count: int,
) -> str:
    if not eligible:
        return "ineligible"
    if (
        environmental_score > 0
        and anthropogenic_score > 0
        and independent_count >= 3
        and candidate.has_matched_control
        and bool(candidate.falsification_test and candidate.falsification_test.strip())
    ):
        return "top"
    if environmental_score > 0 and anthropogenic_score > 0 and independent_count >= 2:
        return "supported"
    return "preliminary"


def score_candidate(
    candidate: Candidate,
    weights: Mapping[str, float],
) -> CandidateScore:
    """Score one candidate without converting hypothesis class into a gate."""

    eligibility = evaluate_inland_eligibility(
        candidate.shoreline_distance_km,
        candidate.shoreline_uncertainty_km,
    )
    environmental = 0.0
    anthropogenic = 0.0
    contradiction = 0.0
    independent_groups: set[str] = set()

    for record in candidate.evidence:
        weight = float(weights.get(record.family, 1.0))
        effective_support = record.support * record.reliability * weight
        effective_contradiction = record.contradiction * record.reliability * weight
        if record.funnel == "environmental":
            environmental += effective_support
        elif record.funnel == "anthropogenic":
            anthropogenic += effective_support
        else:
            raise ValueError(f"Unknown evidence funnel: {record.funnel}")
        contradiction += effective_contradiction
        if effective_support > 0 and record.independence_group:
            independent_groups.add(record.independence_group)

    support = environmental + anthropogenic
    combined = support - contradiction
    confidence = _confidence_tier(
        candidate,
        eligibility.eligible,
        environmental,
        anthropogenic,
        len(independent_groups),
    )
    return CandidateScore(
        candidate_id=candidate.candidate_id,
        hypothesis=candidate.hypothesis,
        eligible=eligibility.eligible,
        eligibility_reason=eligibility.reason,
        environmental_score=environmental,
        anthropogenic_score=anthropogenic,
        support_score=support,
        contradiction_score=contradiction,
        combined_score=combined,
        independent_evidence_count=len(independent_groups),
        confidence_tier=confidence,
    )


def rank_candidates(
    candidates: Sequence[Candidate],
    weights: Mapping[str, float],
) -> tuple[CandidateScore, ...]:
    """Rank eligible candidates first, then by combined interpretable score."""

    scores = [score_candidate(candidate, weights) for candidate in candidates]
    scores.sort(
        key=lambda score: (
            score.eligible,
            score.combined_score,
            score.environmental_score,
            score.anthropogenic_score,
            score.candidate_id,
        ),
        reverse=True,
    )
    return tuple(scores)


def sensitivity_analysis(
    candidates: Sequence[Candidate],
    weight_sets: Sequence[Mapping[str, float]],
) -> dict[str, RankStability]:
    """Report rank ranges across all supplied defensible weight sets."""

    if not weight_sets:
        raise ValueError("At least one weight set is required")

    positions: dict[str, list[int]] = {
        candidate.candidate_id: [] for candidate in candidates
    }
    for weights in weight_sets:
        for position, score in enumerate(rank_candidates(candidates, weights), start=1):
            positions[score.candidate_id].append(position)

    return {
        candidate_id: RankStability(
            candidate_id=candidate_id,
            min_rank=min(ranks),
            max_rank=max(ranks),
            unstable=max(ranks) - min(ranks) > 1,
        )
        for candidate_id, ranks in positions.items()
    }
