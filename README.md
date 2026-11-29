# Supply-Chain KPI Dashboard — Power BI, DAX, Power Query, SQL, Python

A Power BI report on the [Olist Brazilian e-commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(~99k orders, 2016–2018). Python cleans the raw CSVs into a star schema, PostgreSQL holds it,
and Power BI reads it through Power Query. The report tracks on-time delivery, lead time,
year-over-year growth and inventory turns. It is saved as a **PBIP** project, so the
semantic model (TMDL) and the report (PBIR JSON) are plain text files in Git.

![Overview page](docs/screenshots/01-overview.jpg)

| | |
|---|---|
| ![Delivery page](docs/screenshots/02-delivery.jpg) | ![Inventory page](docs/screenshots/03-inventory.jpg) |

Screenshots are from Power BI Desktop (2.160, Nov 2026) with the model refreshed from the local
PostgreSQL warehouse. Number formatting (decimal comma) follows the Windows locale of the
machine they were taken on.

## Headline numbers (Jan 2017 – Aug 2018)

| KPI | Value | Notes |
|---|---|---|
| Orders | 98,666 in the fact table (112,650 order lines) | from 99,441 raw orders |
| Net sales | R$ 13.4M | Jan–Aug 2018 is **+138%** on Jan–Aug 2017 |
| On-time delivery | **93.2%** overall · 94.4% in 2017 → 92.3% in 2018 | delivered by the promised date |
| Lead time, purchase → customer | **12.5 days** average · 10.2 median · 23.1 P90 | handling ≈ 3 d, transit ≈ 9 d |
| Worst region | Northeast: 85.6% OTD, 19.5-day lead time (2018) | Southeast: 93.1%, 10.4 days |
| Customer impact | late orders score **2.14 points lower** (1–5 review scale) | |
| Inventory turns (TTM to Aug 2018) | **5.78** (63 days of stock) | *simulated stock data*, see below |

Every number above is computed twice, by the DAX measures and by plain SQL
([`sql/03_kpi_reference.sql`](sql/03_kpi_reference.sql)), and the two agree (see
[`dax/checks.dax`](dax/checks.dax)).

## Pipeline

```
Kaggle zip ──► python/download.py ──► data/raw/*.csv
                                          │
                     python/clean.py  ◄───┘   clean + build star schema (pandas)
                                          │
                     data/clean/*.csv ────┤
                                          ▼
                     python/load.py   ──► PostgreSQL  schema dw  (sql/01, sql/02)
                                          │
                     Power Query (M)  ◄───┘   PostgreSQL.Database(PgServer, PgDatabase)
                                          │
                     TMDL model + 69 DAX measures ──► PBIR report (4 pages)
```

### Cleaning (`python/clean.py`)

* De-duplicates orders and order items; drops zero-price lines.
* Nulls 166 carrier hand-off timestamps that fall *before* the purchase (data-entry errors)
  rather than dropping the orders, so sales still count while lead-time KPIs ignore them.
* Maps Olist's per-order `customer_id` to the real person (`customer_unique_id`): 96,096 customers.
* Translates 74 product categories to English (two are missing from Olist's own lookup file;
  610 products without a category become `uncategorized`).
* Fills missing or zero product weights and sizes with the category median.
* Removes geolocation points outside Brazil's bounding box before computing state centroids.
* Writes a log of every fix to `data/clean/_clean_log.json`.

### Star schema (PostgreSQL, schema `dw`)

![Data model](docs/data-model.svg)

| Table | Grain | Rows |
|---|---|---|
| `fact_orders` | one order line (one unit) | 112,650 |
| `fact_shipments` | one order: purchase, carrier hand-off, delivery, promise date | 98,666 |
| `fact_inventory_snapshot` | category × month end (**simulated**) | 1,332 |
| `dim_date` | day, 2016-01-01 → 2020-12-31 | 1,827 |
| `dim_customer` / `dim_seller` / `dim_product` | one row each | 96,096 / 3,095 / 32,951 |
| `dim_category` | product category | 74 |
| `dim_region` | Brazilian state, with macro-region and centroid | 27 |

Foreign keys and indexes are declared in [`sql/01_create_schema.sql`](sql/01_create_schema.sql)
and [`sql/02_indexes.sql`](sql/02_indexes.sql). `dim_product → dim_category` is the one snowflake
link, so the inventory fact (which is per category) and the order fact (per product) can share
the category filter.

In Power BI, `Shipments[Delivered Date Key] → Date` is an inactive second relationship, used
by `OTD % by Delivery Date` through `USERELATIONSHIP`.

### What is simulated, and why

Olist publishes prices, but not unit costs or stock levels, and inventory turns need both.
So, with a fixed seed (42):

* each category gets a cost ratio between 55% and 72% of price → `est_unit_cost`, `COGS`;
* each category gets a target stock cover of 25–110 days. Month-end stock value =
  trailing-3-month daily COGS × days of cover × lognormal noise (σ = 0.15).

Everything on the **Inventory** page and the gross-margin figures rests on these assumptions.
The page says so in its subtitle. Sales, delivery and lead-time figures are all real Olist data.

## DAX measures

44 KPI measures in display folders (Sales, Growth, Delivery, Lead Time, Inventory), 12 Data Health
measures, plus 13 small
text measures that write the comparison line under each card. All of them, with descriptions, are in
[`dax/measures.md`](dax/measures.md). The main ones:

```dax
OTD % = DIVIDE ( [On-Time Orders], [Delivered Orders] )

Net Sales YTD YoY % =
VAR _py = [Net Sales YTD PY]
RETURN IF ( NOT ISBLANK ( _py ), DIVIDE ( [Net Sales YTD] - _py, _py ) )

Avg Lead Time (days) = AVERAGE ( Shipments[Lead Time Days] )

Inventory Turns (TTM) =
VAR _end      = CALCULATE ( MAX ( 'Date'[Date] ), 'Inventory Snapshot' )
VAR _window   = DATESINPERIOD ( 'Date'[Date], _end, -12, MONTH )
VAR _firstKey = CALCULATE ( MIN ( 'Inventory Snapshot'[Snapshot Date Key] ), REMOVEFILTERS ( 'Date' ) )
VAR _firstSnap = DATE ( INT ( _firstKey / 10000 ), MOD ( INT ( _firstKey / 100 ), 100 ), 1 )
VAR _months   = CALCULATE ( DISTINCTCOUNT ( 'Inventory Snapshot'[Snapshot Date Key] ), _window )
VAR _cogs     = CALCULATE ( [COGS], _window, 'Date'[Date] >= _firstSnap )
VAR _inv      = CALCULATE ( [Avg Inventory Value], _window )
RETURN IF ( _months > 0, DIVIDE ( _cogs, _inv ) * DIVIDE ( 12, _months ) )
```

Two details worth knowing:

* **Reporting window.** Olist's first months (Sep–Dec 2016) and last ones (Sep–Oct 2018) hold only a
  few hundred orders. A report-level filter keeps `Date[In Reporting Window] = 1`
  (Jan 2017 – Aug 2018). Time-intelligence functions remove filters from a marked date table, so the
  prior-year and YTD measures re-apply the window themselves. Without that, picking 2017 would
  compare it with the four near-empty months of 2016 and show +13,557%.
* **TTM turns.** The first version took the first snapshot date from the current filter context,
  so every month looked like its own first month and turns fell month after month. It now reads
  that date with `REMOVEFILTERS ( 'Date' )`.

## Data Health page

The fourth page reports on the warehouse itself. A separate project,
[data-quality-monitor](https://github.com/Otheneus/data-quality-monitor), runs 99 Great Expectations
checks on this star schema every day (nulls, duplicates, orphan keys, ranges, cross-table rules,
source-vs-warehouse reconciliation, row-count drift) and writes the results to schema `dq` in the
same PostgreSQL database. The page reads three tables from there: `DQ Runs`, `DQ Results` and
`DQ Seeded Issues`.

![Data Health page](docs/screenshots/04-data-health.jpg)

Pick `dw_seeded` in the slicer to see the seeded-defect test: a copy of the warehouse with 12
injected errors, all 12 caught.

## Design

**Figma file: [Supply-Chain KPI Dashboard](https://www.figma.com/design/tFgYW8StLMRQKFC5WeZCyC/Supply-Chain-KPI-Dashboard)**

The layout was planned first as low-fidelity wireframes, one per page, on a 1280 × 720 grid with
6 KPI cards across the top, a trend chart and a ranking chart in the middle, and a detail table
at the bottom. The Figma file has five frames, all editable layers with text in Inter:

| Frame | What |
|---|---|
| 00 Style guide | colours, type scale, layout grid, KPI-card anatomy |
| 01 Overview · 02 Delivery & Lead Time · 03 Inventory · 04 Data Health | one wireframe per report page |

![Style guide](design/style-guide.svg)

| Overview | Delivery | Inventory | Data Health |
|---|---|---|---|
| ![](design/wireframe-01-overview.svg) | ![](design/wireframe-02-delivery.svg) | ![](design/wireframe-03-inventory.svg) | ![](design/wireframe-04-datahealth.svg) |

The same boards are kept as SVGs in [`design/`](design), drawn by
[`scripts/draw_docs.py`](scripts/draw_docs.py) from the same layout grid the PBIR report uses, so the
design and the report do not drift apart. The colours follow a colour-blind-checked palette:
blue `#2A78D6` for the main series, orange `#EB6834` for the second, grey for comparisons, red only for
failed data-quality checks. They are set in the report theme
([`SupplyChainTheme.json`](powerbi/SupplyChainKPI.Report/StaticResources/RegisteredResources/SupplyChainTheme.json)).

## PBIP and Git

```
powerbi/
  SupplyChainKPI.pbip                         open this in Power BI Desktop
  SupplyChainKPI.SemanticModel/definition/
    model.tmdl, relationships.tmdl, expressions.tmdl (PgServer / PgDatabase parameters)
    tables/*.tmdl                             one file per table; measures in "KPI Measures.tmdl"
  SupplyChainKPI.Report/definition/
    report.json                               theme, report-level filter
    pages/<page>/visuals/<visual>/visual.json one file per visual
```

Because the model and the report are text, a change to a measure or a visual shows up as a small
diff in a pull request. Each piece of this project was built on its own branch and merged by PR.
The local data cache (`.pbi/cache.abf`) and user settings are git-ignored.

[`scripts/scaffold_pbip.py`](scripts/scaffold_pbip.py) wrote the first version of the TMDL and PBIR
files from one Python definition of tables, measures and visuals. The project was then opened,
refreshed and saved in Power BI Desktop, so the files in `powerbi/` are the ones Desktop wrote.
[`scripts/tom.ps1`](scripts/tom.ps1) connects to the Analysis Services engine that Desktop runs (the
same way DAX Studio does), to list errors, trigger a refresh and run DAX queries from the command line.

## Run it

Requirements: Python 3.11+, PostgreSQL 14+ (any install; the portable EDB binaries are fine),
and Power BI Desktop.

```bash
pip install -r requirements.txt
python python/download.py              # ~45 MB zip from Kaggle into data/raw
python python/clean.py                 # data/clean/*.csv + _clean_log.json
createdb supplychain
python python/load.py --dsn "host=localhost dbname=supplychain user=postgres"
psql -d supplychain -f sql/03_kpi_reference.sql   # reference KPIs in SQL
```

Then open `powerbi/SupplyChainKPI.pbip`, set the `PgServer` / `PgDatabase` parameters if your
database is not `localhost` / `supplychain` (Transform data → Edit parameters), and refresh.

## Repository layout

| Path | What |
|---|---|
| `python/` | download, clean, load |
| `sql/` | schema DDL, indexes, reference KPI queries |
| `powerbi/` | PBIP project: TMDL semantic model + PBIR report |
| `dax/` | all measures as Markdown, DAX check queries |
| `design/` | page wireframes (SVG, Figma-importable) |
| `docs/` | screenshots, data-model diagram |
| `scripts/` | PBIP scaffolder, diagram drawer, engine helper |

Data: Olist, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The raw and
cleaned CSVs are not committed; `python/download.py` fetches them.
