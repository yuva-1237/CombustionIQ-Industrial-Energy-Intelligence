-- CombustionIQ Analytical SQL Queries (PostgreSQL & DuckDB Standard SQL)

-- 1. Total Energy Consumption KPIs
SELECT
    COUNT(DISTINCT facility_id) AS total_facilities,
    SUM(energy_mmbtu) AS total_mmbtu,
    SUM(energy_gwh_t) AS total_gwh_t
FROM fact_energy_consumption
WHERE energy_mmbtu IS NOT NULL;

-- 2. Fuel-Wise Consumption & Share
SELECT * FROM vw_fuel_consumption_summary ORDER BY total_mmbtu DESC;

-- 3. Top 10 Facilities (Latest Year 2024 Scope)
WITH fac_2024 AS (
    SELECT
        fac.facility_id,
        fac.facility_name,
        g.state_code,
        pt.primary_title,
        SUM(fct.energy_mmbtu) AS total_mmbtu,
        SUM(fct.energy_gwh_t) AS total_gwh_t
    FROM fact_energy_consumption fct
    JOIN dim_facility fac ON fct.facility_id = fac.facility_id
    JOIN dim_geography g ON fct.geography_id = g.geography_id
    JOIN dim_primary_title pt ON fct.primary_title_id = pt.primary_title_id
    WHERE fct.reporting_year = 2024 AND fct.energy_mmbtu IS NOT NULL
    GROUP BY fac.facility_id, fac.facility_name, g.state_code, pt.primary_title
)
SELECT *, RANK() OVER (ORDER BY total_mmbtu DESC) AS rank_2024
FROM fac_2024
ORDER BY total_mmbtu DESC
LIMIT 10;

-- 4. Bottom 10 Facilities (Latest Year 2024 Scope, positive consumption)
WITH fac_2024 AS (
    SELECT
        fac.facility_id,
        fac.facility_name,
        g.state_code,
        pt.primary_title,
        SUM(fct.energy_mmbtu) AS total_mmbtu,
        SUM(fct.energy_gwh_t) AS total_gwh_t
    FROM fact_energy_consumption fct
    JOIN dim_facility fac ON fct.facility_id = fac.facility_id
    JOIN dim_geography g ON fct.geography_id = g.geography_id
    JOIN dim_primary_title pt ON fct.primary_title_id = pt.primary_title_id
    WHERE fct.reporting_year = 2024 AND fct.energy_mmbtu IS NOT NULL
    GROUP BY fac.facility_id, fac.facility_name, g.state_code, pt.primary_title
    HAVING SUM(fct.energy_mmbtu) > 0
)
SELECT *
FROM fac_2024
ORDER BY total_mmbtu ASC
LIMIT 10;

-- 5. Application Ranking
SELECT * FROM vw_application_consumption_summary ORDER BY total_mmbtu DESC;

-- 6. Geographic State Ranking
SELECT * FROM vw_geographic_state_summary ORDER BY total_mmbtu DESC;

-- 7. Primary Title Ranking
SELECT * FROM vw_primary_title_summary ORDER BY total_mmbtu DESC;

-- 8. Facility-Level Fuel Dependency (Latest Year 2024)
WITH fac_fuel AS (
    SELECT
        fac.facility_id,
        fac.facility_name,
        f.fuel_code,
        f.fuel_name,
        SUM(fct.energy_mmbtu) AS fuel_mmbtu
    FROM fact_energy_consumption fct
    JOIN dim_facility fac ON fct.facility_id = fac.facility_id
    JOIN dim_fuel f ON fct.fuel_id = f.fuel_id
    WHERE fct.reporting_year = 2024 AND fct.energy_mmbtu IS NOT NULL
    GROUP BY fac.facility_id, fac.facility_name, f.fuel_code, f.fuel_name
)
SELECT
    facility_id,
    facility_name,
    fuel_code,
    fuel_name,
    fuel_mmbtu,
    fuel_mmbtu * 100.0 / NULLIF(SUM(fuel_mmbtu) OVER (PARTITION BY facility_id), 0) AS fuel_dependency_pct
FROM fac_fuel
ORDER BY fuel_mmbtu DESC;

-- 9. Application-Wise Fuel Distribution
SELECT
    app.application_name,
    f.fuel_category,
    SUM(fct.energy_mmbtu) AS total_mmbtu,
    SUM(fct.energy_gwh_t) AS total_gwh_t
FROM fact_energy_consumption fct
JOIN dim_application app ON fct.application_id = app.application_id
JOIN dim_fuel f ON fct.fuel_id = f.fuel_id
WHERE fct.energy_mmbtu IS NOT NULL
GROUP BY app.application_name, f.fuel_category
ORDER BY app.application_name, total_mmbtu DESC;

-- 10. Yearly & Monthly Trends
SELECT
    reporting_year,
    SUM(total_mmbtu) AS total_mmbtu,
    SUM(total_gwh_t) AS total_gwh_t
FROM vw_monthly_energy_trends
GROUP BY reporting_year
ORDER BY reporting_year;
