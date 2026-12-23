-- Q1. South Asia emissions: year-on-year growth and 5-year rolling average (window functions)
CREATE OR REPLACE VIEW q1_growth AS
SELECT d.country, f.year, f.co2_mt,
       100 * (f.co2_mt / LAG(f.co2_mt) OVER w - 1)                         AS yoy_pct,
       AVG(f.co2_mt) OVER (w ROWS BETWEEN 4 PRECEDING AND CURRENT ROW)     AS co2_5yr_avg
FROM fact_country_year f JOIN dim_country d USING (iso_code)
WHERE d.region = 'South Asia'
WINDOW w AS (PARTITION BY d.country ORDER BY f.year);

-- Q2. Decoupling: compound annual growth of GDP vs CO2, 2005-2022 (CTE + pivot-by-filter)
CREATE OR REPLACE VIEW q2_decoupling AS
WITH ends AS (
  SELECT iso_code,
         MAX(gdp)    FILTER (WHERE year = 2005) AS gdp0, MAX(gdp)    FILTER (WHERE year = 2022) AS gdp1,
         MAX(co2_mt) FILTER (WHERE year = 2005) AS co20, MAX(co2_mt) FILTER (WHERE year = 2022) AS co21
  FROM fact_country_year GROUP BY iso_code)
SELECT d.country, d.region,
       100 * (POWER(gdp1 / gdp0, 1.0/17) - 1) AS gdp_cagr_pct,
       100 * (POWER(co21 / co20, 1.0/17) - 1) AS co2_cagr_pct,
       CASE WHEN co21 < co20 AND gdp1 > gdp0 THEN 'absolute decoupling'
            WHEN (co21/co20) < (gdp1/gdp0)   THEN 'relative decoupling'
            ELSE 'coupled' END                AS status
FROM ends JOIN dim_country d USING (iso_code)
WHERE gdp0 > 0 AND co20 > 0 AND gdp1 IS NOT NULL;

-- Q3. Grid carbon-intensity ranking in the latest year, countries > 10 TWh (RANK + percentile)
CREATE OR REPLACE VIEW q3_grid_rank AS
WITH latest AS (SELECT MAX(year) y FROM fact_country_year WHERE grid_g_per_kwh IS NOT NULL)
SELECT d.country, d.region, f.elec_twh, f.grid_g_per_kwh, f.solar_pct,
       RANK() OVER (ORDER BY f.grid_g_per_kwh)                 AS cleanest_rank,
       ROUND(100 * PERCENT_RANK() OVER (ORDER BY f.grid_g_per_kwh), 1) AS pct_rank
FROM fact_country_year f JOIN dim_country d USING (iso_code), latest
WHERE f.year = latest.y AND f.elec_twh > 10 AND f.grid_g_per_kwh IS NOT NULL;

-- Q4. Fastest solar adopters: change in solar share over the last 3 years
CREATE OR REPLACE VIEW q4_solar_movers AS
SELECT d.country, f.year, f.solar_pct,
       f.solar_pct - LAG(f.solar_pct, 3) OVER (PARTITION BY f.iso_code ORDER BY f.year) AS gain_3yr_pp
FROM fact_country_year f JOIN dim_country d USING (iso_code)
WHERE f.elec_twh > 10
QUALIFY f.year = MAX(f.year) OVER (PARTITION BY f.iso_code) AND gain_3yr_pp IS NOT NULL;

-- Q5. Greenhouse-gas profile: shares of fossil CO2, CH4 and N2O in total GHG (remainder = land-use CO2 + F-gases), South Asia, latest full year
CREATE OR REPLACE VIEW q5_ghg_profile AS
SELECT d.country, f.year, f.ghg_mt,
       100 * f.co2_mt / f.ghg_mt      AS co2_share_pct,
       100 * f.ch4_mt_co2e / f.ghg_mt AS ch4_share_pct,
       100 * f.n2o_mt_co2e / f.ghg_mt AS n2o_share_pct
FROM fact_country_year f JOIN dim_country d USING (iso_code)
WHERE d.region = 'South Asia' AND f.year = 2024 AND f.ghg_mt > 0;

-- Q2b. Decoupling to 2025 for South Asia: Maddison GDP (ends 2022) chained forward with IMF
--      real growth using a log-sum product: GDP_2025 = GDP_2022 * EXP(SUM(LN(1 + g/100)))
CREATE OR REPLACE VIEW q2b_decoupling_2025 AS
WITH ext AS (
  SELECT country, EXP(SUM(LN(1 + real_gdp_growth_pct / 100))) AS growth_factor_2022_2025
  FROM imf_growth WHERE year BETWEEN 2023 AND 2025 GROUP BY country),
base AS (
  SELECT d.country,
         MAX(f.gdp)    FILTER (WHERE f.year = 2005) AS gdp0,
         MAX(f.gdp)    FILTER (WHERE f.year = 2022) AS gdp22,
         MAX(f.co2_mt) FILTER (WHERE f.year = 2005) AS co20,
         MAX(f.co2_mt) FILTER (WHERE f.year = 2025) AS co25
  FROM fact_country_year f JOIN dim_country d USING (iso_code) GROUP BY d.country)
SELECT b.country,
       100 * (POWER(b.gdp22 * e.growth_factor_2022_2025 / b.gdp0, 1.0/20) - 1) AS gdp_cagr_pct,
       100 * (POWER(b.co25 / b.co20, 1.0/20) - 1)                               AS co2_cagr_pct,
       100 * (POWER((b.co25 / (b.gdp22 * e.growth_factor_2022_2025)) / (b.co20 / b.gdp0), 1.0/20) - 1) AS co2_per_gdp_cagr_pct
FROM base b JOIN ext e USING (country);

-- Q6. Biggest movers in grid carbon intensity, 2015 -> 2025 (countries > 10 TWh in 2025)
CREATE OR REPLACE VIEW q6_grid_movers AS
WITH p AS (
  SELECT iso_code,
         MAX(grid_g_per_kwh) FILTER (WHERE year = 2015) AS g15,
         MAX(grid_g_per_kwh) FILTER (WHERE year = 2025) AS g25,
         MAX(elec_twh)       FILTER (WHERE year = 2025) AS twh25
  FROM fact_country_year GROUP BY iso_code)
SELECT d.country, d.region, g15, g25, g25 - g15 AS change_g, 100 * (g25 / g15 - 1) AS change_pct,
       RANK() OVER (ORDER BY g25 / g15) AS decline_rank
FROM p JOIN dim_country d USING (iso_code)
WHERE g15 IS NOT NULL AND g25 IS NOT NULL AND twh25 > 10;
