"""Scaffold the PBIP project (TMDL semantic model + PBIR report) as text files.

This wrote the first version of powerbi/. After that the files are edited in
Power BI Desktop or by hand and versioned in Git like any other source; rerun
this script only to reset the project.

Run:  python scripts/scaffold_pbip.py [--base-theme <path to CY26SU11.json>]
"""
from __future__ import annotations

import argparse
import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
NAME = "SupplyChainKPI"
NS = uuid.UUID("6f1c3f0e-4b8e-4c2b-9a51-0d3b7c9e2a10")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"


def tag(*parts: str) -> str:
    """Stable lineageTag, so regenerating does not churn the diff."""
    return str(uuid.uuid5(NS, "/".join(parts)))


# --------------------------------------------------------------------------
# Semantic model
# --------------------------------------------------------------------------
# (column name, source column, dataType, extra properties)
I, S, D, F, DT = "int64", "string", "decimal", "double", "dateTime"
HIDE = {"isHidden": True}

TABLES: dict[str, dict] = {
    "Date": dict(src="dim_date", time=True, cols=[
        ("Date Key", "date_key", I, HIDE),
        ("Date", "date", DT, {"isKey": True, "formatString": "yyyy-mm-dd"}),
        ("Year", "year", I, {"formatString": "0"}),
        ("Quarter", "quarter_label", S, {}),
        ("Month Number", "month", I, HIDE),
        ("Month", "month_name", S, {"sortByColumn": "Month Number"}),
        ("Year Month", "year_month", S, {}),
        ("ISO Week", "iso_week", I, {}),
        ("Day of Week Number", "day_of_week", I, HIDE),
        ("Day of Week", "day_name", S, {"sortByColumn": "Day of Week Number"}),
        ("Is Weekend", "is_weekend", I, {}),
        ("Month Start", "month_start", DT, {"formatString": "mmm yyyy"}),
        ("Month Key", "month_key", I, HIDE),
        ("Month Label", "month_label", S, {"sortByColumn": "Month Key"}),
        ("In Reporting Window", "in_reporting_window", I, {}),
    ]),
    "Region": dict(src="dim_region", cols=[
        ("Region Key", "region_key", I, HIDE),
        ("State Code", "state_code", S, {"dataCategory": "StateOrProvince"}),
        ("State", "state_name", S, {"dataCategory": "StateOrProvince"}),
        ("Macro Region", "macro_region", S, {}),
        ("Latitude", "latitude", D, {"dataCategory": "Latitude", "summarizeBy": "none"}),
        ("Longitude", "longitude", D, {"dataCategory": "Longitude", "summarizeBy": "none"}),
    ]),
    "Customer": dict(src="dim_customer", cols=[
        ("Customer Key", "customer_key", I, HIDE),
        ("Customer ID", "customer_unique_id", S, {}),
        ("City", "city", S, {"dataCategory": "City"}),
        ("State Code", "state_code", S, {}),
        ("Zip Prefix", "zip_prefix", S, {}),
        ("Region Key", "region_key", I, HIDE),
        ("First Order Date", "first_order_date", DT, {"formatString": "yyyy-mm-dd"}),
    ]),
    "Seller": dict(src="dim_seller", cols=[
        ("Seller Key", "seller_key", I, HIDE),
        ("Seller ID", "seller_id", S, {}),
        ("Zip Prefix", "zip_prefix", S, {}),
        ("City", "city", S, {"dataCategory": "City"}),
        ("State Code", "state_code", S, {}),
        ("Seller Macro Region", "seller_macro_region", S, {}),
    ]),
    "Category": dict(src="dim_category", cols=[
        ("Category Key", "category_key", I, HIDE),
        ("Category Code", "category_en", S, HIDE),
        ("Category", "category_name", S, {}),
        ("Category (PT)", "category_pt", S, {}),
        ("Cost Ratio", "cost_ratio", D, {"formatString": "0.0%", "summarizeBy": "none"}),
        ("Target Days Cover", "target_days_cover", I, {"summarizeBy": "none"}),
    ]),
    "Product": dict(src="dim_product", cols=[
        ("Product Key", "product_key", I, HIDE),
        ("Product ID", "product_id", S, {}),
        ("Category Key", "category_key", I, HIDE),
        ("Weight (g)", "weight_g", I, {"summarizeBy": "none"}),
        ("Volume (cm3)", "volume_cm3", I, {"summarizeBy": "none"}),
        ("Photos", "photos_qty", I, {"summarizeBy": "none"}),
        ("Size Band", "size_band", S, {}),
    ]),
    "Order Lines": dict(src="fact_orders", cols=[
        ("Order Line Key", "order_line_key", I, HIDE),
        ("Order ID", "order_id", S, {}),
        ("Line Number", "line_number", I, {"summarizeBy": "none"}),
        ("Order Date Key", "order_date_key", I, HIDE),
        ("Shipping Limit Date Key", "shipping_limit_date_key", I, HIDE),
        ("Customer Key", "customer_key", I, HIDE),
        ("Region Key", "region_key", I, HIDE),
        ("Product Key", "product_key", I, HIDE),
        ("Seller Key", "seller_key", I, HIDE),
        ("Order Status", "order_status", S, {}),
        ("Is Cancelled", "is_cancelled", I, HIDE),
        ("Quantity", "quantity", I, HIDE),
        ("Unit Price", "unit_price", D, {**HIDE, "formatString": "#,0.00"}),
        ("Freight", "freight", D, {**HIDE, "formatString": "#,0.00"}),
        ("Est Unit Cost", "est_unit_cost", D, {**HIDE, "formatString": "#,0.00"}),
    ]),
    "Shipments": dict(src="fact_shipments", cols=[
        ("Shipment Key", "shipment_key", I, HIDE),
        ("Order ID", "order_id", S, {}),
        ("Order Date Key", "order_date_key", I, HIDE),
        ("Shipped Date Key", "shipped_date_key", I, HIDE),
        ("Delivered Date Key", "delivered_date_key", I, HIDE),
        ("Promised Date Key", "promised_date_key", I, HIDE),
        ("Customer Key", "customer_key", I, HIDE),
        ("Region Key", "region_key", I, HIDE),
        ("Seller Key", "seller_key", I, HIDE),
        ("Order Status", "order_status", S, {}),
        ("Line Count", "line_count", I, HIDE),
        ("Seller Count", "seller_count", I, HIDE),
        ("Is Multi Seller", "is_multi_seller", I, {}),
        ("Goods Value", "goods_value", D, HIDE),
        ("Freight", "freight", D, HIDE),
        ("Approval Hours", "approval_hours", D, HIDE),
        ("Handling Days", "handling_days", D, HIDE),
        ("Transit Days", "transit_days", D, HIDE),
        ("Lead Time Days", "lead_time_days", D, HIDE),
        ("Promised Days", "promised_days", D, HIDE),
        ("Is Delivered", "is_delivered", I, HIDE),
        ("Is On Time", "is_on_time", I, HIDE),
        ("Days Late", "days_late", D, HIDE),
        ("Review Score", "review_score", D, HIDE),
    ]),
    "Inventory Snapshot": dict(src="fact_inventory_snapshot", cols=[
        ("Snapshot Key", "snapshot_key", I, HIDE),
        ("Snapshot Date Key", "snapshot_date_key", I, HIDE),
        ("Category Key", "category_key", I, HIDE),
        ("Closing Stock Value", "closing_stock_value", D, {**HIDE, "formatString": "#,0"}),
    ]),
}

# Data-quality results, written by the data-quality-monitor project into schema dq.
TABLES.update({
    "DQ Runs": dict(src="run_report", schema="dq", cols=[
        ("Run ID", "run_id", I, {"summarizeBy": "none"}),
        ("Target Schema", "target_schema", S, {}),
        ("Started At", "started_at", DT, {"formatString": "yyyy-mm-dd hh:nn"}),
        ("Finished At", "finished_at", DT, {"formatString": "yyyy-mm-dd hh:nn"}),
        ("Checks Total", "checks_total", I, HIDE),
        ("Checks Failed", "checks_failed", I, HIDE),
        ("Checks Error", "checks_error", I, HIDE),
        ("Run Status", "status", S, {}),
        ("Triggered By", "triggered_by", S, {}),
        ("Run Label", "run_label", S, {"sortByColumn": "Run ID"}),
        ("Duration (s)", "duration_s", D, {"summarizeBy": "none"}),
    ]),
    "DQ Results": dict(src="check_result", schema="dq", cols=[
        ("Run ID", "run_id", I, HIDE),
        ("Check ID", "check_id", S, {}),
        ("Target Schema", "target_schema", S, HIDE),
        ("Table", "table_name", S, {}),
        ("Column", "column_name", S, {}),
        ("Category", "category", S, {}),
        ("Severity", "severity", S, {}),
        ("Description", "description", S, {}),
        ("Expectation", "expectation", S, {}),
        ("Status", "status", S, {}),
        ("Unexpected Count", "unexpected_count", I, HIDE),
        ("Element Count", "element_count", I, HIDE),
        ("Observed", "observed_value", S, {}),
        ("Expected", "expected_value", S, {}),
        ("Sample", "sample", S, {}),
        ("Duration (ms)", "duration_ms", I, HIDE),
    ]),
    "DQ Seeded Issues": dict(src="seeded_issue_report", schema="dq", cols=[
        ("Issue ID", "issue_id", S, {}),
        ("Seeded Defect", "description", S, {}),
        ("Rows Affected", "rows_affected", I, {"summarizeBy": "none"}),
        ("Expected Checks", "expected_checks", S, {}),
        ("Caught By", "caught_by", S, {}),
        ("Verified Run ID", "verified_run_id", I, HIDE),
        ("Result", "result", S, {}),
    ]),
})

# (from table, from column, to table, to column, active)
RELATIONSHIPS = [
    ("Order Lines", "Order Date Key", "Date", "Date Key", True),
    ("Order Lines", "Customer Key", "Customer", "Customer Key", True),
    ("Order Lines", "Region Key", "Region", "Region Key", True),
    ("Order Lines", "Product Key", "Product", "Product Key", True),
    ("Order Lines", "Seller Key", "Seller", "Seller Key", True),
    ("Shipments", "Order Date Key", "Date", "Date Key", True),
    ("Shipments", "Delivered Date Key", "Date", "Date Key", False),
    ("Shipments", "Customer Key", "Customer", "Customer Key", True),
    ("Shipments", "Region Key", "Region", "Region Key", True),
    ("Shipments", "Seller Key", "Seller", "Seller Key", True),
    ("Product", "Category Key", "Category", "Category Key", True),
    ("Inventory Snapshot", "Snapshot Date Key", "Date", "Date Key", True),
    ("Inventory Snapshot", "Category Key", "Category", "Category Key", True),
    ("DQ Results", "Run ID", "DQ Runs", "Run ID", True),
]

PCT, DAYS, CUR, NUM, RATIO = "0.0%", "0.0", "\\R$ #,0", "#,0", "0.00"
# (folder, name, format, description, DAX)
MEASURES: list[tuple[str, str, str, str, str]] = [
    # ---- Sales
    ("Sales", "Net Sales", CUR, "Item revenue (price x quantity) on orders that were not cancelled.",
     "CALCULATE (\n    SUMX ( 'Order Lines', 'Order Lines'[Unit Price] * 'Order Lines'[Quantity] ),\n"
     "    'Order Lines'[Is Cancelled] = 0\n)"),
    ("Sales", "Freight Revenue", CUR, "Freight charged to customers on non-cancelled orders.",
     "CALCULATE ( SUM ( 'Order Lines'[Freight] ), 'Order Lines'[Is Cancelled] = 0 )"),
    ("Sales", "Orders", NUM, "Distinct non-cancelled orders.",
     "CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Order ID] ), 'Order Lines'[Is Cancelled] = 0 )"),
    ("Sales", "Units", NUM, "Units sold on non-cancelled orders.",
     "CALCULATE ( SUM ( 'Order Lines'[Quantity] ), 'Order Lines'[Is Cancelled] = 0 )"),
    ("Sales", "Avg Order Value", CUR, "Net sales per order.", "DIVIDE ( [Net Sales], [Orders] )"),
    ("Sales", "Customers", NUM, "Distinct customers with a non-cancelled order.",
     "CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Customer Key] ), 'Order Lines'[Is Cancelled] = 0 )"),
    ("Sales", "Cancellation Rate", PCT, "Share of orders cancelled or unavailable.",
     "DIVIDE (\n    CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Order ID] ), 'Order Lines'[Is Cancelled] = 1 ),\n"
     "    DISTINCTCOUNT ( 'Order Lines'[Order ID] )\n)"),
    ("Sales", "Freight % of Sales", PCT, "Freight as a share of item revenue.",
     "DIVIDE ( [Freight Revenue], [Net Sales] )"),
    # ---- Growth
    ("Growth", "Net Sales PY", CUR, "Net sales in the same period last year.",
     "CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Growth", "Net Sales YoY %", PCT,
     "Year-over-year growth in net sales. Blank when there is no prior-year value to compare.",
     "VAR _cy = [Net Sales]\nVAR _py = [Net Sales PY]\nRETURN\n    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( _cy ), DIVIDE ( _cy - _py, _py ) )"),
    ("Growth", "Orders PY", NUM, "Orders in the same period last year.",
     "CALCULATE ( [Orders], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Growth", "Orders YoY %", PCT, "Year-over-year growth in orders.",
     "VAR _cy = [Orders]\nVAR _py = [Orders PY]\nRETURN\n    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( _cy ), DIVIDE ( _cy - _py, _py ) )"),
    ("Growth", "Orders YTD YoY %", PCT, "YTD orders versus prior-year YTD.",
     "VAR _cy = CALCULATE ( [Orders], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )\n"
     "VAR _py = CALCULATE ( CALCULATE ( [Orders], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 ), SAMEPERIODLASTYEAR ( 'Date'[Date] ) )\n"
     "RETURN\n    IF ( NOT ISBLANK ( _py ), DIVIDE ( _cy - _py, _py ) )"),
    ("Growth", "Net Sales YTD", CUR, "Year-to-date net sales.", "CALCULATE ( [Net Sales], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Growth", "Net Sales YTD PY", CUR, "Prior-year YTD net sales, to the same day.",
     "CALCULATE ( [Net Sales YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Growth", "Net Sales YTD YoY %", PCT, "YTD net sales versus prior-year YTD.",
     "VAR _py = [Net Sales YTD PY]\nRETURN\n    IF ( NOT ISBLANK ( _py ), DIVIDE ( [Net Sales YTD] - _py, _py ) )"),
    # ---- Delivery
    ("Delivery", "Delivered Orders", NUM, "Orders with a recorded customer delivery.",
     "CALCULATE ( COUNTROWS ( Shipments ), Shipments[Is Delivered] = 1 )"),
    ("Delivery", "On-Time Orders", NUM, "Delivered orders that arrived by the promised (estimated) date.",
     "CALCULATE ( COUNTROWS ( Shipments ), Shipments[Is On Time] = 1 )"),
    ("Delivery", "Late Orders", NUM, "Delivered orders that arrived after the promised date.",
     "[Delivered Orders] - [On-Time Orders]"),
    ("Delivery", "OTD %", PCT, "On-time delivery: share of delivered orders that arrived by the promised date.",
     "DIVIDE ( [On-Time Orders], [Delivered Orders] )"),
    ("Delivery", "OTD Target", PCT, "Service-level target for on-time delivery.", "0.93"),
    ("Delivery", "OTD vs Target (pp)", "+0.0;-0.0;0.0", "OTD % minus target, in percentage points.",
     "IF ( NOT ISBLANK ( [OTD %] ), ( [OTD %] - [OTD Target] ) * 100 )"),
    ("Delivery", "OTD % PY", PCT, "On-time delivery in the same period last year.",
     "CALCULATE ( [OTD %], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Delivery", "OTD % YoY (pp)", "+0.0;-0.0;0.0", "Change in OTD % versus last year, in percentage points.",
     "VAR _py = [OTD % PY]\nRETURN\n    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( [OTD %] ), ( [OTD %] - _py ) * 100 )"),
    ("Delivery", "OTD % by Delivery Date", PCT,
     "OTD % with orders dated by the day they were delivered instead of the day they were placed.",
     "CALCULATE (\n    [OTD %],\n    USERELATIONSHIP ( Shipments[Delivered Date Key], 'Date'[Date Key] )\n)"),
    ("Delivery", "Avg Days Late", DAYS, "Average days past the promised date, for late orders only.",
     "CALCULATE ( AVERAGE ( Shipments[Days Late] ), Shipments[Is On Time] = 0 )"),
    ("Delivery", "Avg Review Score", RATIO, "Average customer review score (1-5).",
     "AVERAGE ( Shipments[Review Score] )"),
    ("Delivery", "Review Score Gap Late vs On-Time", "+0.00;-0.00;0.00",
     "Review score of late orders minus that of on-time orders.",
     "CALCULATE ( [Avg Review Score], Shipments[Is On Time] = 0 )\n"
     "    - CALCULATE ( [Avg Review Score], Shipments[Is On Time] = 1 )"),
    # ---- Lead time
    ("Lead Time", "Avg Lead Time (days)", DAYS, "Average days from purchase to customer delivery.",
     "AVERAGE ( Shipments[Lead Time Days] )"),
    ("Lead Time", "Median Lead Time (days)", DAYS, "Median days from purchase to delivery.",
     "MEDIAN ( Shipments[Lead Time Days] )"),
    ("Lead Time", "P90 Lead Time (days)", DAYS, "90th percentile of lead time - the slow tail.",
     "PERCENTILE.INC ( Shipments[Lead Time Days], 0.9 )"),
    ("Lead Time", "Avg Lead Time PY", DAYS, "Average lead time in the same period last year.",
     "CALCULATE ( [Avg Lead Time (days)], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
    ("Lead Time", "Lead Time YoY (days)", "+0.0;-0.0;0.0", "Change in average lead time versus last year.",
     "VAR _py = [Avg Lead Time PY]\nRETURN\n    IF ( NOT ISBLANK ( _py ), [Avg Lead Time (days)] - _py )"),
    ("Lead Time", "Avg Handling (days)", DAYS, "Purchase to hand-off to the carrier.",
     "AVERAGE ( Shipments[Handling Days] )"),
    ("Lead Time", "Avg Transit (days)", DAYS, "Carrier hand-off to customer delivery.",
     "AVERAGE ( Shipments[Transit Days] )"),
    ("Lead Time", "Avg Promised (days)", DAYS, "Purchase to the delivery date promised at checkout.",
     "AVERAGE ( Shipments[Promised Days] )"),
    ("Lead Time", "Avg Buffer vs Promise (days)", DAYS,
     "How many days early orders arrive versus the promise, on average (negative = late).",
     "CALCULATE (\n    AVERAGEX ( Shipments, Shipments[Promised Days] - Shipments[Lead Time Days] ),\n"
     "    Shipments[Is Delivered] = 1\n)"),
    # ---- Inventory (SIMULATED cost and stock, see README)
    ("Inventory", "COGS", CUR, "Estimated cost of goods sold (simulated unit cost x quantity).",
     "CALCULATE (\n    SUMX ( 'Order Lines', 'Order Lines'[Est Unit Cost] * 'Order Lines'[Quantity] ),\n"
     "    'Order Lines'[Is Cancelled] = 0\n)"),
    ("Inventory", "Gross Margin %", PCT, "1 - COGS / net sales (simulated cost).",
     "DIVIDE ( [Net Sales] - [COGS], [Net Sales] )"),
    ("Inventory", "Closing Stock Value", CUR, "Stock value at the last month end in the period (semi-additive).",
     "VAR _last =\n    CALCULATE ( MAX ( 'Inventory Snapshot'[Snapshot Date Key] ) )\nRETURN\n"
     "    CALCULATE (\n        SUM ( 'Inventory Snapshot'[Closing Stock Value] ),\n"
     "        'Date'[Date Key] = _last\n    )"),
    ("Inventory", "Avg Inventory Value", CUR, "Average of month-end stock values in the period.",
     "AVERAGEX (\n    VALUES ( 'Inventory Snapshot'[Snapshot Date Key] ),\n"
     "    CALCULATE ( SUM ( 'Inventory Snapshot'[Closing Stock Value] ) )\n)"),
    ("Inventory", "Inventory Turns (TTM)", RATIO,
     "Trailing-twelve-month COGS / average month-end stock value, ending at the last snapshot in context. "
     "Annualised when fewer than 12 snapshots exist.",
     "VAR _end =\n    CALCULATE ( MAX ( 'Date'[Date] ), 'Inventory Snapshot' )\n"
     "VAR _window =\n    DATESINPERIOD ( 'Date'[Date], _end, -12, MONTH )\n"
     "VAR _firstKey =\n    CALCULATE ( MIN ( 'Inventory Snapshot'[Snapshot Date Key] ), REMOVEFILTERS ( 'Date' ) )\n"
     "VAR _firstSnap =\n    DATE ( INT ( _firstKey / 10000 ), MOD ( INT ( _firstKey / 100 ), 100 ), 1 )\n"
     "VAR _months =\n    CALCULATE ( DISTINCTCOUNT ( 'Inventory Snapshot'[Snapshot Date Key] ), _window )\n"
     "VAR _cogs =\n    CALCULATE ( [COGS], _window, 'Date'[Date] >= _firstSnap )\n"
     "VAR _inv =\n    CALCULATE ( [Avg Inventory Value], _window )\nRETURN\n"
     "    IF ( _months > 0, DIVIDE ( _cogs, _inv ) * DIVIDE ( 12, _months ) )"),
    ("Inventory", "Days of Inventory (TTM)", DAYS, "365 / inventory turns: days of stock on hand.",
     "DIVIDE ( 365, [Inventory Turns (TTM)] )"),
    ("Inventory", "Inventory Turns PY", RATIO, "Inventory turns one year earlier.",
     "CALCULATE ( [Inventory Turns (TTM)], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )"),
]

_LATEST = "VAR _r = [Latest Run ID]\nRETURN\n    "
MEASURES += [
    ("Data Health", "Latest Run ID", "0", "Most recent run for the selected target schema.",
     "CALCULATE ( MAX ( 'DQ Runs'[Run ID] ), ALLSELECTED ( 'DQ Runs' ) )"),
    ("Data Health", "Last Run", "", "When the latest run finished (text, so it reads the same in every locale).",
     _LATEST + "FORMAT ( CALCULATE ( MAX ( 'DQ Runs'[Finished At] ), REMOVEFILTERS ( 'DQ Runs' ), "
               "'DQ Runs'[Run ID] = _r ), \"d mmm\" )"),
    ("Data Health", "Checks Run (Latest)", NUM, "Checks executed in the latest run (skipped ones excluded).",
     _LATEST + "CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, "
               "'DQ Results'[Status] <> \"skipped\" ) + 0"),
    ("Data Health", "Failed Checks (Latest)", NUM, "Checks that failed in the latest run.",
     _LATEST + "CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, "
               "'DQ Results'[Status] = \"failed\" ) + 0"),
    ("Data Health", "Errored Checks (Latest)", NUM, "Checks that could not run in the latest run.",
     _LATEST + "CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, "
               "'DQ Results'[Status] = \"error\" ) + 0"),
    ("Data Health", "Critical Failures (Latest)", NUM, "Failed checks with critical severity, latest run.",
     _LATEST + "CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, "
               "'DQ Results'[Status] = \"failed\", 'DQ Results'[Severity] = \"critical\" ) + 0"),
    ("Data Health", "Pass Rate (Latest)", PCT, "Share of executed checks that passed in the latest run.",
     "DIVIDE ( [Checks Run (Latest)] - [Failed Checks (Latest)] - [Errored Checks (Latest)], [Checks Run (Latest)] )"),
    ("Data Health", "Check Status (Latest)", "", "Status of each check in the latest run.",
     _LATEST + "CALCULATE ( SELECTEDVALUE ( 'DQ Results'[Status] ), 'DQ Results'[Run ID] = _r )"),
    ("Data Health", "Flagged (Latest)", NUM,
     "Offending rows in the latest run (for count and sum checks: the absolute difference).",
     _LATEST + "CALCULATE ( SUM ( 'DQ Results'[Unexpected Count] ), 'DQ Results'[Run ID] = _r )"),
    ("Data Health", "Failed Checks (Run)", NUM, "Failed checks per run, for the run history.",
     "CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Status] = \"failed\" ) + 0"),
    ("Data Health", "Seeded Issues", NUM, "Defects injected into dw_seeded.",
     "COUNTROWS ( 'DQ Seeded Issues' )"),
    ("Data Health", "Seeded Issues Caught", NUM, "Seeded defects for which every expected check failed.",
     "CALCULATE ( COUNTROWS ( 'DQ Seeded Issues' ), 'DQ Seeded Issues'[Result] = \"Caught\" ) + 0"),
    ("Card Labels", "Label DQ Run", "", "Card label: latest run id and trigger.",
     _LATEST + "FORMAT ( CALCULATE ( MAX ( 'DQ Runs'[Finished At] ), REMOVEFILTERS ( 'DQ Runs' ), "
               "'DQ Runs'[Run ID] = _r ), \"hh:nn\" ) & \" · run #\" & _r & \" · \" & "
               "CALCULATE ( SELECTEDVALUE ( 'DQ Runs'[Triggered By] ), REMOVEFILTERS ( 'DQ Runs' ), "
               "'DQ Runs'[Run ID] = _r )"),
    ("Card Labels", "Label DQ Seeded", "", "Card label: seeded defects total.",
     "\"of \" & [Seeded Issues] & \" seeded defects\""),
]

# Text measures that feed card labels (comparison shown under the value).
# (key, label, comparison measure, format, suffix)
CARD_LABELS = [
    ("Net Sales", "Net Sales YTD YoY %", "+0%;-0%", "YTD vs LY"),
    ("Orders", "Orders YTD YoY %", "+0%;-0%", "YTD vs LY"),
    ("OTD", "OTD vs Target (pp)", "+0.0;-0.0", "pp vs 93% target"),
    ("OTD YoY", "OTD % YoY (pp)", "+0.0;-0.0", "pp vs LY"),
    ("Lead Time", "Median Lead Time (days)", "0.0", "days median"),
    ("Turns", "Days of Inventory (TTM)", "0", "days of stock"),
    ("Review", "Review Score Gap Late vs On-Time", "+0.00;-0.00", "late vs on-time"),
    ("Buffer", "Avg Promised (days)", "0.0", "days promised"),
    ("Sales YTD", "Net Sales YTD YoY %", "+0%;-0%", "vs LY YTD"),
    ("DQ Critical", "Critical Failures (Latest)", "0", "critical"),
    ("DQ Errors", "Errored Checks (Latest)", "0", "could not run"),
]
for key, comp, fmt, suffix in CARD_LABELS:
    MEASURES.append(("Card Labels", f"Label {key}", "", f"Card label text: {comp}, formatted.",
                     f"VAR _v = [{comp}]\nRETURN\n    IF ( ISBLANK ( _v ), \" \", "
                     f"FORMAT ( _v, \"{fmt}\" ) & \" {suffix}\" )"))

MEASURE_TABLE = "KPI Measures"


def tmdl_props(props: dict) -> list[str]:
    out = []
    for k, v in props.items():
        if v is True:
            out.append(f"\t\t{k}")
        else:
            out.append(f"\t\t{k}: {v}")
    return out


def quote(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " -%()/.") else name


def table_tmdl(name: str, spec: dict) -> str:
    L = [f"table {quote(name)}", f"\tlineageTag: {tag('t', name)}"]
    if spec.get("time"):
        L.append("\tdataCategory: Time")
    L.append("")
    for col, src, dtype, extra in spec["cols"]:
        props = {"dataType": dtype}
        props.update({k: v for k, v in extra.items() if k not in ("summarizeBy", "sortByColumn")})
        if "sortByColumn" in extra:
            props["sortByColumn"] = quote(extra["sortByColumn"])
        props["lineageTag"] = tag("c", name, col)
        props["summarizeBy"] = extra.get("summarizeBy", "none" if dtype in (I, S, DT) else "sum")
        props["sourceColumn"] = src
        L.append(f"\tcolumn {quote(col)}")
        L += tmdl_props(props)
        L.append("")
        L.append("\t\tannotation SummarizationSetBy = Automatic")
        L.append("")
    L += [
        f"\tpartition {quote(name)} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = PostgreSQL.Database(PgServer, PgDatabase),",
        f"\t\t\t\t    Data = Source{{[Schema = \"{spec.get('schema', 'dw')}\", Item = \"{spec['src']}\"]}}[Data]",
        "\t\t\t\tin",
        "\t\t\t\t    Data",
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(L)


def measures_tmdl() -> str:
    L = [f"table '{MEASURE_TABLE}'", f"\tlineageTag: {tag('t', MEASURE_TABLE)}", ""]
    for folder, name, fmt, desc, dax in MEASURES:
        L.append(f"\t/// {desc}")
        body = dax.split("\n")
        if len(body) == 1:
            L.append(f"\tmeasure {quote(name)} = {dax}")
        else:
            L.append(f"\tmeasure {quote(name)} =")
            L += [f"\t\t\t{line}" for line in body]
        if fmt:
            L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tdisplayFolder: {folder}")
        L.append(f"\t\tlineageTag: {tag('m', name)}")
        L.append("")
    # A measure-only table needs a column; hide a single dummy one.
    L += [
        "\tcolumn _",
        "\t\tdataType: string",
        "\t\tisHidden",
        f"\t\tlineageTag: {tag('c', MEASURE_TABLE, '_')}",
        "\t\tsummarizeBy: none",
        "\t\tisNameInferred",
        "\t\tsourceColumn: [_]",
        "",
        "\t\tannotation SummarizationSetBy = Automatic",
        "",
        f"\tpartition '{MEASURE_TABLE}' = calculated",
        "\t\tmode: import",
        "\t\tsource = ROW ( \"_\", BLANK () )",
        "",
        "\tannotation PBI_Id = " + tag("pbi", MEASURE_TABLE).replace("-", ""),
        "",
    ]
    return "\n".join(L)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def build_model() -> None:
    sm = PBI / f"{NAME}.SemanticModel"
    d = sm / "definition"
    write_json(sm / "definition.pbism", {
        "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}})
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n\n")
    order = list(TABLES) + [MEASURE_TABLE]
    model = [
        "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures", "\tsourceQueryCulture: en-US", "\tdataAccessOptions",
        "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        "annotation PBI_QueryOrder = " + json.dumps(["PgServer", "PgDatabase"] + list(TABLES)),
        "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        "annotation PBIDesktopVersion = 2.160.1151.0", "",
    ]
    model += [f"ref table {quote(t)}" for t in order]
    model += ["", "ref cultureInfo en-US", ""]
    write(d / "model.tmdl", "\n".join(model))
    write(d / "expressions.tmdl", "\n".join([
        'expression PgServer = "localhost" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('e', 'PgServer')}", "", "\tannotation PBI_ResultType = Text", "",
        'expression PgDatabase = "supplychain" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('e', 'PgDatabase')}", "", "\tannotation PBI_ResultType = Text", "",
    ]))
    rel = []
    for ft, fc, tt, tc, active in RELATIONSHIPS:
        rel.append(f"relationship {tag('r', ft, fc, tt)}")
        if not active:
            rel.append("\tisActive: false")
        rel.append(f"\tfromColumn: {quote(ft)}.{quote(fc)}")
        rel.append(f"\ttoColumn: {quote(tt)}.{quote(tc)}")
        rel.append("")
    write(d / "relationships.tmdl", "\n".join(rel))
    write(d / "cultures" / "en-US.tmdl", "cultureInfo en-US\n\n\tlinguisticMetadata =\n"
          "\t\t\t{\n\t\t\t  \"Version\": \"1.0.0\",\n\t\t\t  \"Language\": \"en-US\"\n\t\t\t}\n"
          "\t\tcontentType: json\n\n")
    tdir = d / "tables"
    if tdir.exists():
        shutil.rmtree(tdir)
    for name, spec in TABLES.items():
        write(tdir / f"{name}.tmdl", table_tmdl(name, spec))
    write(tdir / f"{MEASURE_TABLE}.tmdl", measures_tmdl())


# --------------------------------------------------------------------------
# Report (PBIR)
# --------------------------------------------------------------------------
VC = f"{SCHEMA}/item/report/definition/visualContainer/2.13.0/schema.json"
INK, MUTED, SURFACE, CARD = "#1D2433", "#5B6475", "#F4F5F7", "#FFFFFF"
BLUE, ORANGE, AQUA, GREY, RED, GREEN = "#2A78D6", "#EB6834", "#1BAF7A", "#A3A9B5", "#E34948", "#008300"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = f"'{v}'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_: str):
    return {"solid": {"color": lit(hex_)}}


def m(name: str):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE}}, "Property": name}}


def c(table: str, col: str):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def proj(field: dict, display: str | None = None):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    return p


def container(title: str | None, subtitle: str | None = None) -> dict:
    o = {
        "background": [{"properties": {"show": lit(True), "color": color(CARD), "transparency": lit(0)}}],
        "border": [{"properties": {"show": lit(True), "color": color("#E3E6EB"), "radius": lit(8)}}],
        "padding": [{"properties": {"top": lit(10), "bottom": lit(8), "left": lit(12), "right": lit(12)}}],
        "dropShadow": [{"properties": {"show": lit(False)}}],
    }
    if title:
        o["title"] = [{"properties": {"show": lit(True), "text": lit(title), "fontColor": color(INK),
                                      "fontSize": lit(11), "bold": lit(True), "fontFamily": lit("Segoe UI Semibold")}}]
    else:
        o["title"] = [{"properties": {"show": lit(False)}}]
    if subtitle:
        o["subTitle"] = [{"properties": {"show": lit(True), "text": lit(subtitle), "fontColor": color(MUTED),
                                         "fontSize": lit(9)}}]
    return o


class Page:
    def __init__(self, name: str, display: str):
        self.name, self.display, self.visuals = name, display, []

    def add(self, vid: str, x, y, w, h, visual: dict) -> None:
        self.visuals.append({"$schema": VC, "name": vid,
                             "position": {"x": x, "y": y, "z": len(self.visuals) * 1000, "width": w,
                                          "height": h, "tabOrder": len(self.visuals) * 1000},
                             "visual": visual})


def header(page: Page, title: str, subtitle: str) -> None:
    page.add("header", 24, 6, 900, 72, {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": title, "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "18pt",
                                                         "color": INK}}]},
            {"textRuns": [{"value": subtitle, "textStyle": {"fontFamily": "Segoe UI", "fontSize": "10pt",
                                                            "color": MUTED}}]}]}}]},
        "visualContainerObjects": {"background": [{"properties": {"show": lit(False)}}],
                                   "title": [{"properties": {"show": lit(False)}}]},
    })


def slicer(page: Page, vid: str, x, y, w, h, field, title: str, dropdown=True, selected: str | None = None) -> None:
    extra = {}
    if selected is not None:
        ent, prop = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
        extra["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2, "From": [{"Name": "d", "Entity": ent, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                "Values": [[{"Literal": {"Value": f"'{selected}'"}}]]}}}]}}}}]
        extra["selection"] = [{"properties": {"singleSelect": lit(True)}}]
    page.add(vid, x, y, w, h, {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [proj(field)]}}},
        "objects": {"data": [{"properties": {"mode": lit("Dropdown" if dropdown else "Basic")}}],
                    "header": [{"properties": {"show": lit(True), "text": lit(title), "fontColor": color(MUTED),
                                               "textSize": lit(9)}}], **extra},
        "visualContainerObjects": {"background": [{"properties": {"show": lit(False)}}],
                                   "title": [{"properties": {"show": lit(False)}}]},
        "syncGroup": {"groupName": title, "fieldChanges": True, "filterChanges": True},
    })


def kpi_card(page: Page, vid: str, x, y, w, h, value: str, label: str, label_measure: str | None = None) -> None:
    """New card visual (cardVisual). The label under the value can be a text measure."""
    qs = {"Data": {"projections": [proj(m(value))]}}
    text = {"expr": m(f"Label {label_measure}")} if label_measure else lit(" ")
    objs: dict = {
        "layout": [{"properties": {"style": lit("Cards")}}],
        "value": [{"properties": {"fontSize": lit(20), "fontColor": color(INK),
                                  "fontFamily": lit("Segoe UI Semibold")}, "selector": {"id": "default"}}],
        "label": [{"properties": {"show": lit(True), "position": lit("belowValue"), "text": text,
                                  "fontColor": color(MUTED), "fontSize": lit(9)}, "selector": {"id": "default"}}],
        "accentBar": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
        "padding": [{"properties": {"paddingIndividual": lit(False), "paddingUniform": lit(4)},
                     "selector": {"id": "default"}}],
    }
    page.add(vid, x, y, w, h, {"visualType": "cardVisual", "query": {"queryState": qs},
                               "objects": objs, "visualContainerObjects": container(label)})


def axis_objs(y_fmt_pct=False, show_legend=False) -> dict:
    o = {
        "categoryAxis": [{"properties": {"showAxisTitle": lit(False), "labelColor": color(MUTED), "fontSize": lit(9),
                                         "gridlineShow": lit(False)}}],
        "valueAxis": [{"properties": {"showAxisTitle": lit(False), "labelColor": color(MUTED), "fontSize": lit(9),
                                      "gridlineColor": color("#ECEEF1"), "gridlineThickness": lit(1)}}],
        "legend": [{"properties": {"show": lit(show_legend), "position": lit("Top"), "labelColor": color(MUTED),
                                   "fontSize": lit(9)}}],
    }
    return o


def line_chart(page, vid, x, y, w, h, cat, values: list[tuple[str, str, str]], title, subtitle=None,
               dashed: set[str] = frozenset()):
    """values: (measure, display name, colour). Series after the first are context lines."""
    objs = axis_objs(show_legend=len(values) > 1)
    objs["dataPoint"] = [{"properties": {"fill": color(col)}, "selector": {"metadata": proj(m(meas))["queryRef"]}}
                         for meas, _, col in values]
    objs["lineStyles"] = [{"properties": {"strokeWidth": lit(2), "showMarker": lit(False)}}] + [
        {"properties": {"lineStyle": lit("dashed"), "strokeWidth": lit(2)},
         "selector": {"metadata": proj(m(meas))["queryRef"]}} for meas, _, _ in values if meas in dashed]
    page.add(vid, x, y, w, h, {
        "visualType": "lineChart",
        "query": {"queryState": {"Category": {"projections": [proj(cat)]},
                                 "Y": {"projections": [proj(m(v), d) for v, d, _ in values]}},
                  "sortDefinition": {"sort": [{"field": cat, "direction": "Ascending"}], "isDefaultSort": True}},
        "objects": objs, "visualContainerObjects": container(title, subtitle)})


def bar_chart(page, vid, x, y, w, h, cat, value, title, subtitle=None, fill=BLUE, horizontal=True,
              sort_desc=True, labels=True, top_n: int | None = None, stacked: list[tuple[str, str, str]] | None = None):
    vt = ("barChart" if stacked else "clusteredBarChart") if horizontal else \
        ("columnChart" if stacked else "clusteredColumnChart")
    ys = [proj(m(meas), d) for meas, d, _ in stacked] if stacked else [proj(m(value))]
    objs = axis_objs(show_legend=bool(stacked))
    if stacked:
        objs["dataPoint"] = [{"properties": {"fill": color(col)}, "selector": {"metadata": proj(m(meas))["queryRef"]}}
                             for meas, _, col in stacked]
    else:
        objs["dataPoint"] = [{"properties": {"fill": color(fill)}}]
    objs["labels"] = [{"properties": {"show": lit(labels), "color": color(INK), "fontSize": lit(9)}}]
    sort_field = cat if not sort_desc else (m(value) if not stacked else m(stacked[0][0]))
    q = {"queryState": {"Category": {"projections": [proj(cat)]}, "Y": {"projections": ys}},
         "sortDefinition": {"sort": [{"field": sort_field, "direction": "Descending" if sort_desc else "Ascending"}],
                            "isDefaultSort": False}}
    v = {"visualType": vt, "query": q, "objects": objs, "visualContainerObjects": container(title, subtitle)}
    page.add(vid, x, y, w, h, v)


def table(page, vid, x, y, w, h, cols: list[dict], title, subtitle=None, sort_field=None, totals=True):
    q = {"queryState": {"Values": {"projections": [proj(f) for f in cols]}}}
    if sort_field:
        q["sortDefinition"] = {"sort": [{"field": sort_field, "direction": "Descending"}], "isDefaultSort": False}
    page.add(vid, x, y, w, h, {
        "visualType": "tableEx", "query": q,
        "objects": {"columnHeaders": [{"properties": {"fontColor": color(INK), "backColor": color("#F4F5F7"),
                                                      "fontSize": lit(9), "bold": lit(True)}}],
                    "values": [{"properties": {"fontColor": color(INK), "fontSize": lit(9),
                                               "backColorPrimary": color(CARD), "backColorSecondary": color("#FAFAFB")}}],
                    "grid": [{"properties": {"gridHorizontal": lit(True), "gridHorizontalColor": color("#ECEEF1"),
                                             "rowPadding": lit(3)}}],
                    "total": [{"properties": {"totals": lit(totals)}}]},
        "visualContainerObjects": container(title, subtitle)})


def build_pages() -> list[Page]:
    W = 1280
    # ------------------------------------------------------------ Overview
    p1 = Page("overview", "Overview")
    header(p1, "Supply-Chain KPI Dashboard",
           "Olist marketplace, Brazil · orders placed Jan 2017 – Aug 2018 (complete months) · R$ = Brazilian real")
    slicer(p1, "slicerYear", 960, 18, 140, 52, c("Date", "Year"), "Year")
    slicer(p1, "slicerRegion", 1112, 18, 144, 52, c("Region", "Macro Region"), "Customer region")
    cards = [("Net Sales", "Net sales", "Net Sales"),
             ("Orders", "Orders", "Orders"),
             ("OTD %", "On-time delivery", "OTD"),
             ("Avg Lead Time (days)", "Avg lead time, days", "Lead Time"),
             ("Inventory Turns (TTM)", "Inventory turns, TTM", "Turns"),
             ("Avg Review Score", "Avg review (1-5)", "Review")]
    cw, gap = 194, 16
    for i, (v, lab, lm) in enumerate(cards):
        kpi_card(p1, f"card{i + 1}", 24 + i * (cw + gap), 78, cw, 136, v, lab, lm)
    line_chart(p1, "salesTrend", 24, 226, 812, 238, c("Date", "Month Label"),
               [("Net Sales", "Net sales", BLUE), ("Net Sales PY", "Same month last year", GREY)],
               "Net sales by month", "Dashed grey line: same month a year earlier", dashed={"Net Sales PY"})
    bar_chart(p1, "otdRegion", 852, 226, 404, 238, c("Region", "Macro Region"), "OTD %",
              "On-time delivery by customer region", "Share of delivered orders on or before promise date")
    line_chart(p1, "otdTrend", 24, 474, 600, 222, c("Date", "Month Label"),
               [("OTD %", "OTD %", BLUE), ("OTD Target", "Target (93%)", GREY)],
               "On-time delivery by order month", None, dashed={"OTD Target"})
    table(p1, "catTable", 640, 474, 616, 222,
          [c("Category", "Category"), m("Net Sales"), m("Net Sales YTD YoY %"),
           m("Gross Margin %"), m("Inventory Turns (TTM)")],
          "Top categories", None, sort_field=m("Net Sales"))

    # ------------------------------------------------------------ Delivery
    p2 = Page("delivery", "Delivery & Lead Time")
    header(p2, "Delivery performance & lead time",
           "Where orders arrive late, and which leg of the journey takes the time")
    slicer(p2, "slicerYear", 960, 18, 140, 52, c("Date", "Year"), "Year")
    slicer(p2, "slicerRegion", 1112, 18, 144, 52, c("Region", "Macro Region"), "Customer region")
    cards2 = [("Delivered Orders", "Delivered orders", None),
              ("OTD %", "On-time delivery", "OTD YoY"),
              ("Avg Lead Time (days)", "Avg lead time, days", "Lead Time"),
              ("P90 Lead Time (days)", "P90 lead time, days", None),
              ("Avg Days Late", "Avg days late, late orders", None),
              ("Avg Buffer vs Promise (days)", "Days early vs promise", "Buffer")]
    for i, (v, lab, lm) in enumerate(cards2):
        kpi_card(p2, f"card{i + 1}", 24 + i * (cw + gap), 78, cw, 136, v, lab, lm)
    bar_chart(p2, "legs", 24, 226, 812, 238, c("Date", "Month Label"), None,
              "Lead time split: handling vs transit, by order month", "Average days per order",
              horizontal=False, sort_desc=False, labels=False,
              stacked=[("Avg Handling (days)", "Handling (to carrier)", BLUE),
                       ("Avg Transit (days)", "Transit (to customer)", ORANGE)])
    bar_chart(p2, "leadState", 852, 226, 404, 470, c("Region", "State Code"), "Avg Lead Time (days)",
              "Average lead time by customer state", "Days from purchase to delivery")
    table(p2, "stateTable", 24, 474, 812, 222,
          [c("Region", "State"), c("Region", "Macro Region"), m("Delivered Orders"), m("OTD %"),
           m("Avg Lead Time (days)"), m("P90 Lead Time (days)"), m("Freight % of Sales")],
          "Delivery scorecard by state", None, sort_field=m("Delivered Orders"))

    # ------------------------------------------------------------ Inventory
    p3 = Page("inventory", "Inventory")
    header(p3, "Inventory turns",
           "Cost and stock levels are SIMULATED from real sales (Olist has no inventory data) – see README")
    slicer(p3, "slicerYear", 960, 18, 140, 52, c("Date", "Year"), "Year")
    slicer(p3, "slicerCat", 1112, 18, 144, 52, c("Category", "Category"), "Category")
    cards3 = [("Inventory Turns (TTM)", "Inventory turns, TTM", None),
              ("Days of Inventory (TTM)", "Days of inventory", None),
              ("Closing Stock Value", "Closing stock value", None),
              ("COGS", "COGS (estimated)", None),
              ("Gross Margin %", "Gross margin (estimated)", None),
              ("Net Sales YTD", "Net sales YTD", "Sales YTD")]
    for i, (v, lab, lm) in enumerate(cards3):
        kpi_card(p3, f"card{i + 1}", 24 + i * (cw + gap), 78, cw, 136, v, lab, lm)
    line_chart(p3, "turnsTrend", 24, 226, 812, 238, c("Date", "Month Label"),
               [("Inventory Turns (TTM)", "Inventory turns (TTM)", BLUE)],
               "Inventory turns, trailing 12 months", "Annualised while fewer than 12 month-ends are available")
    bar_chart(p3, "doiCat", 852, 226, 404, 470, c("Category", "Category"), "Days of Inventory (TTM)",
              "Days of inventory by category", "Highest first: slowest-moving stock")
    table(p3, "invTable", 24, 474, 812, 222,
          [c("Category", "Category"), m("COGS"), m("Avg Inventory Value"), m("Inventory Turns (TTM)"),
           m("Days of Inventory (TTM)")],
          "Inventory by category", None, sort_field=m("COGS"))
    # ------------------------------------------------------------ Data Health
    p4 = Page("datahealth", "Data Health")
    header(p4, "Data health",
           "Great Expectations checks on the warehouse, run daily by data-quality-monitor · "
           "pick dw_seeded to see the seeded-defect test")
    slicer(p4, "slicerTarget", 1112, 18, 144, 52, c("DQ Runs", "Target Schema"), "Target schema", selected="dw")
    cards4 = [("Last Run", "Last run", "DQ Run"),
              ("Checks Run (Latest)", "Checks run", None),
              ("Failed Checks (Latest)", "Failed checks", "DQ Critical"),
              ("Pass Rate (Latest)", "Pass rate", None),
              ("Errored Checks (Latest)", "Errored checks", None),
              ("Seeded Issues Caught", "Seeded defects caught", "DQ Seeded")]
    for i, (v, lab, lm) in enumerate(cards4):
        kpi_card(p4, f"card{i + 1}", 24 + i * (cw + gap), 78, cw, 136, v, lab, lm)
    bar_chart(p4, "failCat", 24, 226, 560, 238, c("DQ Results", "Category"), "Failed Checks (Latest)",
              "Failed checks by category", "Latest run of the selected target", fill=RED)
    bar_chart(p4, "failRun", 600, 226, 656, 238, c("DQ Runs", "Run Label"), "Failed Checks (Run)",
              "Failed checks per run", "Run history of the selected target", horizontal=False, sort_desc=False,
              fill=RED)
    table(p4, "checkTable", 24, 474, 800, 222,
          [c("DQ Results", "Check ID"), c("DQ Results", "Category"), m("Check Status (Latest)"),
           m("Flagged (Latest)"), c("DQ Results", "Description")],
          "Checks, latest run", "Most rows flagged first", sort_field=m("Flagged (Latest)"), totals=False)
    table(p4, "seededTable", 840, 474, 416, 222,
          [c("DQ Seeded Issues", "Issue ID"), c("DQ Seeded Issues", "Result"),
           c("DQ Seeded Issues", "Rows Affected"), c("DQ Seeded Issues", "Seeded Defect")],
          "Seeded-defect test", "Injected into dw_seeded; caught = every expected check failed", totals=False)
    return [p1, p2, p3, p4]


def build_report(base_theme: Path) -> None:
    rp = PBI / f"{NAME}.Report"
    d = rp / "definition"
    if d.exists():
        shutil.rmtree(d)
    write_json(rp / "definition.pbir", {
        "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    write_json(d / "version.json", {
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    ver = {"visual": "2.13.0", "report": "3.3.0", "page": "2.1.0"}
    write_json(d / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": base_theme.stem, "reportVersionAtImport": ver, "type": "SharedResources"},
            "customTheme": {"name": "SupplyChainTheme.json", "reportVersionAtImport": ver,
                            "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": base_theme.stem, "path": f"BaseThemes/{base_theme.name}", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SupplyChainTheme.json", "path": "SupplyChainTheme.json", "type": "CustomTheme"}]}],
        "filterConfig": {"filters": [{
            "name": "reportingWindow", "displayName": "Reporting window (complete months)",
            "field": c("Date", "In Reporting Window"), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": "Date", "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}},
                                                       "Property": "In Reporting Window"}}],
                           "Values": [[{"Literal": {"Value": "1L"}}]]}}}]},
            "isLockedInViewMode": True, "howCreated": "User"}]},
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    sr = rp / "StaticResources"
    (sr / "SharedResources" / "BaseThemes").mkdir(parents=True, exist_ok=True)
    shutil.copy(base_theme, sr / "SharedResources" / "BaseThemes" / base_theme.name)
    write_json(sr / "RegisteredResources" / "SupplyChainTheme.json", {
        "name": "SupplyChainTheme",
        "dataColors": [BLUE, ORANGE, AQUA, "#EDA100", "#E87BA4", GREEN, "#6250D6", RED],
        "foreground": INK, "foregroundNeutralSecondary": MUTED, "background": CARD,
        "backgroundLight": SURFACE, "tableAccent": BLUE,
        "good": GREEN, "neutral": "#EDA100", "bad": RED,
        "textClasses": {"title": {"fontFace": "Segoe UI Semibold", "color": INK, "fontSize": 11},
                        "label": {"fontFace": "Segoe UI", "color": MUTED, "fontSize": 9},
                        "callout": {"fontFace": "Segoe UI Semibold", "color": INK, "fontSize": 24}},
        "visualStyles": {"page": {"*": {"background": [{"color": {"solid": {"color": SURFACE}}, "transparency": 0}],
                                        "outspace": [{"color": {"solid": {"color": SURFACE}}}]}}},
    })
    pages = build_pages()
    write_json(d / "pages" / "pages.json", {
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for p in pages:
        pd_ = d / "pages" / p.name
        write_json(pd_ / "page.json", {
            "$schema": f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json",
            "name": p.name, "displayName": p.display, "displayOption": "FitToPage",
            "height": 720, "width": 1280})
        for v in p.visuals:
            write_json(pd_ / "visuals" / v["name"] / "visual.json", v)


def build_pbip() -> None:
    write_json(PBI / f"{NAME}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    write(PBI / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")


def export_measures() -> None:
    """dax/measures.md: every measure with its DAX, for reading on GitHub."""
    L = ["# DAX measures", "", f"{len(MEASURES)} measures in the `{MEASURE_TABLE}` table, grouped by display folder.",
         "The source of truth is "
         f"[`{MEASURE_TABLE}.tmdl`](../powerbi/{NAME}.SemanticModel/definition/tables/{MEASURE_TABLE.replace(' ', '%20')}.tmdl).", ""]
    folder = None
    for f, name, fmt, desc, dax in MEASURES:
        if f != folder:
            L += [f"## {f}", ""]
            folder = f
        L += [f"### {name}", "", desc, "", "```dax", f"{name} =", dax, "```", ""]
    write(ROOT / "dax" / "measures.md", "\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-theme", type=Path, required=True,
                    help="BaseThemes/CY26SU11.json from the Power BI Desktop install")
    a = ap.parse_args()
    build_model()
    build_report(a.base_theme)
    build_pbip()
    export_measures()
    print(f"wrote {PBI} ({len(MEASURES)} measures)")
