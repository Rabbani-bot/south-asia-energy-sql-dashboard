# South Asia Energy & Emissions Analytics: SQL warehouse + interactive dashboard

An end-to-end analytics project: raw open data → **DuckDB star-schema warehouse** → **automated data-quality checks** → **analytical SQL** → **interactive dashboard**.

![Dashboard](dashboard/preview.png)

**Live dashboard:** https://rabbani-bot.github.io/south-asia-energy-sql-dashboard/dashboard/

## Business-style questions answered in SQL
| # | Question | SQL techniques |
|---|---|---|
| Q1 | How fast are emissions growing, smoothed over 5 years? | `LAG`, rolling `AVG` over a named `WINDOW` |
| Q2 | Which economies are decoupling GDP from CO₂ (2005–22)? | CTE, conditional aggregation with `FILTER`, CAGR, `CASE` |
| Q3 | Who has the cleanest grid? | `RANK`, `PERCENT_RANK` |
| Q4 | Who is adopting solar fastest? | `LAG(…, 3)`, `QUALIFY` |
| Q2b | Decoupling to 2025 with IMF-extended GDP | log-sum product `EXP(SUM(LN(1+g)))`, CTEs |
| Q5 | What is each country's greenhouse-gas profile? | share calculations, joins |
| Q6 | Who cleaned their grid most, 2015→2025? | conditional aggregation, `RANK` |

## Headline findings (data to 2025)
- **Pakistan had the largest 3-year jump in solar share (+14.4 pp, 2022→25)** of any country generating more than 10 TWh.
- **Pakistan's grid intensity fell 20% (2015→2025)**, from 432 to 347 g/kWh. Bangladesh's rose 3%.
- **Pakistan's CO₂ per unit of GDP fell 1.45% a year over 2005–2025**, the fastest decoupling in South Asia (India −1.22%, Bangladesh −0.57%).
- **Methane (48%) exceeds fossil CO₂ (44%)** in Pakistan's greenhouse-gas total (2024, the latest year available).

Dashboard panels: world grid-intensity map · emission "stripes" · solar surge · 2015→2025 slope chart · decoupling scatter · greenhouse-gas profile.

## Layout
```
sql/01_schema.sql          raw tables → dim_country, fact_country_year
sql/02_quality_checks.sql  duplicate keys, range checks, completeness
sql/03_analysis.sql        five analytical views
src/build_warehouse.py     builds DB, runs checks, exports results/*.csv
src/build_dashboard.py     Plotly dashboard → dashboard/index.html
notebooks/                 walkthrough notebook (executed)
tests/                     warehouse integrity tests
```

## Run it
```bash
pip install -r requirements.txt
curl -L -o data/owid-co2-data.csv    https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv
curl -L -o data/owid-energy-data.csv https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv
python src/build_warehouse.py && python src/build_dashboard.py && pytest tests
```

**Data:** IMF Regional Economic Outlooks (2023–25 real GDP growth); Our World in Data (Global Carbon Budget, Ember, Energy Institute, UN WPP, Maddison Project), CC BY 4.0. Latest-year rankings cover only countries with 2025 data. **Author:** Mohammad Rabbani
