-- CombustionIQ Relational Star Schema (PostgreSQL 14+ / DuckDB Compatible)
-- Fact grain: 1 row per (reporting_year, reporting_month, facility_id, application_id, fuel_id)

DROP TABLE IF EXISTS fact_energy_consumption CASCADE;
DROP TABLE IF EXISTS dim_facility CASCADE;
DROP TABLE IF EXISTS dim_fuel CASCADE;
DROP TABLE IF EXISTS dim_application CASCADE;
DROP TABLE IF EXISTS dim_geography CASCADE;
DROP TABLE IF EXISTS dim_primary_title CASCADE;
DROP TABLE IF EXISTS data_ingestion_logs CASCADE;

CREATE TABLE dim_facility (
    facility_id BIGINT PRIMARY KEY,
    facility_name VARCHAR(255) NOT NULL,
    operator_name VARCHAR(255),
    sector_name VARCHAR(100) NOT NULL,
    is_chp_facility BOOLEAN NOT NULL
);

CREATE TABLE dim_fuel (
    fuel_id INTEGER PRIMARY KEY,
    fuel_code VARCHAR(16) NOT NULL UNIQUE,
    fuel_name VARCHAR(120) NOT NULL,
    fuel_category VARCHAR(80) NOT NULL
);

CREATE TABLE dim_application (
    application_id INTEGER PRIMARY KEY,
    application_code VARCHAR(16) NOT NULL UNIQUE,
    application_name VARCHAR(120) NOT NULL,
    application_group VARCHAR(80) NOT NULL
);

CREATE TABLE dim_geography (
    geography_id INTEGER PRIMARY KEY,
    country VARCHAR(80) NOT NULL,
    census_region_code VARCHAR(16),
    census_region_name VARCHAR(80),
    nerc_region_code VARCHAR(16),
    state_code VARCHAR(8) NOT NULL,
    state_name VARCHAR(80) NOT NULL,
    county VARCHAR(120),
    city VARCHAR(120),
    city_display VARCHAR(120) NOT NULL,
    zip_code VARCHAR(16),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    has_verified_coordinates BOOLEAN NOT NULL,
    CONSTRAINT uq_dim_geography UNIQUE (country, state_code, city_display)
);

CREATE TABLE dim_primary_title (
    primary_title_id INTEGER PRIMARY KEY,
    naics_code VARCHAR(16) NOT NULL UNIQUE,
    primary_title VARCHAR(255) NOT NULL,
    industry_sector_group VARCHAR(255) NOT NULL
);

CREATE TABLE fact_energy_consumption (
    fact_id BIGINT PRIMARY KEY,
    monthly_record_id VARCHAR(64) NOT NULL UNIQUE,
    source_record_id VARCHAR(64) NOT NULL,
    facility_id BIGINT NOT NULL REFERENCES dim_facility(facility_id),
    fuel_id INTEGER NOT NULL REFERENCES dim_fuel(fuel_id),
    application_id INTEGER NOT NULL REFERENCES dim_application(application_id),
    geography_id INTEGER NOT NULL REFERENCES dim_geography(geography_id),
    primary_title_id INTEGER NOT NULL REFERENCES dim_primary_title(primary_title_id),
    reporting_year INTEGER NOT NULL CHECK (reporting_year BETWEEN 2010 AND 2030),
    reporting_month INTEGER NOT NULL CHECK (reporting_month BETWEEN 1 AND 12),
    reporting_quarter VARCHAR(4) NOT NULL CHECK (reporting_quarter IN ('Q1', 'Q2', 'Q3', 'Q4')),
    season VARCHAR(16) NOT NULL CHECK (season IN ('Winter', 'Spring', 'Summer', 'Fall')),
    reporting_date DATE NOT NULL,
    original_energy_value DOUBLE PRECISION CHECK (original_energy_value IS NULL OR original_energy_value >= 0),
    original_energy_unit VARCHAR(16) NOT NULL DEFAULT 'MMBtu',
    energy_mmbtu DOUBLE PRECISION CHECK (energy_mmbtu IS NULL OR energy_mmbtu >= 0),
    energy_gwh_t DOUBLE PRECISION CHECK (energy_gwh_t IS NULL OR energy_gwh_t >= 0)
);

CREATE TABLE data_ingestion_logs (
    log_id INTEGER PRIMARY KEY,
    dataset_role VARCHAR(100) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_format VARCHAR(16) NOT NULL,
    row_count BIGINT NOT NULL,
    column_count INTEGER NOT NULL,
    sha256_hash VARCHAR(64),
    ingested_at_utc VARCHAR(64) NOT NULL
);
