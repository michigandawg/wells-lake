"""Core immutable project models."""

from dataclasses import dataclass
from typing import Literal

Funnel = Literal["environmental", "anthropogenic"]


@dataclass(frozen=True, slots=True)
class EligibilityResult:
    """Result of applying the mandatory modern shoreline distance rule."""

    distance_km: float
    uncertainty_km: float
    conservative_distance_km: float
    threshold_km: float
    eligible: bool
    reason: str


@dataclass(frozen=True, slots=True)
class Evidence:
    """One auditable observation supporting or contradicting a candidate."""

    family: str
    funnel: Funnel
    source: str
    independence_group: str
    support: float
    contradiction: float
    reliability: float
    time_slice: str
    observation: str


@dataclass(frozen=True, slots=True)
class Candidate:
    """A candidate location and all evidence currently attached to it."""

    candidate_id: str
    hypothesis: str
    shoreline_distance_km: float
    shoreline_uncertainty_km: float
    evidence: tuple[Evidence, ...]
    has_matched_control: bool
    falsification_test: str | None


@dataclass(frozen=True, slots=True)
class CandidateScore:
    """Interpretable score with support and contradictions kept visible."""

    candidate_id: str
    hypothesis: str
    eligible: bool
    eligibility_reason: str
    environmental_score: float
    anthropogenic_score: float
    support_score: float
    contradiction_score: float
    combined_score: float
    independent_evidence_count: int
    confidence_tier: str


@dataclass(frozen=True, slots=True)
class RankStability:
    """Rank range observed across defensible weight configurations."""

    candidate_id: str
    min_rank: int
    max_rank: int
    unstable: bool
