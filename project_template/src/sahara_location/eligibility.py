"""Candidate inland eligibility checks."""

from .models import EligibilityResult

FINAL_INLAND_DISTANCE_KM = 160.934


def evaluate_inland_eligibility(
    distance_km: float,
    uncertainty_km: float,
    threshold_km: float = FINAL_INLAND_DISTANCE_KM,
) -> EligibilityResult:
    """Apply the inland rule to the conservative shoreline distance bound."""

    if distance_km < 0:
        raise ValueError("distance_km cannot be negative")
    if uncertainty_km < 0:
        raise ValueError("uncertainty_km cannot be negative")
    if threshold_km <= 0:
        raise ValueError("threshold_km must be positive")

    conservative_distance = distance_km - uncertainty_km
    if distance_km < threshold_km:
        eligible = False
        reason = "below_minimum_inland_distance"
    elif conservative_distance < threshold_km:
        eligible = False
        reason = "shoreline_distance_uncertain"
    else:
        eligible = True
        reason = "eligible"

    return EligibilityResult(
        distance_km=distance_km,
        uncertainty_km=uncertainty_km,
        conservative_distance_km=conservative_distance,
        threshold_km=threshold_km,
        eligible=eligible,
        reason=reason,
    )
