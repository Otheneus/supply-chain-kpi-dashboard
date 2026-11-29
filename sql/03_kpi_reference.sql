-- Reference KPI queries. These compute the same numbers as the DAX measures,
-- so the Power BI model can be checked against the warehouse.
SET search_path = dw;

-- 1. On-time delivery % by year (delivered orders only)
SELECT d.year,
       count(*)                                   AS delivered_orders,
       round(100.0 * avg(s.is_on_time), 2)        AS otd_pct,
       round(avg(s.lead_time_days), 2)            AS avg_lead_time_days,
       round(avg(s.days_late) FILTER (WHERE s.days_late > 0), 2) AS avg_days_late_when_late
FROM fact_shipments s
JOIN dim_date d ON d.date_key = s.order_date_key
WHERE s.is_delivered = 1
GROUP BY d.year
ORDER BY d.year;

-- 2. Net sales and year-over-year growth, Jan-Aug (the months both 2017 and 2018 cover)
WITH y AS (
    SELECT d.year, sum(f.unit_price * f.quantity) AS net_sales, count(DISTINCT f.order_id) AS orders
    FROM fact_orders f
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE f.is_cancelled = 0 AND d.month <= 8
    GROUP BY d.year
)
SELECT year, round(net_sales, 2) AS net_sales, orders,
       round(100.0 * (net_sales / lag(net_sales) OVER (ORDER BY year) - 1), 2) AS yoy_pct
FROM y ORDER BY year;

-- 3. Monthly net sales with YoY (same month last year)
WITH m AS (
    SELECT d.year, d.month, sum(f.unit_price * f.quantity) AS net_sales
    FROM fact_orders f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE f.is_cancelled = 0
    GROUP BY d.year, d.month
)
SELECT cur.year, cur.month, round(cur.net_sales, 2) AS net_sales,
       round(100.0 * (cur.net_sales / prev.net_sales - 1), 2) AS yoy_pct
FROM m cur LEFT JOIN m prev ON prev.year = cur.year - 1 AND prev.month = cur.month
ORDER BY cur.year, cur.month;

-- 4. Inventory turns, 12 months to Aug 2018 = COGS / average month-end stock value
WITH cogs AS (
    SELECT sum(f.est_unit_cost * f.quantity) AS cogs
    FROM fact_orders f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE f.is_cancelled = 0 AND d.date BETWEEN '2017-09-01' AND '2018-08-31'
), inv AS (
    SELECT avg(total) AS avg_stock
    FROM (SELECT i.snapshot_date_key, sum(i.closing_stock_value) AS total
          FROM fact_inventory_snapshot i JOIN dim_date d ON d.date_key = i.snapshot_date_key
          WHERE d.date BETWEEN '2017-09-01' AND '2018-08-31'
          GROUP BY i.snapshot_date_key) t
)
SELECT round(cogs, 2) AS cogs_12m, round(avg_stock, 2) AS avg_stock_value,
       round(cogs / avg_stock, 2) AS inventory_turns, round(365 * avg_stock / cogs, 1) AS days_inventory
FROM cogs, inv;

-- 5. OTD % and lead time by customer macro-region (2018)
SELECT r.macro_region, count(*) AS delivered,
       round(100.0 * avg(s.is_on_time), 2) AS otd_pct,
       round(avg(s.lead_time_days), 2)     AS avg_lead_time_days,
       round(avg(s.freight / nullif(s.goods_value, 0)) * 100, 2) AS freight_pct_of_goods
FROM fact_shipments s
JOIN dim_region r ON r.region_key = s.region_key
JOIN dim_date d   ON d.date_key = s.order_date_key
WHERE s.is_delivered = 1 AND d.year = 2018
GROUP BY r.macro_region
ORDER BY otd_pct;

-- 6. Row-count / referential sanity checks (all should return 0)
SELECT 'orders without shipment' AS check, count(*) FROM (
    SELECT DISTINCT order_id FROM fact_orders EXCEPT SELECT order_id FROM fact_shipments) x
UNION ALL
SELECT 'delivered without lead time', count(*) FROM fact_shipments WHERE is_delivered = 1 AND lead_time_days IS NULL
UNION ALL
SELECT 'negative lead time', count(*) FROM fact_shipments WHERE lead_time_days < 0;
