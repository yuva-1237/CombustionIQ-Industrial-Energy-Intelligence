-- Analytical SQL Views for CombustionIQ

CREATE OR REPLACE VIEW vw_fuel_consumption_summary AS
SELECT
    f.fuel_code,
    f.fuel_name,
    f.fuel_category,
    COUNT(DISTINCT fct.facility_id) AS facility_count,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t,
    SUM(fct.energy_mmbtu) * 100.0 / NULLIF(SUM(SUM(fct.energy_mmbtu)) OVER (), 0) AS share_pct
FROM fact_energy_consumption fct
JOIN dim_fuel f ON fct.fuel_id = f.fuel_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY f.fuel_code, f.fuel_name, f.fuel_category;

CREATE OR REPLACE VIEW vw_facility_consumption_ranking AS
SELECT
    fac.facility_id,
    fac.facility_name,
    fac.sector_name,
    g.state_code,
    g.state_name,
    g.city_display,
    pt.primary_title,
    COUNT(DISTINCT fct.reporting_year) AS active_years,
    COUNT(DISTINCT fct.fuel_id) AS distinct_fuels,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t,
    RANK() OVER (ORDER BY SUM(fct.energy_mmbtu) DESC) AS consumption_rank
FROM fact_energy_consumption fct
JOIN dim_facility fac ON fct.facility_id = fac.facility_id
JOIN dim_geography g ON fct.geography_id = g.geography_id
JOIN dim_primary_title pt ON fct.primary_title_id = pt.primary_title_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY
    fac.facility_id, fac.facility_name, fac.sector_name,
    g.state_code, g.state_name, g.city_display, pt.primary_title;

CREATE OR REPLACE VIEW vw_application_consumption_summary AS
SELECT
    app.application_code,
    app.application_name,
    app.application_group,
    COUNT(DISTINCT fct.facility_id) AS facility_count,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t,
    SUM(fct.energy_mmbtu) * 100.0 / NULLIF(SUM(SUM(fct.energy_mmbtu)) OVER (), 0) AS share_pct
FROM fact_energy_consumption fct
JOIN dim_application app ON fct.application_id = app.application_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY app.application_code, app.application_name, app.application_group;

CREATE OR REPLACE VIEW vw_geographic_state_summary AS
SELECT
    g.country,
    g.census_region_name,
    g.state_code,
    g.state_name,
    COUNT(DISTINCT fct.facility_id) AS facility_count,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t,
    SUM(fct.energy_mmbtu) * 100.0 / NULLIF(SUM(SUM(fct.energy_mmbtu)) OVER (), 0) AS share_pct
FROM fact_energy_consumption fct
JOIN dim_geography g ON fct.geography_id = g.geography_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY g.country, g.census_region_name, g.state_code, g.state_name;

CREATE OR REPLACE VIEW vw_primary_title_summary AS
SELECT
    pt.naics_code,
    pt.primary_title,
    pt.industry_sector_group,
    COUNT(DISTINCT fct.facility_id) AS facility_count,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t,
    SUM(fct.energy_mmbtu) * 100.0 / NULLIF(SUM(SUM(fct.energy_mmbtu)) OVER (), 0) AS share_pct
FROM fact_energy_consumption fct
JOIN dim_primary_title pt ON fct.primary_title_id = pt.primary_title_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY pt.naics_code, pt.primary_title, pt.industry_sector_group;

CREATE OR REPLACE VIEW vw_monthly_energy_trends AS
SELECT
    fct.reporting_year,
    fct.reporting_month,
    fct.reporting_quarter,
    fct.season,
    fct.reporting_date,
    COUNT(DISTINCT fct.facility_id) AS facility_count,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t
FROM fact_energy_consumption fct
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY
    fct.reporting_year, fct.reporting_month,
    fct.reporting_quarter, fct.season, fct.reporting_date;
