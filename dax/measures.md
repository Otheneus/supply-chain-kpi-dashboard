# DAX measures

69 measures in the `KPI Measures` table, grouped by display folder.
The source of truth is [`KPI Measures.tmdl`](../powerbi/SupplyChainKPI.SemanticModel/definition/tables/KPI%20Measures.tmdl).

## Sales

### Net Sales

Item revenue (price x quantity) on orders that were not cancelled.

```dax
Net Sales =
CALCULATE (
    SUMX ( 'Order Lines', 'Order Lines'[Unit Price] * 'Order Lines'[Quantity] ),
    'Order Lines'[Is Cancelled] = 0
)
```

### Freight Revenue

Freight charged to customers on non-cancelled orders.

```dax
Freight Revenue =
CALCULATE ( SUM ( 'Order Lines'[Freight] ), 'Order Lines'[Is Cancelled] = 0 )
```

### Orders

Distinct non-cancelled orders.

```dax
Orders =
CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Order ID] ), 'Order Lines'[Is Cancelled] = 0 )
```

### Units

Units sold on non-cancelled orders.

```dax
Units =
CALCULATE ( SUM ( 'Order Lines'[Quantity] ), 'Order Lines'[Is Cancelled] = 0 )
```

### Avg Order Value

Net sales per order.

```dax
Avg Order Value =
DIVIDE ( [Net Sales], [Orders] )
```

### Customers

Distinct customers with a non-cancelled order.

```dax
Customers =
CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Customer Key] ), 'Order Lines'[Is Cancelled] = 0 )
```

### Cancellation Rate

Share of orders cancelled or unavailable.

```dax
Cancellation Rate =
DIVIDE (
    CALCULATE ( DISTINCTCOUNT ( 'Order Lines'[Order ID] ), 'Order Lines'[Is Cancelled] = 1 ),
    DISTINCTCOUNT ( 'Order Lines'[Order ID] )
)
```

### Freight % of Sales

Freight as a share of item revenue.

```dax
Freight % of Sales =
DIVIDE ( [Freight Revenue], [Net Sales] )
```

## Growth

### Net Sales PY

Net sales in the same period last year.

```dax
Net Sales PY =
CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### Net Sales YoY %

Year-over-year growth in net sales. Blank when there is no prior-year value to compare.

```dax
Net Sales YoY % =
VAR _cy = [Net Sales]
VAR _py = [Net Sales PY]
RETURN
    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( _cy ), DIVIDE ( _cy - _py, _py ) )
```

### Orders PY

Orders in the same period last year.

```dax
Orders PY =
CALCULATE ( [Orders], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### Orders YoY %

Year-over-year growth in orders.

```dax
Orders YoY % =
VAR _cy = [Orders]
VAR _py = [Orders PY]
RETURN
    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( _cy ), DIVIDE ( _cy - _py, _py ) )
```

### Orders YTD YoY %

YTD orders versus prior-year YTD.

```dax
Orders YTD YoY % =
VAR _cy = CALCULATE ( [Orders], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
VAR _py = CALCULATE ( CALCULATE ( [Orders], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 ), SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( _cy - _py, _py ) )
```

### Net Sales YTD

Year-to-date net sales.

```dax
Net Sales YTD =
CALCULATE ( [Net Sales], DATESYTD ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### Net Sales YTD PY

Prior-year YTD net sales, to the same day.

```dax
Net Sales YTD PY =
CALCULATE ( [Net Sales YTD], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### Net Sales YTD YoY %

YTD net sales versus prior-year YTD.

```dax
Net Sales YTD YoY % =
VAR _py = [Net Sales YTD PY]
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( [Net Sales YTD] - _py, _py ) )
```

## Delivery

### Delivered Orders

Orders with a recorded customer delivery.

```dax
Delivered Orders =
CALCULATE ( COUNTROWS ( Shipments ), Shipments[Is Delivered] = 1 )
```

### On-Time Orders

Delivered orders that arrived by the promised (estimated) date.

```dax
On-Time Orders =
CALCULATE ( COUNTROWS ( Shipments ), Shipments[Is On Time] = 1 )
```

### Late Orders

Delivered orders that arrived after the promised date.

```dax
Late Orders =
[Delivered Orders] - [On-Time Orders]
```

### OTD %

On-time delivery: share of delivered orders that arrived by the promised date.

```dax
OTD % =
DIVIDE ( [On-Time Orders], [Delivered Orders] )
```

### OTD Target

Service-level target for on-time delivery.

```dax
OTD Target =
0.93
```

### OTD vs Target (pp)

OTD % minus target, in percentage points.

```dax
OTD vs Target (pp) =
IF ( NOT ISBLANK ( [OTD %] ), ( [OTD %] - [OTD Target] ) * 100 )
```

### OTD % PY

On-time delivery in the same period last year.

```dax
OTD % PY =
CALCULATE ( [OTD %], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### OTD % YoY (pp)

Change in OTD % versus last year, in percentage points.

```dax
OTD % YoY (pp) =
VAR _py = [OTD % PY]
RETURN
    IF ( NOT ISBLANK ( _py ) && NOT ISBLANK ( [OTD %] ), ( [OTD %] - _py ) * 100 )
```

### OTD % by Delivery Date

OTD % with orders dated by the day they were delivered instead of the day they were placed.

```dax
OTD % by Delivery Date =
CALCULATE (
    [OTD %],
    USERELATIONSHIP ( Shipments[Delivered Date Key], 'Date'[Date Key] )
)
```

### Avg Days Late

Average days past the promised date, for late orders only.

```dax
Avg Days Late =
CALCULATE ( AVERAGE ( Shipments[Days Late] ), Shipments[Is On Time] = 0 )
```

### Avg Review Score

Average customer review score (1-5).

```dax
Avg Review Score =
AVERAGE ( Shipments[Review Score] )
```

### Review Score Gap Late vs On-Time

Review score of late orders minus that of on-time orders.

```dax
Review Score Gap Late vs On-Time =
CALCULATE ( [Avg Review Score], Shipments[Is On Time] = 0 )
    - CALCULATE ( [Avg Review Score], Shipments[Is On Time] = 1 )
```

## Lead Time

### Avg Lead Time (days)

Average days from purchase to customer delivery.

```dax
Avg Lead Time (days) =
AVERAGE ( Shipments[Lead Time Days] )
```

### Median Lead Time (days)

Median days from purchase to delivery.

```dax
Median Lead Time (days) =
MEDIAN ( Shipments[Lead Time Days] )
```

### P90 Lead Time (days)

90th percentile of lead time - the slow tail.

```dax
P90 Lead Time (days) =
PERCENTILE.INC ( Shipments[Lead Time Days], 0.9 )
```

### Avg Lead Time PY

Average lead time in the same period last year.

```dax
Avg Lead Time PY =
CALCULATE ( [Avg Lead Time (days)], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

### Lead Time YoY (days)

Change in average lead time versus last year.

```dax
Lead Time YoY (days) =
VAR _py = [Avg Lead Time PY]
RETURN
    IF ( NOT ISBLANK ( _py ), [Avg Lead Time (days)] - _py )
```

### Avg Handling (days)

Purchase to hand-off to the carrier.

```dax
Avg Handling (days) =
AVERAGE ( Shipments[Handling Days] )
```

### Avg Transit (days)

Carrier hand-off to customer delivery.

```dax
Avg Transit (days) =
AVERAGE ( Shipments[Transit Days] )
```

### Avg Promised (days)

Purchase to the delivery date promised at checkout.

```dax
Avg Promised (days) =
AVERAGE ( Shipments[Promised Days] )
```

### Avg Buffer vs Promise (days)

How many days early orders arrive versus the promise, on average (negative = late).

```dax
Avg Buffer vs Promise (days) =
CALCULATE (
    AVERAGEX ( Shipments, Shipments[Promised Days] - Shipments[Lead Time Days] ),
    Shipments[Is Delivered] = 1
)
```

## Inventory

### COGS

Estimated cost of goods sold (simulated unit cost x quantity).

```dax
COGS =
CALCULATE (
    SUMX ( 'Order Lines', 'Order Lines'[Est Unit Cost] * 'Order Lines'[Quantity] ),
    'Order Lines'[Is Cancelled] = 0
)
```

### Gross Margin %

1 - COGS / net sales (simulated cost).

```dax
Gross Margin % =
DIVIDE ( [Net Sales] - [COGS], [Net Sales] )
```

### Closing Stock Value

Stock value at the last month end in the period (semi-additive).

```dax
Closing Stock Value =
VAR _last =
    CALCULATE ( MAX ( 'Inventory Snapshot'[Snapshot Date Key] ) )
RETURN
    CALCULATE (
        SUM ( 'Inventory Snapshot'[Closing Stock Value] ),
        'Date'[Date Key] = _last
    )
```

### Avg Inventory Value

Average of month-end stock values in the period.

```dax
Avg Inventory Value =
AVERAGEX (
    VALUES ( 'Inventory Snapshot'[Snapshot Date Key] ),
    CALCULATE ( SUM ( 'Inventory Snapshot'[Closing Stock Value] ) )
)
```

### Inventory Turns (TTM)

Trailing-twelve-month COGS / average month-end stock value, ending at the last snapshot in context. Annualised when fewer than 12 snapshots exist.

```dax
Inventory Turns (TTM) =
VAR _end =
    CALCULATE ( MAX ( 'Date'[Date] ), 'Inventory Snapshot' )
VAR _window =
    DATESINPERIOD ( 'Date'[Date], _end, -12, MONTH )
VAR _firstKey =
    CALCULATE ( MIN ( 'Inventory Snapshot'[Snapshot Date Key] ), REMOVEFILTERS ( 'Date' ) )
VAR _firstSnap =
    DATE ( INT ( _firstKey / 10000 ), MOD ( INT ( _firstKey / 100 ), 100 ), 1 )
VAR _months =
    CALCULATE ( DISTINCTCOUNT ( 'Inventory Snapshot'[Snapshot Date Key] ), _window )
VAR _cogs =
    CALCULATE ( [COGS], _window, 'Date'[Date] >= _firstSnap )
VAR _inv =
    CALCULATE ( [Avg Inventory Value], _window )
RETURN
    IF ( _months > 0, DIVIDE ( _cogs, _inv ) * DIVIDE ( 12, _months ) )
```

### Days of Inventory (TTM)

365 / inventory turns: days of stock on hand.

```dax
Days of Inventory (TTM) =
DIVIDE ( 365, [Inventory Turns (TTM)] )
```

### Inventory Turns PY

Inventory turns one year earlier.

```dax
Inventory Turns PY =
CALCULATE ( [Inventory Turns (TTM)], SAMEPERIODLASTYEAR ( 'Date'[Date] ), 'Date'[In Reporting Window] = 1 )
```

## Data Health

### Latest Run ID

Most recent run for the selected target schema.

```dax
Latest Run ID =
CALCULATE ( MAX ( 'DQ Runs'[Run ID] ), ALLSELECTED ( 'DQ Runs' ) )
```

### Last Run

When the latest run finished (text, so it reads the same in every locale).

```dax
Last Run =
VAR _r = [Latest Run ID]
RETURN
    FORMAT ( CALCULATE ( MAX ( 'DQ Runs'[Finished At] ), REMOVEFILTERS ( 'DQ Runs' ), 'DQ Runs'[Run ID] = _r ), "d mmm" )
```

### Checks Run (Latest)

Checks executed in the latest run (skipped ones excluded).

```dax
Checks Run (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, 'DQ Results'[Status] <> "skipped" ) + 0
```

### Failed Checks (Latest)

Checks that failed in the latest run.

```dax
Failed Checks (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, 'DQ Results'[Status] = "failed" ) + 0
```

### Errored Checks (Latest)

Checks that could not run in the latest run.

```dax
Errored Checks (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, 'DQ Results'[Status] = "error" ) + 0
```

### Critical Failures (Latest)

Failed checks with critical severity, latest run.

```dax
Critical Failures (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Run ID] = _r, 'DQ Results'[Status] = "failed", 'DQ Results'[Severity] = "critical" ) + 0
```

### Pass Rate (Latest)

Share of executed checks that passed in the latest run.

```dax
Pass Rate (Latest) =
DIVIDE ( [Checks Run (Latest)] - [Failed Checks (Latest)] - [Errored Checks (Latest)], [Checks Run (Latest)] )
```

### Check Status (Latest)

Status of each check in the latest run.

```dax
Check Status (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( SELECTEDVALUE ( 'DQ Results'[Status] ), 'DQ Results'[Run ID] = _r )
```

### Flagged (Latest)

Offending rows in the latest run (for count and sum checks: the absolute difference).

```dax
Flagged (Latest) =
VAR _r = [Latest Run ID]
RETURN
    CALCULATE ( SUM ( 'DQ Results'[Unexpected Count] ), 'DQ Results'[Run ID] = _r )
```

### Failed Checks (Run)

Failed checks per run, for the run history.

```dax
Failed Checks (Run) =
CALCULATE ( COUNTROWS ( 'DQ Results' ), 'DQ Results'[Status] = "failed" ) + 0
```

### Seeded Issues

Defects injected into dw_seeded.

```dax
Seeded Issues =
COUNTROWS ( 'DQ Seeded Issues' )
```

### Seeded Issues Caught

Seeded defects for which every expected check failed.

```dax
Seeded Issues Caught =
CALCULATE ( COUNTROWS ( 'DQ Seeded Issues' ), 'DQ Seeded Issues'[Result] = "Caught" ) + 0
```

## Card Labels

### Label DQ Run

Card label: latest run id and trigger.

```dax
Label DQ Run =
VAR _r = [Latest Run ID]
RETURN
    FORMAT ( CALCULATE ( MAX ( 'DQ Runs'[Finished At] ), REMOVEFILTERS ( 'DQ Runs' ), 'DQ Runs'[Run ID] = _r ), "hh:nn" ) & " · run #" & _r & " · " & CALCULATE ( SELECTEDVALUE ( 'DQ Runs'[Triggered By] ), REMOVEFILTERS ( 'DQ Runs' ), 'DQ Runs'[Run ID] = _r )
```

### Label DQ Seeded

Card label: seeded defects total.

```dax
Label DQ Seeded =
"of " & [Seeded Issues] & " seeded defects"
```

### Label Net Sales

Card label text: Net Sales YTD YoY %, formatted.

```dax
Label Net Sales =
VAR _v = [Net Sales YTD YoY %]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0%;-0%" ) & " YTD vs LY" )
```

### Label Orders

Card label text: Orders YTD YoY %, formatted.

```dax
Label Orders =
VAR _v = [Orders YTD YoY %]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0%;-0%" ) & " YTD vs LY" )
```

### Label OTD

Card label text: OTD vs Target (pp), formatted.

```dax
Label OTD =
VAR _v = [OTD vs Target (pp)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0.0;-0.0" ) & " pp vs 93% target" )
```

### Label OTD YoY

Card label text: OTD % YoY (pp), formatted.

```dax
Label OTD YoY =
VAR _v = [OTD % YoY (pp)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0.0;-0.0" ) & " pp vs LY" )
```

### Label Lead Time

Card label text: Median Lead Time (days), formatted.

```dax
Label Lead Time =
VAR _v = [Median Lead Time (days)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "0.0" ) & " days median" )
```

### Label Turns

Card label text: Days of Inventory (TTM), formatted.

```dax
Label Turns =
VAR _v = [Days of Inventory (TTM)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "0" ) & " days of stock" )
```

### Label Review

Card label text: Review Score Gap Late vs On-Time, formatted.

```dax
Label Review =
VAR _v = [Review Score Gap Late vs On-Time]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0.00;-0.00" ) & " late vs on-time" )
```

### Label Buffer

Card label text: Avg Promised (days), formatted.

```dax
Label Buffer =
VAR _v = [Avg Promised (days)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "0.0" ) & " days promised" )
```

### Label Sales YTD

Card label text: Net Sales YTD YoY %, formatted.

```dax
Label Sales YTD =
VAR _v = [Net Sales YTD YoY %]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "+0%;-0%" ) & " vs LY YTD" )
```

### Label DQ Critical

Card label text: Critical Failures (Latest), formatted.

```dax
Label DQ Critical =
VAR _v = [Critical Failures (Latest)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "0" ) & " critical" )
```

### Label DQ Errors

Card label text: Errored Checks (Latest), formatted.

```dax
Label DQ Errors =
VAR _v = [Errored Checks (Latest)]
RETURN
    IF ( ISBLANK ( _v ), " ", FORMAT ( _v, "0" ) & " could not run" )
```
