"""Analytical intelligence modules for CombustionIQ (Modules A-F, H, and KPIs)."""

from src.analytics.core import (
    compute_all_kpis,
    run_application_intelligence,
    run_comparative_intelligence,
    run_facility_intelligence,
    run_fuel_intelligence,
    run_geographic_intelligence,
    run_primary_title_intelligence,
    run_temporal_intelligence,
)

__all__ = [
    "compute_all_kpis",
    "run_fuel_intelligence",
    "run_facility_intelligence",
    "run_application_intelligence",
    "run_geographic_intelligence",
    "run_primary_title_intelligence",
    "run_comparative_intelligence",
    "run_temporal_intelligence",
]
