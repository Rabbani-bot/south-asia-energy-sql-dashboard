-- Data-quality checks: each query should return zero rows / pass flags
-- 1. Duplicate keys
SELECT iso_code, year, COUNT(*) n FROM fact_country_year GROUP BY ALL HAVING n > 1;
-- 2. Implausible values
SELECT * FROM fact_country_year
WHERE co2_mt < 0 OR renewables_pct NOT BETWEEN 0 AND 100 OR grid_g_per_kwh > 1500;
-- 3. Completeness of key fields for South Asia, 2000-2024
SELECT d.country,
       COUNT(*) AS years,
       COUNT(co2_mt) AS co2_years,
       COUNT(elec_twh) AS elec_years,
       COUNT(gdp) AS gdp_years
FROM fact_country_year f JOIN dim_country d USING (iso_code)
WHERE d.region = 'South Asia' AND year BETWEEN 2000 AND 2024
GROUP BY d.country ORDER BY d.country;
