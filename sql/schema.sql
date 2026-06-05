DROP TABLE IF EXISTS production_plan;
DROP TABLE IF EXISTS demands;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS capacity;
DROP TABLE IF EXISTS products;

CREATE TABLE products (
    product_id     VARCHAR(20)   PRIMARY KEY,
    product_name   VARCHAR(100)  NOT NULL,
    unit_cost      NUMERIC(10,2) NOT NULL CHECK (unit_cost >= 0),
    hours_per_unit NUMERIC(5,2)  NOT NULL CHECK (hours_per_unit > 0)
);

CREATE TABLE inventory (
    product_id       VARCHAR(20) PRIMARY KEY REFERENCES products(product_id),
    quantity_on_hand INTEGER     NOT NULL CHECK (quantity_on_hand >= 0)
);

CREATE TABLE capacity (
    work_date       DATE          PRIMARY KEY,
    available_hours NUMERIC(5,2)  NOT NULL CHECK (available_hours >= 0)
);

CREATE TABLE demands (
    demand_id  VARCHAR(20) PRIMARY KEY,
    product_id VARCHAR(20) NOT NULL REFERENCES products(product_id),
    quantity   INTEGER     NOT NULL CHECK (quantity > 0),
    due_date   DATE        NOT NULL
);

CREATE TABLE production_plan (
    plan_id    SERIAL      PRIMARY KEY,
    demand_id  VARCHAR(20) NOT NULL REFERENCES demands(demand_id),
    product_id VARCHAR(20) NOT NULL REFERENCES products(product_id),
    work_date  DATE        REFERENCES capacity(work_date),
    quantity   INTEGER     NOT NULL CHECK (quantity > 0),
    hours_used NUMERIC(6,2) NOT NULL CHECK (hours_used >= 0),
    source     VARCHAR(10) NOT NULL CHECK (source IN ('stock', 'production'))
);

CREATE INDEX idx_demands_due_date ON demands(due_date);
CREATE INDEX idx_demands_product  ON demands(product_id);
CREATE INDEX idx_plan_demand      ON production_plan(demand_id);
CREATE INDEX idx_plan_date        ON production_plan(work_date);
