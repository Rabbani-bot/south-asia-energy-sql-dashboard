"""Build the DuckDB warehouse, run quality checks and analysis views, export results."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]

def run(db_path=ROOT / "warehouse.duckdb"):
    con = duckdb.connect(str(db_path))
    con.execute(f"SET file_search_path='{ROOT}'")
    for f in ["01_schema.sql", "03_analysis.sql"]:
        con.execute((ROOT / "sql" / f).read_text())
    checks = (ROOT / "sql" / "02_quality_checks.sql").read_text().split(";")
    dup = con.execute(checks[0]).fetchall(); bad = con.execute(checks[1]).fetchall()
    print(f"QC duplicate keys: {len(dup)} | implausible rows: {len(bad)}")
    for v in ["q1_growth", "q2_decoupling", "q3_grid_rank", "q4_solar_movers", "q5_ghg_profile", "q2b_decoupling_2025", "q6_grid_movers"]:
        con.execute(f"COPY (SELECT * FROM {v}) TO '{ROOT}/results/{v}.csv' (HEADER)")
    return con

if __name__ == "__main__":
    run()
