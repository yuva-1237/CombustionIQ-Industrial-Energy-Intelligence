"""Statistical analysis package for CombustionIQ (Module G)."""

from src.statistics.analysis import (
    compute_concentration_and_pareto,
    compute_descriptive_statistics,
    detect_outliers_iqr_and_mad,
    run_group_comparisons,
    run_statistical_suite,
)

__all__ = [
    "compute_descriptive_statistics",
    "detect_outliers_iqr_and_mad",
    "compute_concentration_and_pareto",
    "run_group_comparisons",
    "run_statistical_suite",
]
