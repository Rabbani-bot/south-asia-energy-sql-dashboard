"""Build a self-contained interactive dashboard (dashboard/index.html) from the warehouse."""
from pathlib import Path
import json, duckdb
import numpy as np
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "warehouse.duckdb"), read_only=True)
SA = ["Pakistan", "India", "Bangladesh", "Sri Lanka", "Nepal"]
PAL = {"Pakistan": "#0b6e4f", "India": "#d9822b", "Bangladesh": "#2f6f8f", "Sri Lanka": "#8e4b8c", "Nepal": "#c9a227"}
INK, MUTED, BG = "#1b2a2f", "#6b7a80", "#fbfaf7"
q = lambda s, p=None: con.execute(s, p or []).df()

ts = q("""SELECT d.country, f.* FROM fact_country_year f JOIN dim_country d USING(iso_code)
          WHERE d.country IN (SELECT unnest(?)) ORDER BY year""", [SA])
LY = int(q("SELECT MAX(year) y FROM fact_country_year WHERE grid_g_per_kwh IS NOT NULL").y[0])
world = q(f"""SELECT d.country, f.iso_code, f.grid_g_per_kwh, f.solar_pct, f.elec_twh FROM fact_country_year f
              JOIN dim_country d USING(iso_code) WHERE f.year={LY} AND f.grid_g_per_kwh IS NOT NULL""")
movers = q("SELECT * FROM q6_grid_movers")
dec = q("SELECT * FROM q2_decoupling"); dec25 = q("SELECT * FROM q2b_decoupling_2025")
ghg = q("SELECT * FROM q5_ghg_profile WHERE country IN (SELECT unnest(?))", [SA])
pk = ts[ts.country == "Pakistan"].set_index("year")

def style(fig, h=400):
    fig.update_layout(template="plotly_white", paper_bgcolor="white", plot_bgcolor="white", height=h,
                      margin=dict(l=55, r=25, t=60, b=45), font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=INK),
                      title=dict(x=0.02, font=dict(size=15)), legend=dict(orientation="h", y=-0.18))
    return fig.to_json()

F = {}
# 1. Choropleth
f = go.Figure(go.Choropleth(locations=world.iso_code, z=world.grid_g_per_kwh, text=world.country,
    colorscale=[[0, "#0b6e4f"], [0.25, "#7fbf9b"], [0.5, "#f1e3b5"], [0.75, "#d9822b"], [1, "#6b2d1f"]], zmin=0, zmax=900,
    marker_line_color="white", marker_line_width=0.4, colorbar=dict(title="g CO₂/kWh", thickness=12, len=0.7),
    hovertemplate="<b>%{text}</b><br>%{z:.0f} g CO₂-eq/kWh<extra></extra>"))
f.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, bgcolor="white", lataxis_range=[-58, 85])
f.update_layout(title=f"How clean is each country's electricity? Grid carbon intensity, {LY}")
F["map"] = style(f, 470)

# 2. Stripes: year-on-year CO2 change, South Asia
yrs = list(range(1991, LY + 1)); Z = []; 
for c in SA:
    d = ts[ts.country == c].set_index("year").co2_mt; Z.append([100 * (d[y] / d[y - 1] - 1) for y in yrs])
f = go.Figure(go.Heatmap(z=Z, x=yrs, y=SA, zmid=0, zmin=-15, zmax=15, colorscale="BrBG_r", xgap=1, ygap=3,
    colorbar=dict(title="% / yr", thickness=10), hovertemplate="%{y} %{x}<br>CO₂ %{z:+.1f}%<extra></extra>"))
f.update_layout(title="Emission stripes: year-on-year change in fossil CO₂ (brown = rise, teal = fall)", yaxis=dict(autorange="reversed"))
F["stripes"] = style(f, 300)

# 3. Solar share lines
f = go.Figure()
for c in SA:
    d = ts[(ts.country == c) & (ts.year >= 2012)]
    f.add_trace(go.Scatter(x=d.year, y=d.solar_pct, name=c, mode="lines", line=dict(color=PAL[c], width=4 if c == "Pakistan" else 2)))
f.add_annotation(x=LY, y=pk.solar_pct[LY], text=f"Pakistan {pk.solar_pct[LY]:.1f}%", showarrow=True, ax=-70, ay=-10, font=dict(color=PAL["Pakistan"]))
f.update_layout(title="The solar surge: share of electricity from solar (%)", yaxis_title="%")
F["solar"] = style(f)

# 4. Slope chart grid intensity 2015 -> LY
peers = ["Pakistan", "India", "Bangladesh", "Sri Lanka", "China", "Vietnam", "Indonesia", "Germany", "United States", "Brazil"]
m = movers[movers.country.isin(peers)]
f = go.Figure()
for _, r in m.iterrows():
    sa = r.country in SA; col = PAL.get(r.country, "#b8c2cc")
    f.add_trace(go.Scatter(x=["2015", str(LY)], y=[r.g15, r.g25], mode="lines+markers+text", line=dict(color=col, width=3.5 if sa else 1.6),
        text=["", f"{r.country} {r.change_pct:+.0f}%"], textposition="bottom right" if r.country == "Sri Lanka" else ("top right" if r.country == "Pakistan" else "middle right"), textfont=dict(color=col if sa else MUTED, size=11),
        showlegend=False, hovertemplate=f"<b>{r.country}</b><br>%{{y:.0f}} g/kWh<extra></extra>"))
f.update_layout(title=f"Grid carbon intensity, 2015 → {LY} (g CO₂-eq/kWh)", xaxis=dict(range=[-0.2, 1.9]))
F["slope"] = style(f, 430)

# 5. Decoupling
d2 = dec[dec.gdp_cagr_pct.between(-5, 12) & dec.co2_cagr_pct.between(-8, 14)]
f = go.Figure()
f.add_trace(go.Scatter(x=d2.gdp_cagr_pct, y=d2.co2_cagr_pct, mode="markers", text=d2.country, name="2005–2022, all countries",
    marker=dict(size=8, color="#c9d1d3"), hovertemplate="<b>%{text}</b><br>GDP %{x:.1f}%/yr · CO₂ %{y:.1f}%/yr<extra></extra>"))
f.add_trace(go.Scatter(x=dec25.gdp_cagr_pct, y=dec25.co2_cagr_pct, mode="markers+text", text=dec25.country, textposition="top center",
    name="2005–2025, South Asia (IMF-extended GDP)", marker=dict(size=14, color=[PAL[c] for c in dec25.country], line=dict(color="white", width=1.5))))
f.add_shape(type="line", x0=-5, y0=-5, x1=12, y1=12, line=dict(dash="dot", color=MUTED))
f.add_annotation(x=10.5, y=10.5, text="CO₂ grows as fast as GDP", showarrow=False, font=dict(color=MUTED, size=10), textangle=-36)
f.add_annotation(x=8, y=-3.5, text="absolute decoupling", showarrow=False, font=dict(color="#0b6e4f", size=10))
f.add_hline(y=0, line_color=MUTED, line_width=1)
f.update_layout(title="Decoupling growth from emissions (compound annual growth, %)", xaxis_title="GDP growth %/yr", yaxis_title="CO₂ growth %/yr")
F["decouple"] = style(f, 430)

# 6. GHG profile
g = ghg.set_index("country").reindex([c for c in SA if c in set(ghg.country)])
f = go.Figure()
for col, name, colr in [("co2_share_pct", "Fossil CO₂", "#3b4a50"), ("ch4_share_pct", "Methane", "#d9822b"), ("n2o_share_pct", "N₂O", "#7fae5b")]:
    f.add_trace(go.Bar(y=g.index, x=g[col], name=name, orientation="h", marker_color=colr, text=g[col].round(0), textposition="inside"))
f.update_layout(barmode="stack", title="Not just CO₂: greenhouse-gas profile, 2024 (% of total GHG)", xaxis_title="% of total GHG incl. land use")
F["ghg"] = style(f, 360)

TOPO = (ROOT / "dashboard" / "world_110m.json").read_text()
kpi = [(f"{pk.co2_mt[LY]:.0f} Mt", f"Pakistan fossil CO₂, {LY}"),
       (f"{pk.grid_g_per_kwh[LY]:.0f} g/kWh", f"Grid intensity, {LY} ({movers.set_index('country').change_pct['Pakistan']:+.0f}% vs 2015)"),
       (f"{pk.solar_pct[LY]:.1f}%", f"Solar share of electricity, {LY}"),
       ("#1", "Largest 3-year solar gain worldwide*"),
       (f"{ghg.set_index('country').ch4_share_pct['Pakistan']:.0f}%", "Methane share of Pakistan's GHG, 2024")]
cards = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in kpi)
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>South Asia Energy & Emissions Dashboard</title>
<script>window.PlotlyGeoAssets={{topojson:{{world_110m:{TOPO}}}}};</script>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"></script>
<style>body{{font-family:Inter,Segoe UI,sans-serif;margin:0;background:{BG};color:{INK}}}
header{{background:linear-gradient(120deg,#0b3d2e,#0b6e4f 60%,#c9a227);color:#fff;padding:28px 34px}}h1{{margin:0;font-size:26px;letter-spacing:-.3px}}
header p{{margin:8px 0 0;opacity:.9;max-width:900px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;padding:22px 34px 0}}
.kpi{{background:#fff;border-radius:12px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);border-top:4px solid #0b6e4f}}
.v{{font-size:28px;font-weight:700;color:#0b6e4f}}.l{{font-size:12.5px;color:{MUTED};margin-top:2px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:16px;padding:18px 34px}}
.card{{background:#fff;border-radius:12px;padding:6px;box-shadow:0 1px 3px rgba(0,0,0,.07)}}.wide{{grid-column:1/-1}}
footer{{padding:6px 34px 34px;font-size:12px;color:{MUTED};line-height:1.6}}</style></head><body>
<header><h1>South Asia Energy & Emissions Dashboard</h1>
<p>Pakistan added solar faster than almost any country on Earth between 2022 and {LY}. This dashboard tracks emissions, grid carbon intensity and decoupling across South Asia, built from a DuckDB SQL warehouse of Our World in Data. · Mohammad Rabbani</p></header>
<div class="kpis">{cards}</div>
<div class="grid">
<div class="card wide" id="map"></div><div class="card wide" id="stripes"></div>
<div class="card" id="solar"></div><div class="card" id="slope"></div>
<div class="card" id="decouple"></div><div class="card" id="ghg"></div></div>
<footer>* Among countries generating more than 10 TWh with data for {LY} (2022→{LY} change in solar share, percentage points).<br>
Data: Our World in Data (Global Carbon Budget, Ember, Energy Institute, UN WPP, Maddison Project), CC BY 4.0; IMF Regional Economic Outlooks for 2023–25 GDP growth. GHG totals include land-use CO₂ (a net sink in some countries) and F-gases, so the three gases need not sum to 100%.</footer>
<script>const F={json.dumps(F)};for(const k in F){{const f=JSON.parse(F[k]);Plotly.newPlot(k,f.data,f.layout,{{responsive:true,displayModeBar:false}});}}</script>
</body></html>"""
(ROOT / "dashboard" / "index.html").write_text(html, encoding="utf-8")
print("dashboard written", len(html) // 1024, "KB")
