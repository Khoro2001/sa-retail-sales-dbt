"""Convert the downloaded Stats SA Excel file into a plain CSV that dbt/DuckDB reads as a source.

The file keeps Stats SA's own wide layout (one row per series, one column per month);
all reshaping and cleaning happens in dbt.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def main() -> None:
    xlsx = next((RAW / "excel").rglob("*.xlsx"))
    df = pd.read_excel(xlsx, sheet_name=0, dtype={c: str for c in ["H01", "H02", "H03", "H04", "H05", "H15", "H16", "H17", "H25"]})
    df.to_csv(RAW / "retail_trade_sales_wide.csv", index=False)
    print(f"Wrote {len(df)} series x {df.shape[1] - 9} months from {xlsx.name}")


if __name__ == "__main__":
    main()
