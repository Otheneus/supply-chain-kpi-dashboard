"""Create the dw schema in PostgreSQL and bulk-load the cleaned CSVs with COPY.

Run:  python python/load.py [--dsn "host=localhost port=5432 dbname=supplychain user=postgres"]
The DSN can also come from the PG_DSN environment variable.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
# Dimensions first so the foreign keys resolve.
ORDER = ["dim_date", "dim_region", "dim_customer", "dim_seller", "dim_category", "dim_product",
         "fact_orders", "fact_shipments", "fact_inventory_snapshot"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default=os.environ.get(
        "PG_DSN", "host=localhost port=5432 dbname=supplychain user=postgres"))
    ap.add_argument("--clean", type=Path, default=ROOT / "data" / "clean")
    a = ap.parse_args()

    with psycopg.connect(a.dsn, autocommit=False) as con, con.cursor() as cur:
        cur.execute((ROOT / "sql" / "01_create_schema.sql").read_text())
        for t in ORDER:
            path = a.clean / f"{t}.csv"
            with path.open("rb") as f:
                header = f.readline().decode().strip()
                with cur.copy(f"COPY dw.{t} ({header}) FROM STDIN WITH (FORMAT csv)") as cp:
                    while chunk := f.read(1 << 20):
                        cp.write(chunk)
            cur.execute(f"SELECT count(*) FROM dw.{t}")
            print(f"{t:26s} {cur.fetchone()[0]:>8,d} rows")
        con.commit()
        con.autocommit = True
        cur.execute((ROOT / "sql" / "02_indexes.sql").read_text())


if __name__ == "__main__":
    main()
