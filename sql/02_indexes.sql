-- Foreign-key indexes for the fact tables (Postgres does not create them).
SET search_path = dw;

CREATE INDEX ix_fo_date     ON fact_orders (order_date_key);
CREATE INDEX ix_fo_product  ON fact_orders (product_key);
CREATE INDEX ix_fo_customer ON fact_orders (customer_key);
CREATE INDEX ix_fo_region   ON fact_orders (region_key);
CREATE INDEX ix_fo_seller   ON fact_orders (seller_key);

CREATE INDEX ix_fs_date      ON fact_shipments (order_date_key);
CREATE INDEX ix_fs_delivered ON fact_shipments (delivered_date_key);
CREATE INDEX ix_fs_region    ON fact_shipments (region_key);
CREATE INDEX ix_fs_seller    ON fact_shipments (seller_key);

CREATE INDEX ix_fi_category ON fact_inventory_snapshot (category_key);

ANALYZE;
