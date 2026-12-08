-- Analytical Indexes for CombustionIQ Star Schema

CREATE INDEX IF NOT EXISTS idx_fact_year_month ON fact_energy_consumption (reporting_year, reporting_month);
CREATE INDEX IF NOT EXISTS idx_fact_facility ON fact_energy_consumption (facility_id);
CREATE INDEX IF NOT EXISTS idx_fact_fuel ON fact_energy_consumption (fuel_id);
CREATE INDEX IF NOT EXISTS idx_fact_application ON fact_energy_consumption (application_id);
CREATE INDEX IF NOT EXISTS idx_fact_geography ON fact_energy_consumption (geography_id);
CREATE INDEX IF NOT EXISTS idx_fact_primary_title ON fact_energy_consumption (primary_title_id);

CREATE INDEX IF NOT EXISTS idx_dim_geo_state_city ON dim_geography (state_code, city_display);
CREATE INDEX IF NOT EXISTS idx_dim_fuel_cat ON dim_fuel (fuel_category);
CREATE INDEX IF NOT EXISTS idx_dim_pt_group ON dim_primary_title (industry_sector_group);
