"""Data cleaning, domain enrichment, and quality auditing for CombustionIQ."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.energy.conversion import mmbtu_to_gwh_thermal

# Official EIA-923 Fuel Code lookup (Source: EIA-923 Page 7 File Layout)
FUEL_CATALOG: dict[str, tuple[str, str]] = {
    "NG": ("Natural Gas", "Natural Gas"),
    "BLQ": ("Black Liquor", "Biomass"),
    "WDS": ("Wood / Wood Waste Solids", "Biomass"),
    "WDL": ("Wood Waste Liquids (excl. Black Liquor)", "Biomass"),
    "AB": ("Agricultural By-Products", "Biomass"),
    "OBS": ("Other Biomass Solids", "Biomass"),
    "OBL": ("Other Biomass Liquids", "Biomass"),
    "OBG": ("Other Biomass Gas", "Biomass"),
    "LFG": ("Landfill Gas", "Biomass"),
    "MSB": ("Biogenic Municipal Solid Waste", "Biomass"),
    "SLW": ("Sludge Waste", "Biomass"),
    "OG": ("Other Process Gas", "Process & Other Gases"),
    "BFG": ("Blast Furnace Gas", "Process & Other Gases"),
    "SGC": ("Coal-Derived Synthesis Gas", "Process & Other Gases"),
    "SGP": ("Synthesis Gas from Petroleum Coke", "Process & Other Gases"),
    "PG": ("Gaseous Propane", "Process & Other Gases"),
    "H2": ("Hydrogen", "Process & Other Gases"),
    "SUB": ("Subbituminous Coal", "Coal"),
    "BIT": ("Bituminous Coal", "Coal"),
    "LIG": ("Lignite Coal", "Coal"),
    "ANT": ("Anthracite Coal", "Coal"),
    "WC": ("Waste / Other Coal", "Coal"),
    "RC": ("Refined Coal", "Coal"),
    "SC": ("Coal-Based Synfuel", "Coal"),
    "PC": ("Petroleum Coke", "Petroleum & Fuel Oil"),
    "RFO": ("Residual Fuel Oil (No. 5 & 6)", "Petroleum & Fuel Oil"),
    "DFO": ("Distillate Fuel Oil (No. 1, 2 & 4)", "Petroleum & Fuel Oil"),
    "WO": ("Waste / Other Oil", "Petroleum & Fuel Oil"),
    "KER": ("Kerosene", "Petroleum & Fuel Oil"),
    "JF": ("Jet Fuel", "Petroleum & Fuel Oil"),
    "TDF": ("Tire-Derived Fuels", "Other Thermal Fuels"),
    "WH": ("Waste Heat (Non-Fuel Thermal Recovery)", "Other Thermal Fuels"),
    "PUR": ("Purchased Steam", "Other Thermal Fuels"),
    "OTH": ("Other Fuel", "Other Thermal Fuels"),
    "MSN": ("Non-Biogenic Municipal Solid Waste", "Other Thermal Fuels"),
    # Non-combustion renewables (excluded from combustion totals, audited in Data Quality Report)
    "SUN": ("Solar (Non-Combustion)", "Non-Combustion Renewable"),
    "WND": ("Wind (Non-Combustion)", "Non-Combustion Renewable"),
    "WAT": ("Hydroelectric Water (Non-Combustion)", "Non-Combustion Renewable"),
    "GEO": ("Geothermal (Non-Combustion)", "Non-Combustion Renewable"),
    "MWH": ("Electricity Storage (Non-Combustion)", "Non-Combustion Storage"),
}

# Official EIA-923 Prime Mover lookup mapped to industrial thermal application categories
APPLICATION_CATALOG: dict[str, tuple[str, str]] = {
    "ST": ("Steam Turbine / Boiler System (ST)", "Steam & Boiler Systems"),
    "GT": ("Combustion Gas Turbine (GT)", "Gas Turbines"),
    "CT": ("Combined-Cycle Combustion Turbine (CT)", "Combined-Cycle Systems"),
    "CA": ("Combined-Cycle Steam / HRSG (CA)", "Combined-Cycle Systems"),
    "CS": ("Combined-Cycle Single-Shaft (CS)", "Combined-Cycle Systems"),
    "IC": ("Internal Combustion Engine (IC)", "Reciprocating Engines"),
    "OT": ("Other Thermal Combustion Unit (OT)", "Other Thermal Systems"),
    "FC": ("Fuel Cell System (FC)", "Fuel Cells"),
    "BT": ("Binary-Cycle Turbine (BT)", "Other Thermal Systems"),
}

CENSUS_REGION_NAMES: dict[str, str] = {
    "NEW": "New England",
    "MAT": "Middle Atlantic",
    "SAT": "South Atlantic",
    "ESC": "East South Central",
    "WSC": "West South Central",
    "ENC": "East North Central",
    "WNC": "West North Central",
    "MTN": "Mountain",
    "PACC": "Pacific Contiguous",
    "PACN": "Pacific Non-Contiguous",
}

STATE_NAME_MAP: dict[str, str] = {
    "AL": "Alabama",
    "AK": "Alaska",
    "AZ": "Arizona",
    "AR": "Arkansas",
    "CA": "California",
    "CO": "Colorado",
    "CT": "Connecticut",
    "DE": "Delaware",
    "DC": "District of Columbia",
    "FL": "Florida",
    "GA": "Georgia",
    "HI": "Hawaii",
    "ID": "Idaho",
    "IL": "Illinois",
    "IN": "Indiana",
    "IA": "Iowa",
    "KS": "Kansas",
    "KY": "Kentucky",
    "LA": "Louisiana",
    "ME": "Maine",
    "MD": "Maryland",
    "MA": "Massachusetts",
    "MI": "Michigan",
    "MN": "Minnesota",
    "MS": "Mississippi",
    "MO": "Missouri",
    "MT": "Montana",
    "NE": "Nebraska",
    "NV": "Nevada",
    "NH": "New Hampshire",
    "NJ": "New Jersey",
    "NM": "New Mexico",
    "NY": "New York",
    "NC": "North Carolina",
    "ND": "North Dakota",
    "OH": "Ohio",
    "OK": "Oklahoma",
    "OR": "Oregon",
    "PA": "Pennsylvania",
    "RI": "Rhode Island",
    "SC": "South Carolina",
    "SD": "South Dakota",
    "TN": "Tennessee",
    "TX": "Texas",
    "UT": "Utah",
    "VT": "Vermont",
    "VA": "Virginia",
    "WA": "Washington",
    "WV": "West Virginia",
    "WI": "Wisconsin",
    "WY": "Wyoming",
    "PR": "Puerto Rico",
}

# Documented legacy NAICS 2012/2017 codes still appearing in EIA-923 industrial filings
LEGACY_NAICS_TITLES: dict[str, tuple[str, str]] = {
    "322122": ("Newsprint Mills (Legacy NAICS 322122)", "322 - Paper Manufacturing"),
    "325188": (
        "All Other Basic Inorganic Chemical Manufacturing (Legacy NAICS 325188)",
        "325 - Chemical Manufacturing",
    ),
    "99999": ("Unclassified / Withheld Industry (NAICS 99999)", "99 - Unclassified / Withheld"),
}

MONTH_NAMES = [
    ("january", 1, "Q1", "Winter"),
    ("february", 2, "Q1", "Winter"),
    ("march", 3, "Q1", "Spring"),
    ("april", 4, "Q2", "Spring"),
    ("may", 5, "Q2", "Spring"),
    ("june", 6, "Q2", "Summer"),
    ("july", 7, "Q3", "Summer"),
    ("august", 8, "Q3", "Summer"),
    ("september", 9, "Q3", "Fall"),
    ("october", 10, "Q4", "Fall"),
    ("november", 11, "Q4", "Fall"),
    ("december", 12, "Q4", "Winter"),
]


@dataclass
class CleaningResult:
    """Cleaned annual and monthly datasets plus comprehensive data quality telemetry."""

    annual_df: pd.DataFrame
    monthly_df: pd.DataFrame
    excluded_non_combustion_df: pd.DataFrame
    excluded_state_increment_df: pd.DataFrame
    quality_report: dict[str, Any]


def _build_naics_lookup(naics_df: pd.DataFrame) -> dict[str, tuple[str, str]]:
    """Build NAICS code -> (Primary Title, 3-Digit Sector Title) lookup from Census 2022 file."""
    code_col = [c for c in naics_df.columns if "code" in c][0]
    title_col = [c for c in naics_df.columns if "title" in c][0]

    raw_map: dict[str, str] = {}
    for _, row in naics_df.dropna(subset=[code_col, title_col]).iterrows():
        code = str(row[code_col]).strip()
        if code.endswith(".0"):
            code = code[:-2]
        title = str(row[title_col]).strip().rstrip("T").strip()
        raw_map[code] = title

    lookup: dict[str, tuple[str, str]] = {}
    for code, title in raw_map.items():
        sector_3 = code[:3]
        sector_title = raw_map.get(sector_3, raw_map.get(code[:2], "Other Industry"))
        lookup[code] = (title, f"{sector_3} - {sector_title}")

    for k, v in LEGACY_NAICS_TITLES.items():
        lookup.setdefault(k, v)
    return lookup


def _clean_text(series: pd.Series) -> pd.Series:
    """Strip whitespace and collapse internal spaces while preserving genuine nulls."""
    return (
        series.astype("object")
        .where(series.notna(), np.nan)
        .map(
            lambda v: (
                " ".join(str(v).split())
                if pd.notna(v) and str(v).strip() not in {"", "."}
                else np.nan
            )
        )
    )


def _standardize_title_geo(series: pd.Series) -> pd.Series:
    """Standardize city/county spelling casing without inventing missing values."""
    return series.map(lambda v: str(v).strip().title() if pd.notna(v) else np.nan)


def clean_and_standardize(
    eia923_raw: pd.DataFrame,
    eia860_plant: pd.DataFrame,
    naics_titles: pd.DataFrame,
    *,
    industrial_sectors: list[str] | None = None,
    exclude_non_combustion_fuels: list[str] | None = None,
) -> CleaningResult:
    """Clean, enrich, standardize, and compute thermal GWh_t on EIA industrial combustion data."""
    if industrial_sectors is None:
        industrial_sectors = ["Industrial NAICS Cogen", "Industrial NAICS Non-Cogen"]
    if exclude_non_combustion_fuels is None:
        exclude_non_combustion_fuels = ["SUN", "WND", "WAT", "GEO", "MWH"]

    raw_total_rows = int(len(eia923_raw))

    # 1. Scope filter: Industrial facilities (EIA Sectors 6 & 7)
    sector_clean = _clean_text(eia923_raw["sector_name"])
    ind = eia923_raw[sector_clean.isin(industrial_sectors)].copy()
    industrial_scope_rows = int(len(ind))

    # 2. Numeric parsing of energy and generation fields (never coerce missing to 0)
    ind["facility_id"] = pd.to_numeric(ind["plant_id"], errors="coerce").astype("Int64")
    ind["reporting_year"] = pd.to_numeric(ind["year"], errors="coerce").astype("Int64")
    ind["energy_mmbtu"] = pd.to_numeric(ind["total_fuel_consumption_mmbtu"], errors="coerce")
    ind["elec_fuel_mmbtu"] = pd.to_numeric(ind["elec_fuel_consumption_mmbtu"], errors="coerce")
    ind["physical_quantity"] = pd.to_numeric(
        ind["total_fuel_consumption_quantity"], errors="coerce"
    )
    ind["net_generation_mwh"] = pd.to_numeric(ind["net_generation_megawatthours"], errors="coerce")

    # Compute direct thermal / process steam energy (Total Fuel Input - Electricity Allocated Input)
    ind["thermal_process_mmbtu"] = np.where(
        ind["energy_mmbtu"].notna() & ind["elec_fuel_mmbtu"].notna(),
        np.maximum(ind["energy_mmbtu"] - ind["elec_fuel_mmbtu"], 0.0),
        np.nan,
    )

    # Check for negative or missing energy measurements before filtering
    negative_mask = ind["energy_mmbtu"].notna() & (ind["energy_mmbtu"] < 0)
    negative_energy_count = int(negative_mask.sum())
    missing_energy_count = int(ind["energy_mmbtu"].isna().sum())
    zero_energy_mask = ind["energy_mmbtu"].notna() & (ind["energy_mmbtu"] == 0)
    zero_energy_count = int(zero_energy_mask.sum())

    # 3. Standardize fuel & application codes
    ind["fuel_code"] = _clean_text(ind["reported_fuel_type_code"]).str.upper()
    ind["application_code"] = _clean_text(ind["reported_prime_mover"]).str.upper()
    ind["facility_name"] = _clean_text(ind["plant_name"])
    ind["operator_name"] = _clean_text(ind["operator_name"])
    ind["state_code"] = _clean_text(ind["plant_state"]).str.upper()
    ind["census_region_code"] = _clean_text(ind["census_region"]).str.upper()
    ind["nerc_region_code"] = _clean_text(ind["nerc_region"]).str.upper()
    ind["sector_name"] = _clean_text(ind["sector_name"])
    ind["is_chp_facility"] = _clean_text(ind["combined_heat_and_power_plant"]).str.upper().eq("Y")
    ind["physical_unit_label"] = _clean_text(ind["physical_unit_label"])

    # 4. Separate non-combustion renewable/storage records and EIA Plant Id 99999 aggregate buckets
    non_comb_mask = ind["fuel_code"].isin(exclude_non_combustion_fuels)
    excluded_non_combustion_df = ind[non_comb_mask & (ind["energy_mmbtu"] > 0)].copy()

    # EIA Plant Id 99999 ("State-Fuel Level Increment") is a statistical state-level aggregate,
    # not an individual physical facility; exclude from facility analytics and audit explicitly.
    state_inc_mask = ind["facility_id"] == 99999
    excluded_state_increment_df = ind[
        state_inc_mask & ~non_comb_mask & ~negative_mask & (ind["energy_mmbtu"] > 0)
    ].copy()

    # Keep active combustion records for physical facilities with positive energy consumption
    comb = ind[~non_comb_mask & ~state_inc_mask & ~negative_mask & (ind["energy_mmbtu"] > 0)].copy()

    # 5. Deduplication check on natural business key
    key_cols = ["reporting_year", "facility_id", "application_code", "fuel_code"]
    duplicate_mask = comb.duplicated(subset=key_cols, keep="first")
    duplicate_count = int(duplicate_mask.sum())
    if duplicate_count > 0:
        comb = comb.drop_duplicates(subset=key_cols, keep="first").copy()

    # 6. Enrich Fuel Names & Categories
    comb["fuel_name"] = comb["fuel_code"].map(
        lambda c: FUEL_CATALOG.get(c, (f"Unmapped Fuel ({c})", "Other Thermal Fuels"))[0]
    )
    comb["fuel_category"] = comb["fuel_code"].map(
        lambda c: FUEL_CATALOG.get(c, (f"Unmapped Fuel ({c})", "Other Thermal Fuels"))[1]
    )

    # 7. Enrich Industrial Applications
    comb["application_name"] = comb["application_code"].map(
        lambda c: APPLICATION_CATALOG.get(c, (f"Other Application ({c})", "Other Thermal Systems"))[
            0
        ]
    )
    comb["application_group"] = comb["application_code"].map(
        lambda c: APPLICATION_CATALOG.get(c, (f"Other Application ({c})", "Other Thermal Systems"))[
            1
        ]
    )

    # 8. Enrich Primary Title via official Census 2022 NAICS Code lookup
    naics_lookup = _build_naics_lookup(naics_titles)
    comb["naics_code"] = (
        comb["naics_code"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    )
    comb["primary_title"] = comb["naics_code"].map(
        lambda c: naics_lookup.get(c, (f"NAICS {c} (Unmapped)", f"{c[:3]} - Other Industry"))[0]
    )
    comb["industry_sector_group"] = comb["naics_code"].map(
        lambda c: naics_lookup.get(c, (f"NAICS {c} (Unmapped)", f"{c[:3]} - Other Industry"))[1]
    )

    # 9. Join EIA-860 Plant Geography (City, County, Zip, Lat, Lon) without fabricating missing locations
    plant_meta = eia860_plant.copy()
    plant_meta["facility_id"] = pd.to_numeric(plant_meta["plant_code"], errors="coerce").astype(
        "Int64"
    )
    plant_meta = plant_meta.dropna(subset=["facility_id"]).drop_duplicates(subset=["facility_id"])
    plant_geo = plant_meta[["facility_id", "city", "county", "zip", "latitude", "longitude"]].copy()
    plant_geo["city"] = _standardize_title_geo(_clean_text(plant_geo["city"]))
    plant_geo["county"] = _standardize_title_geo(_clean_text(plant_geo["county"]))
    plant_geo["zip_code"] = plant_geo["zip"].map(
        lambda z: (
            str(int(z)).zfill(5) if pd.notna(z) and str(z).replace(".0", "").isdigit() else np.nan
        )
    )
    plant_geo["latitude"] = pd.to_numeric(plant_geo["latitude"], errors="coerce")
    plant_geo["longitude"] = pd.to_numeric(plant_geo["longitude"], errors="coerce")
    plant_geo = plant_geo.drop(columns=["zip"])

    comb = comb.merge(plant_geo, on="facility_id", how="left")
    comb["country"] = "United States"
    comb["state_name"] = comb["state_code"].map(lambda s: STATE_NAME_MAP.get(s, s))
    comb["census_region_name"] = comb["census_region_code"].map(
        lambda r: CENSUS_REGION_NAMES.get(r, "Other / Unspecified")
    )
    comb["city_display"] = comb["city"].fillna("City Unavailable")
    comb["has_verified_coordinates"] = comb["latitude"].notna() & comb["longitude"].notna()

    # 10. Energy Unit Conversion (MMBtu -> GWh_t) with lineage columns
    comb["original_energy_value"] = comb["energy_mmbtu"]
    comb["original_energy_unit"] = "MMBtu"
    comb["energy_gwh_t"] = mmbtu_to_gwh_thermal(comb["energy_mmbtu"])
    comb["elec_fuel_gwh_t"] = mmbtu_to_gwh_thermal(comb["elec_fuel_mmbtu"])
    comb["thermal_process_gwh_t"] = mmbtu_to_gwh_thermal(comb["thermal_process_mmbtu"])
    comb["is_energy_converted"] = True

    # Construct deterministic source record identifier
    comb["source_record_id"] = (
        comb["reporting_year"].astype(str)
        + "-"
        + comb["facility_id"].astype(str)
        + "-"
        + comb["application_code"].astype(str)
        + "-"
        + comb["fuel_code"].astype(str)
    )

    # Order annual columns cleanly
    annual_cols = [
        "source_record_id",
        "reporting_year",
        "facility_id",
        "facility_name",
        "operator_name",
        "sector_name",
        "is_chp_facility",
        "naics_code",
        "primary_title",
        "industry_sector_group",
        "application_code",
        "application_name",
        "application_group",
        "fuel_code",
        "fuel_name",
        "fuel_category",
        "country",
        "census_region_code",
        "census_region_name",
        "nerc_region_code",
        "state_code",
        "state_name",
        "county",
        "city",
        "city_display",
        "zip_code",
        "latitude",
        "longitude",
        "has_verified_coordinates",
        "physical_unit_label",
        "physical_quantity",
        "original_energy_value",
        "original_energy_unit",
        "energy_mmbtu",
        "energy_gwh_t",
        "elec_fuel_mmbtu",
        "elec_fuel_gwh_t",
        "thermal_process_mmbtu",
        "thermal_process_gwh_t",
        "net_generation_mwh",
        "is_energy_converted",
        "source_file",
    ]

    # 11. Build Monthly Longitudinal Dataset from Tot_MMBtu_<month>
    monthly_records: list[pd.DataFrame] = []
    base_dim_cols = [
        "source_record_id",
        "reporting_year",
        "facility_id",
        "facility_name",
        "sector_name",
        "naics_code",
        "primary_title",
        "application_code",
        "application_name",
        "application_group",
        "fuel_code",
        "fuel_name",
        "fuel_category",
        "country",
        "census_region_code",
        "census_region_name",
        "state_code",
        "state_name",
        "city_display",
        "latitude",
        "longitude",
    ]
    for m_name, m_num, quarter, season in MONTH_NAMES:
        mmbtu_col = f"tot_mmbtu_{m_name}"
        qty_col = f"quantity_{m_name}"
        if mmbtu_col not in comb.columns:
            continue
        sub = comb[base_dim_cols].copy()
        sub["reporting_month"] = m_num
        sub["reporting_quarter"] = quarter
        sub["season"] = season
        sub["reporting_date"] = pd.to_datetime(
            dict(year=sub["reporting_year"].astype(int), month=m_num, day=1)
        )
        sub["energy_mmbtu"] = pd.to_numeric(comb[mmbtu_col], errors="coerce")
        sub["energy_gwh_t"] = mmbtu_to_gwh_thermal(sub["energy_mmbtu"])
        sub["physical_quantity"] = (
            pd.to_numeric(comb[qty_col], errors="coerce") if qty_col in comb.columns else np.nan
        )
        sub["monthly_record_id"] = sub["source_record_id"] + f"-M{m_num:02d}"
        monthly_records.append(sub)

    monthly_df = pd.concat(monthly_records, ignore_index=True)
    # Keep non-negative monthly observations; preserve NaN as missing rather than 0
    monthly_neg = monthly_df["energy_mmbtu"].notna() & (monthly_df["energy_mmbtu"] < 0)
    monthly_df.loc[monthly_neg, ["energy_mmbtu", "energy_gwh_t"]] = np.nan

    annual_df = (
        comb[annual_cols]
        .sort_values(["reporting_year", "energy_mmbtu"], ascending=[True, False])
        .reset_index(drop=True)
    )

    # Verify monthly sum matches annual total MMBtu
    monthly_sum_check = float(monthly_df["energy_mmbtu"].sum(skipna=True))
    annual_sum_check = float(annual_df["energy_mmbtu"].sum(skipna=True))
    monthly_annual_diff_pct = (
        abs(monthly_sum_check - annual_sum_check) / annual_sum_check * 100.0
        if annual_sum_check > 0
        else 0.0
    )

    # Compute missing value percentages on annual_df
    missing_pct = {
        col: round(float(annual_df[col].isna().mean() * 100.0), 3) for col in annual_df.columns
    }

    quality_report: dict[str, Any] = {
        "raw_total_rows": raw_total_rows,
        "industrial_scope_rows": industrial_scope_rows,
        "excluded_non_combustion_rows": int(len(excluded_non_combustion_df)),
        "excluded_non_combustion_mmbtu": float(excluded_non_combustion_df["energy_mmbtu"].sum()),
        "excluded_state_increment_rows": int(len(excluded_state_increment_df)),
        "excluded_state_increment_mmbtu": float(excluded_state_increment_df["energy_mmbtu"].sum()),
        "zero_energy_inactive_rows": zero_energy_count,
        "missing_energy_rows": missing_energy_count,
        "negative_energy_rows": negative_energy_count,
        "duplicate_rows_removed": duplicate_count,
        "final_annual_combustion_rows": int(len(annual_df)),
        "final_monthly_combustion_rows": int(len(monthly_df)),
        "distinct_facilities": int(annual_df["facility_id"].nunique()),
        "distinct_fuels": int(annual_df["fuel_code"].nunique()),
        "distinct_fuel_categories": int(annual_df["fuel_category"].nunique()),
        "distinct_applications": int(annual_df["application_code"].nunique()),
        "distinct_primary_titles": int(annual_df["primary_title"].nunique()),
        "distinct_states": int(annual_df["state_code"].nunique()),
        "distinct_cities_verified": int(annual_df["city"].dropna().nunique()),
        "coordinate_match_rate_pct": round(
            float(annual_df["has_verified_coordinates"].mean() * 100.0), 2
        ),
        "reporting_years": sorted(int(y) for y in annual_df["reporting_year"].unique()),
        "total_annual_mmbtu": annual_sum_check,
        "total_monthly_mmbtu": monthly_sum_check,
        "monthly_vs_annual_diff_pct": round(monthly_annual_diff_pct, 6),
        "missing_value_pct_by_column": missing_pct,
    }

    return CleaningResult(
        annual_df=annual_df,
        monthly_df=monthly_df,
        excluded_non_combustion_df=excluded_non_combustion_df,
        excluded_state_increment_df=excluded_state_increment_df,
        quality_report=quality_report,
    )
