"""Export the dbt mart tables from DuckDB to CSV for the web dashboard and Power BI."""
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "marts"
TABLES = ["dim_retailer_type", "dim_month", "fct_retail_sales_monthly", "mart_retail_latest_kpis", "mart_retail_annual"]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    for t in TABLES:
        con.sql(f"copy (select * from marts.{t} order by all) to '{OUT / (t + '.csv')}' (header, delimiter ',')")
    latest = con.execute("select max(month_end) from marts.fct_retail_sales_monthly").fetchone()[0]
    meta = {
        "refreshed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "statssa_release": (ROOT / "data" / "raw" / "release.txt").read_text().strip(),
        "latest_month": str(latest),
        "rows": {t: con.execute(f"select count(*) from marts.{t}").fetchone()[0] for t in TABLES},
    }
    (OUT / "run_metadata.json").write_text(json.dumps(meta, indent=2))
    print(meta)


if __name__ == "__main__":
    main()
