import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from build_warehouse import run

def test_no_duplicates_and_shares_valid(tmp_path):
    con = run(tmp_path / "t.duckdb")
    assert con.execute("SELECT COUNT(*) FROM (SELECT iso_code,year FROM fact_country_year GROUP BY ALL HAVING COUNT(*)>1)").fetchone()[0] == 0
    # each gas share must be a valid percentage; they need not sum to 100
    # because total GHG includes land-use CO2, which can be a net sink
    bad = con.execute("SELECT COUNT(*) FROM q5_ghg_profile WHERE LEAST(co2_share_pct,ch4_share_pct,n2o_share_pct) < 0 OR GREATEST(co2_share_pct,ch4_share_pct,n2o_share_pct) > 100").fetchone()[0]
    assert bad == 0
