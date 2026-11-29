-- Star schema for the supply-chain KPI dashboard (PostgreSQL 14+).
-- Grain:
--   fact_orders             one row per order line (one unit of one product)
--   fact_shipments          one row per order (one carrier hand-off, one delivery)
--   fact_inventory_snapshot one row per product category per month end (SIMULATED, see README)

DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path = dw;

-- ---------------------------------------------------------------- dimensions
CREATE TABLE dim_date (
    date_key       integer PRIMARY KEY,          -- yyyymmdd
    date           date     NOT NULL UNIQUE,
    year           smallint NOT NULL,
    quarter        smallint NOT NULL,
    quarter_label  char(2)  NOT NULL,
    month          smallint NOT NULL,
    month_name     char(3)  NOT NULL,
    year_month     char(7)  NOT NULL,
    iso_week       smallint NOT NULL,
    day_of_week    smallint NOT NULL,            -- 1 = Monday
    day_name       char(3)  NOT NULL,
    is_weekend     smallint NOT NULL,
    month_start    date     NOT NULL,
    month_key      integer  NOT NULL,           -- yyyymm
    month_label    char(8)  NOT NULL,           -- 'Jan 2017'
    in_reporting_window smallint NOT NULL       -- 1 for Jan 2017 - Aug 2018 (complete months)
);

CREATE TABLE dim_region (
    region_key    integer PRIMARY KEY,
    state_code    char(2)     NOT NULL UNIQUE,
    state_name    varchar(40) NOT NULL,
    macro_region  varchar(20) NOT NULL,
    latitude      numeric(8,4),
    longitude     numeric(8,4)
);

CREATE TABLE dim_customer (
    customer_key        integer PRIMARY KEY,
    customer_unique_id  char(32)    NOT NULL UNIQUE,
    city                varchar(60) NOT NULL,
    state_code          char(2)     NOT NULL,
    zip_prefix          char(5)     NOT NULL,
    region_key          integer     NOT NULL REFERENCES dim_region,
    first_order_date    date        NOT NULL
);

CREATE TABLE dim_seller (
    seller_key           integer PRIMARY KEY,
    seller_id            char(32)    NOT NULL UNIQUE,
    zip_prefix           char(5)     NOT NULL,
    city                 varchar(60) NOT NULL,
    state_code           char(2)     NOT NULL,
    seller_macro_region  varchar(20) NOT NULL
);

CREATE TABLE dim_category (
    category_key       integer PRIMARY KEY,
    category_en        varchar(60) NOT NULL UNIQUE,
    category_name      varchar(60) NOT NULL,
    category_pt        varchar(60),
    cost_ratio         numeric(4,3) NOT NULL,    -- SIMULATED unit cost / price
    target_days_cover  smallint     NOT NULL     -- SIMULATED stock policy
);

CREATE TABLE dim_product (
    product_key   integer PRIMARY KEY,
    product_id    char(32)    NOT NULL UNIQUE,
    category_key  integer     NOT NULL REFERENCES dim_category,
    weight_g      integer     NOT NULL,
    volume_cm3    integer     NOT NULL,
    photos_qty    smallint    NOT NULL,
    size_band     varchar(20) NOT NULL
);

-- --------------------------------------------------------------------- facts
CREATE TABLE fact_orders (
    order_line_key           integer PRIMARY KEY,
    order_id                 char(32)      NOT NULL,
    line_number              smallint      NOT NULL,
    order_date_key           integer       NOT NULL REFERENCES dim_date,
    shipping_limit_date_key  integer       NOT NULL REFERENCES dim_date,
    customer_key             integer       NOT NULL REFERENCES dim_customer,
    region_key               integer       NOT NULL REFERENCES dim_region,
    product_key              integer       NOT NULL REFERENCES dim_product,
    seller_key               integer       NOT NULL REFERENCES dim_seller,
    order_status             varchar(12)   NOT NULL,
    is_cancelled             smallint      NOT NULL,
    quantity                 smallint      NOT NULL,
    unit_price               numeric(10,2) NOT NULL,
    freight                  numeric(10,2) NOT NULL,
    est_unit_cost            numeric(10,2) NOT NULL,   -- SIMULATED via dim_category.cost_ratio
    UNIQUE (order_id, line_number)
);

CREATE TABLE fact_shipments (
    shipment_key        integer PRIMARY KEY,
    order_id            char(32)      NOT NULL UNIQUE,
    order_date_key      integer       NOT NULL REFERENCES dim_date,
    shipped_date_key    integer                REFERENCES dim_date,
    delivered_date_key  integer                REFERENCES dim_date,
    promised_date_key   integer       NOT NULL REFERENCES dim_date,
    customer_key        integer       NOT NULL REFERENCES dim_customer,
    region_key          integer       NOT NULL REFERENCES dim_region,
    seller_key          integer       NOT NULL REFERENCES dim_seller,  -- first seller on the order
    order_status        varchar(12)   NOT NULL,
    line_count          smallint      NOT NULL,
    seller_count        smallint      NOT NULL,
    is_multi_seller     smallint      NOT NULL,
    goods_value         numeric(10,2) NOT NULL,
    freight             numeric(10,2) NOT NULL,
    approval_hours      numeric(8,2),
    handling_days       numeric(8,2),          -- purchase -> carrier
    transit_days        numeric(8,2),          -- carrier  -> customer
    lead_time_days      numeric(8,2),          -- purchase -> customer
    promised_days       numeric(8,2) NOT NULL, -- purchase -> estimated delivery
    is_delivered        smallint     NOT NULL,
    is_on_time          smallint,              -- NULL when not delivered
    days_late           numeric(6,1),
    review_score        numeric(3,2)
);

CREATE TABLE fact_inventory_snapshot (
    snapshot_key         integer PRIMARY KEY,
    snapshot_date_key    integer       NOT NULL REFERENCES dim_date,
    category_key         integer       NOT NULL REFERENCES dim_category,
    closing_stock_value  numeric(12,2) NOT NULL,           -- SIMULATED
    UNIQUE (snapshot_date_key, category_key)
);
