"""Sahara Location research pipeline."""

from .eligibility import FINAL_INLAND_DISTANCE_KM, evaluate_inland_eligibility
from .models import EligibilityResult

__all__ = [
    "EligibilityResult",
    "FINAL_INLAND_DISTANCE_KM",
    "evaluate_inland_eligibility",
]
