"""Clean the raw Olist CSVs and shape them into a star schema.

Reads  data/raw/*.csv  (see download.py)
Writes data/clean/<table>.csv, one file per table in the star schema:

    dim_date, dim_region, dim_customer, dim_seller, dim_category, dim_product,
    fact_orders, fact_shipments, fact_inventory_snapshot

Run:  python python/clean.py [--raw data/raw] [--out data/clean]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Brazilian state -> (name, macro-region). Olist only gives the 2-letter code.
STATES = {
    "AC": ("Acre", "North"), "AL": ("Alagoas", "Northeast"), "AP": ("Amapá", "North"),
    "AM": ("Amazonas", "North"), "BA": ("Bahia", "Northeast"), "CE": ("Ceará", "Northeast"),
    "DF": ("Distrito Federal", "Central-West"), "ES": ("Espírito Santo", "Southeast"),
    "GO": ("Goiás", "Central-West"), "MA": ("Maranhão", "Northeast"),
    "MT": ("Mato Grosso", "Central-West"), "MS": ("Mato Grosso do Sul", "Central-West"),
    "MG": ("Minas Gerais", "Southeast"), "PA": ("Pará", "North"), "PB": ("Paraíba", "Northeast"),
    "PR": ("Paraná", "South"), "PE": ("Pernambuco", "Northeast"), "PI": ("Piauí", "Northeast"),
    "RJ": ("Rio de Janeiro", "Southeast"), "RN": ("Rio Grande do Norte", "Northeast"),
    "RS": ("Rio Grande do Sul", "South"), "RO": ("Rondônia", "North"), "RR": ("Roraima", "North"),
    "SC": ("Santa Catarina", "South"), "SP": ("São Paulo", "Southeast"),
    "SE": ("Sergipe", "Northeast"), "TO": ("Tocantins", "North"),
}

# Olist has no cost or stock data. Inventory turns need both, so they are
# simulated from the real sales with the assumptions below (fixed seed).
SEED = 42
COST_RATIO_RANGE = (0.55, 0.72)     # unit cost as a share of selling price, per category
DAYS_OF_COVER_RANGE = (25, 110)     # target stock cover per category, in days
COVER_NOISE_SIGMA = 0.15            # month-to-month lognormal noise on stock level


def read(raw: Path, name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(raw / f"olist_{name}_dataset.csv", encoding="utf-8-sig", **kw)


def date_key(s: pd.Series) -> pd.Series:
    """Timestamp -> yyyymmdd integer key (nullable)."""
    return pd.to_numeric(s.dt.strftime("%Y%m%d"), errors="coerce").astype("Int64")


def build(raw: Path, out: Path) -> dict:
    log: dict[str, object] = {}
    rng = np.random.default_rng(SEED)

    # ---------------------------------------------------------------- orders
    ts_cols = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
               "order_delivered_customer_date", "order_estimated_delivery_date"]
    orders = read(raw, "orders", parse_dates=ts_cols)
    log["orders_raw"] = len(orders)
    orders = orders.drop_duplicates("order_id")

    # Timestamps that run backwards are data-entry errors: null them rather than
    # dropping the order, so sales still count but lead-time KPIs ignore them.
    bad_carrier = orders.order_delivered_carrier_date < orders.order_purchase_timestamp
    bad_deliv = orders.order_delivered_customer_date < orders.order_purchase_timestamp
    orders.loc[bad_carrier, "order_delivered_carrier_date"] = pd.NaT
    orders.loc[bad_deliv, "order_delivered_customer_date"] = pd.NaT
    log["carrier_before_purchase_nulled"] = int(bad_carrier.sum())
    log["delivered_before_purchase_nulled"] = int(bad_deliv.sum())

    # A "delivered" order without a delivery date can't be measured.
    deliv_no_date = (orders.order_status == "delivered") & orders.order_delivered_customer_date.isna()
    log["delivered_without_date"] = int(deliv_no_date.sum())

    # ------------------------------------------------------------- customers
    cust = read(raw, "customers", dtype={"customer_zip_code_prefix": str})
    cust["customer_city"] = cust.customer_city.str.strip().str.title()
    # customer_id is per order in Olist; customer_unique_id is the person.
    cust_map = cust.set_index("customer_id").customer_unique_id

    # --------------------------------------------------------------- region
    geo = read(raw, "geolocation")
    geo = geo[geo.geolocation_state.isin(STATES)]
    # Drop points outside Brazil's bounding box (the file has a few in Europe).
    geo = geo[geo.geolocation_lat.between(-34, 6) & geo.geolocation_lng.between(-74, -34)]
    cent = geo.groupby("geolocation_state")[["geolocation_lat", "geolocation_lng"]].median()
    dim_region = pd.DataFrame(
        [(code, name, macro) for code, (name, macro) in STATES.items()],
        columns=["state_code", "state_name", "macro_region"],
    ).sort_values("state_code").reset_index(drop=True)
    dim_region.insert(0, "region_key", np.arange(1, len(dim_region) + 1))
    dim_region["latitude"] = dim_region.state_code.map(cent.geolocation_lat).round(4)
    dim_region["longitude"] = dim_region.state_code.map(cent.geolocation_lng).round(4)
    region_key = dim_region.set_index("state_code").region_key

    # One row per real customer: take the state of their latest order.
    cust_o = cust.merge(orders[["customer_id", "order_purchase_timestamp"]], on="customer_id")
    latest = cust_o.sort_values("order_purchase_timestamp").groupby("customer_unique_id").tail(1)
    dim_customer = latest[["customer_unique_id", "customer_city", "customer_state",
                           "customer_zip_code_prefix"]].sort_values("customer_unique_id")
    dim_customer = dim_customer.reset_index(drop=True)
    dim_customer.insert(0, "customer_key", np.arange(1, len(dim_customer) + 1))
    dim_customer["region_key"] = dim_customer.customer_state.map(region_key)
    dim_customer = dim_customer.rename(columns={"customer_city": "city", "customer_state": "state_code",
                                                "customer_zip_code_prefix": "zip_prefix"})
    first = cust_o.groupby("customer_unique_id").order_purchase_timestamp.min()
    dim_customer["first_order_date"] = dim_customer.customer_unique_id.map(first).dt.date
    ckey = dim_customer.set_index("customer_unique_id").customer_key

    # --------------------------------------------------------------- sellers
    sellers = read(raw, "sellers", dtype={"seller_zip_code_prefix": str})
    sellers["seller_city"] = sellers.seller_city.str.strip().str.title()
    dim_seller = sellers.sort_values("seller_id").reset_index(drop=True)
    dim_seller.insert(0, "seller_key", np.arange(1, len(dim_seller) + 1))
    dim_seller = dim_seller.rename(columns={"seller_city": "city", "seller_state": "state_code",
                                            "seller_zip_code_prefix": "zip_prefix"})
    dim_seller["seller_macro_region"] = dim_seller.state_code.map(lambda s: STATES.get(s, ("", "Unknown"))[1])
    skey = dim_seller.set_index("seller_id").seller_key

    # ---------------------------------------------------- products/categories
    prod = read(raw, "products")
    trans = pd.read_csv(raw / "product_category_name_translation.csv", encoding="utf-8-sig")
    trans = dict(zip(trans.product_category_name, trans.product_category_name_english))
    # Two categories have no English translation in the lookup file.
    trans.update({"pc_gamer": "pc_gamer",
                  "portateis_cozinha_e_preparadores_de_alimentos": "kitchen_portables_and_food_prep"})
    prod["product_category_name"] = prod.product_category_name.fillna("sem_categoria")
    trans["sem_categoria"] = "uncategorized"
    prod["category_en"] = prod.product_category_name.map(trans)
    log["products_missing_category"] = int((prod.product_category_name == "sem_categoria").sum())

    dims = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    # Fill missing / zero physical attributes with the category median.
    prod[dims] = prod[dims].replace(0, np.nan)
    log["products_missing_dims"] = int(prod[dims].isna().any(axis=1).sum())
    prod[dims] = prod.groupby("category_en")[dims].transform(lambda c: c.fillna(c.median()))
    prod[dims] = prod[dims].fillna(prod[dims].median())

    cats = sorted(prod.category_en.unique())
    dim_category = pd.DataFrame({"category_key": np.arange(1, len(cats) + 1), "category_en": cats})
    dim_category["category_name"] = (dim_category.category_en.str.replace("_", " ").str.title()
                                     .str.replace(" And ", " & "))
    pt = {v: k for k, v in trans.items()}
    dim_category["category_pt"] = dim_category.category_en.map(pt)
    dim_category["cost_ratio"] = rng.uniform(*COST_RATIO_RANGE, len(cats)).round(3)
    dim_category["target_days_cover"] = rng.integers(*DAYS_OF_COVER_RANGE, len(cats))
    cat_key = dim_category.set_index("category_en").category_key

    vol = prod.product_length_cm * prod.product_height_cm * prod.product_width_cm
    dim_product = pd.DataFrame({
        "product_id": prod.product_id,
        "category_key": prod.category_en.map(cat_key),
        "weight_g": prod.product_weight_g.round(0).astype(int),
        "volume_cm3": vol.round(0).astype(int),
        "photos_qty": prod.product_photos_qty.fillna(0).astype(int),
    })
    dim_product["size_band"] = pd.cut(dim_product.weight_g, [0, 500, 2000, 10000, 1e9],
                                      labels=["Small (<0.5 kg)", "Medium (0.5–2 kg)",
                                              "Large (2–10 kg)", "Bulky (>10 kg)"]).astype(str)
    dim_product = dim_product.sort_values("product_id").reset_index(drop=True)
    dim_product.insert(0, "product_key", np.arange(1, len(dim_product) + 1))
    pkey = dim_product.set_index("product_id").product_key

    # ----------------------------------------------------------- fact_orders
    items = read(raw, "order_items", parse_dates=["shipping_limit_date"])
    log["order_items_raw"] = len(items)
    items = items.drop_duplicates(["order_id", "order_item_id"])
    items = items[items.price > 0]
    fo = items.merge(orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp"]],
                     on="order_id", how="inner")
    fo["customer_key"] = fo.customer_id.map(cust_map).map(ckey)
    fo["region_key"] = fo.customer_key.map(dim_customer.set_index("customer_key").region_key)
    fo["product_key"] = fo.product_id.map(pkey)
    fo["seller_key"] = fo.seller_id.map(skey)
    fo["order_date_key"] = date_key(fo.order_purchase_timestamp)
    fo["shipping_limit_date_key"] = date_key(fo.shipping_limit_date)
    cost_ratio = dim_product.set_index("product_key").category_key.map(
        dim_category.set_index("category_key").cost_ratio)
    fo["est_unit_cost"] = (fo.price * fo.product_key.map(cost_ratio)).round(2)
    fo["is_cancelled"] = fo.order_status.isin(["canceled", "unavailable"]).astype(int)
    fo = fo.rename(columns={"order_item_id": "line_number", "price": "unit_price",
                            "freight_value": "freight"})
    fo["quantity"] = 1  # Olist repeats the row per unit, so each line is one unit
    fact_orders = fo[["order_id", "line_number", "order_date_key", "shipping_limit_date_key",
                      "customer_key", "region_key", "product_key", "seller_key", "order_status",
                      "is_cancelled", "quantity", "unit_price", "freight", "est_unit_cost"]]
    fact_orders = fact_orders.sort_values(["order_date_key", "order_id", "line_number"])
    fact_orders.insert(0, "order_line_key", np.arange(1, len(fact_orders) + 1))

    # -------------------------------------------------------- fact_shipments
    # One shipment per order (Olist tracks a single carrier hand-off and a
    # single delivery per order, even when several sellers are involved).
    reviews = read(raw, "order_reviews")
    rev = reviews.groupby("order_id").review_score.mean()
    agg = fo.groupby("order_id").agg(lines=("line_number", "size"), sellers=("seller_key", "nunique"),
                                     goods_value=("unit_price", "sum"), freight=("freight", "sum"),
                                     seller_key=("seller_key", "first"))
    sh = orders[orders.order_id.isin(agg.index)].copy()
    sh = sh.join(agg, on="order_id")
    sh["customer_key"] = sh.customer_id.map(cust_map).map(ckey)
    sh["region_key"] = sh.customer_key.map(dim_customer.set_index("customer_key").region_key)
    day = pd.Timedelta(days=1)
    sh["lead_time_days"] = ((sh.order_delivered_customer_date - sh.order_purchase_timestamp) / day).round(2)
    sh["approval_hours"] = ((sh.order_approved_at - sh.order_purchase_timestamp) / pd.Timedelta(hours=1)).round(2)
    sh["handling_days"] = ((sh.order_delivered_carrier_date - sh.order_purchase_timestamp) / day).round(2)
    sh["transit_days"] = ((sh.order_delivered_customer_date - sh.order_delivered_carrier_date) / day).round(2)
    sh.loc[sh.transit_days < 0, "transit_days"] = np.nan
    sh["promised_days"] = ((sh.order_estimated_delivery_date - sh.order_purchase_timestamp) / day).round(2)
    sh["is_delivered"] = sh.order_delivered_customer_date.notna().astype(int)
    # On time = delivered on or before the end of the promised day.
    est_end = sh.order_estimated_delivery_date.dt.normalize() + day
    sh["is_on_time"] = np.where(sh.is_delivered == 1,
                                (sh.order_delivered_customer_date < est_end).astype(int), np.nan)
    sh["days_late"] = np.where(sh.is_delivered == 1,
                               ((sh.order_delivered_customer_date.dt.normalize()
                                 - sh.order_estimated_delivery_date.dt.normalize()) / day).clip(lower=0),
                               np.nan)
    sh["is_on_time"] = sh.is_on_time.astype("Int64")
    sh["review_score"] = sh.order_id.map(rev).round(2)
    for c, src in [("order_date_key", "order_purchase_timestamp"),
                   ("shipped_date_key", "order_delivered_carrier_date"),
                   ("delivered_date_key", "order_delivered_customer_date"),
                   ("promised_date_key", "order_estimated_delivery_date")]:
        sh[c] = date_key(sh[src])
    sh = sh.rename(columns={"order_status": "order_status", "lines": "line_count",
                            "sellers": "seller_count", "order_purchase_timestamp": "purchase_ts",
                            "order_delivered_customer_date": "delivered_ts"})
    sh["is_multi_seller"] = (sh.seller_count > 1).astype(int)
    fact_shipments = sh[["order_id", "order_date_key", "shipped_date_key", "delivered_date_key",
                         "promised_date_key", "customer_key", "region_key", "seller_key", "order_status",
                         "line_count", "seller_count", "is_multi_seller", "goods_value", "freight",
                         "approval_hours", "handling_days", "transit_days", "lead_time_days",
                         "promised_days", "is_delivered", "is_on_time", "days_late", "review_score"]]
    fact_shipments = fact_shipments.sort_values(["order_date_key", "order_id"]).reset_index(drop=True)
    fact_shipments.insert(0, "shipment_key", np.arange(1, len(fact_shipments) + 1))
    log["lead_time_over_120d"] = int((fact_shipments.lead_time_days > 120).sum())

    # ------------------------------------------------ fact_inventory_snapshot
    # SIMULATED: month-end stock value per category = target days of cover x
    # trailing-3-month average daily COGS x lognormal noise. See README.
    sold = fo[fo.is_cancelled == 0].copy()
    sold["month"] = sold.order_purchase_timestamp.dt.to_period("M")
    sold["cogs"] = sold.est_unit_cost * sold.quantity
    sold["category_key"] = sold.product_key.map(dim_product.set_index("product_key").category_key)
    months = pd.period_range("2017-01", "2018-08", freq="M")   # months with full data
    grid = pd.MultiIndex.from_product([dim_category.category_key, months], names=["category_key", "month"])
    m = sold.groupby(["category_key", "month"]).cogs.sum().reindex(grid, fill_value=0).reset_index()
    m["days"] = m.month.dt.days_in_month
    m["trail_daily"] = (m.groupby("category_key").cogs.transform(lambda s: s.rolling(3, min_periods=1).sum())
                        / m.groupby("category_key").days.transform(lambda s: s.rolling(3, min_periods=1).sum()))
    cover = m.category_key.map(dim_category.set_index("category_key").target_days_cover)
    noise = rng.lognormal(0, COVER_NOISE_SIGMA, len(m))
    m["closing_stock_value"] = (m.trail_daily * cover * noise).round(2)
    m = m[m.closing_stock_value > 0]
    m["snapshot_date_key"] = date_key(m.month.dt.end_time.dt.normalize())
    fact_inv = m[["snapshot_date_key", "category_key", "closing_stock_value"]].reset_index(drop=True)
    fact_inv.insert(0, "snapshot_key", np.arange(1, len(fact_inv) + 1))

    # -------------------------------------------------------------- dim_date
    # Cover every key used by a fact (seller shipping limits run into 2020).
    last = max(fact_orders.shipping_limit_date_key.max(), fact_shipments.promised_date_key.max())
    dates = pd.date_range("2016-01-01", f"{int(last) // 10000}-12-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": date_key(pd.Series(dates)).values, "date": dates.date,
        "year": dates.year, "quarter": dates.quarter, "quarter_label": "Q" + dates.quarter.astype(str),
        "month": dates.month, "month_name": dates.strftime("%b"), "year_month": dates.strftime("%Y-%m"),
        "iso_week": dates.isocalendar().week.values, "day_of_week": dates.dayofweek + 1,
        "day_name": dates.strftime("%a"), "is_weekend": (dates.dayofweek >= 5).astype(int),
    })
    dim_date["month_start"] = dates.to_period("M").start_time.date
    dim_date["month_key"] = dates.year * 100 + dates.month
    dim_date["month_label"] = dates.strftime("%b %Y")   # English regardless of viewer locale
    # Months with complete data. The report filters on this so axes do not run
    # into the near-empty 2016 start, the Sep/Oct 2018 tail or the 2019-20 dates
    # that only exist for seller shipping limits.
    dim_date["in_reporting_window"] = ((dates >= "2017-01-01") & (dates <= "2018-08-31")).astype(int)

    tables = {
        "dim_date": dim_date, "dim_region": dim_region, "dim_customer": dim_customer,
        "dim_seller": dim_seller, "dim_category": dim_category, "dim_product": dim_product,
        "fact_orders": fact_orders, "fact_shipments": fact_shipments,
        "fact_inventory_snapshot": fact_inv,
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
        log[f"rows_{name}"] = len(df)
    log["orders_in_fact"] = int(fact_orders.order_id.nunique())
    (out / "_clean_log.json").write_text(json.dumps(log, indent=2))
    return log


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "clean")
    a = ap.parse_args()
    for k, v in build(a.raw, a.out).items():
        print(f"{k:34s} {v}")
