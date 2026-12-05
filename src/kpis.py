"""
Module 3 - Market KPIs with DuckDB + SQL.

Reads the clean hourly table from Module 1 (germany_hourly.parquet),
runs every SQL file in sql/ and saves each result as a CSV in reports/tables/.

Run from the project root:
    python src/kpis.py
"""

from pathlib import Path

import duckdb
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_DIR / "sql"
PARQUET_PATH = PROJECT_DIR / "data" / "processed" / "germany_hourly.parquet"
OUTPUT_DIR = PROJECT_DIR / "reports" / "tables"

# KPI queries, in the order they run. Name = SQL file name without ".sql".
KPI_QUERIES = [
    "01_yearly_kpis",
    "02_capture_rates_monthly",
    "03_negative_price_exposure",
    "04_battery_spreads",
    "05_hourly_profile",
]


def connect(parquet_path: Path = PARQUET_PATH) -> duckdb.DuckDBPyConnection:
    """Open an in-memory DuckDB database and create the base 'hourly' view."""
    if not parquet_path.exists():
        raise FileNotFoundError(f"{parquet_path} not found - run src/load_smard.py first.")

    con = duckdb.connect()  # in-memory: nothing is written to disk
    view_sql = (SQL_DIR / "00_hourly_view.sql").read_text(encoding="utf-8")
    # DuckDB wants forward slashes, also on Windows
    con.execute(view_sql.replace("{parquet_path}", parquet_path.as_posix()))
    return con


def run_query(con: duckdb.DuckDBPyConnection, name: str) -> pd.DataFrame:
    """Run one SQL file from sql/ and return the result as a DataFrame."""
    sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    return con.sql(sql).df()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    con = connect()

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    for name in KPI_QUERIES:
        result = run_query(con, name)
        out_path = OUTPUT_DIR / f"{name}.csv"
        result.to_csv(out_path, index=False)

        print(f"\n=== {name}  ({len(result)} rows -> {out_path.relative_to(PROJECT_DIR)})")
        # long tables: show only the first rows in the terminal
        print(result.head(12).to_string(index=False))

    print("\nSource: Bundesnetzagentur | SMARD.de (CC BY 4.0)")


if __name__ == "__main__":
    main()
