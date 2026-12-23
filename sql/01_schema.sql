-- Star schema for country-year energy and emissions analytics
CREATE OR REPLACE TABLE raw_co2 AS SELECT * FROM read_csv_auto('data/owid-co2-data.csv');
CREATE OR REPLACE TABLE raw_energy AS SELECT * FROM read_csv_auto('data/owid-energy-data.csv');

CREATE OR REPLACE TABLE imf_growth AS SELECT * FROM read_csv_auto('data/imf_real_gdp_growth.csv');

CREATE OR REPLACE TABLE dim_country AS
SELECT DISTINCT iso_code, country,
       CASE WHEN country IN ('Pakistan','India','Bangladesh','Sri Lanka','Nepal','Afghanistan','Bhutan','Maldives')
            THEN 'South Asia' ELSE 'Other' END AS region
FROM raw_co2
WHERE iso_code IS NOT NULL AND length(iso_code) = 3;   -- drops OWID aggregates (World, continents)

CREATE OR REPLACE TABLE fact_country_year AS
SELECT c.iso_code, c.year,
       c.population, c.gdp,
       c.co2                         AS co2_mt,
       c.co2_per_capita              AS co2_t_per_capita,
       c.total_ghg                   AS ghg_mt,
       c.methane                     AS ch4_mt_co2e,
       c.nitrous_oxide               AS n2o_mt_co2e,
       e.primary_energy_consumption  AS energy_twh,
       e.electricity_generation      AS elec_twh,
       e.carbon_intensity_elec       AS grid_g_per_kwh,
       e.renewables_share_elec       AS renewables_pct,
       e.solar_share_elec            AS solar_pct,
       e.coal_share_elec             AS coal_pct
FROM raw_co2 c
LEFT JOIN raw_energy e USING (iso_code, year)
WHERE c.iso_code IN (SELECT iso_code FROM dim_country) AND c.year >= 1990;
