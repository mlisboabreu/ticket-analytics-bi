-- Three layers: raw (as received, all text) -> staging (cleaned, typed) -> mart (views for analysis).
DROP SCHEMA IF EXISTS mart CASCADE;
DROP SCHEMA IF EXISTS staging CASCADE;
DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;
CREATE SCHEMA staging;
CREATE SCHEMA mart;

-- RAW: exactly what the export contains, nothing trusted yet.
CREATE TABLE raw.tickets (
  ticket_id         TEXT,
  order_id          TEXT,
  reason            TEXT,
  priority          TEXT,
  channel           TEXT,
  created_at        TEXT,
  first_response_at TEXT,
  resolved_at       TEXT,
  reopened_count    TEXT,
  status            TEXT
);

-- STAGING: cleaned and typed, with keys and constraints.
CREATE TABLE staging.branches (
  branch_id INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,
  state     CHAR(2) NOT NULL
);

CREATE TABLE staging.products (
  product_id INTEGER PRIMARY KEY,
  name       TEXT NOT NULL,
  category   TEXT NOT NULL
);

CREATE TABLE staging.orders (
  order_id   INTEGER PRIMARY KEY,
  branch_id  INTEGER NOT NULL REFERENCES staging.branches(branch_id),
  product_id INTEGER NOT NULL REFERENCES staging.products(product_id),
  order_date DATE NOT NULL,
  amount     NUMERIC(12,2) NOT NULL CHECK (amount > 0)
);

-- SLA targets per priority, in hours.
CREATE TABLE staging.sla_targets (
  priority                TEXT PRIMARY KEY CHECK (priority IN ('high','medium','low')),
  first_response_target_h NUMERIC NOT NULL,
  resolution_target_h     NUMERIC NOT NULL
);
INSERT INTO staging.sla_targets VALUES ('high', 1, 24), ('medium', 4, 72), ('low', 8, 120);

CREATE TABLE staging.tickets (
  ticket_id         INTEGER PRIMARY KEY,
  order_id          INTEGER NOT NULL REFERENCES staging.orders(order_id),
  reason            TEXT NOT NULL,
  priority          TEXT NOT NULL REFERENCES staging.sla_targets(priority),
  channel           TEXT NOT NULL CHECK (channel IN ('phone','email','whatsapp','chat')),
  created_at        TIMESTAMP NOT NULL,
  first_response_at TIMESTAMP,
  resolved_at       TIMESTAMP,
  reopened_count    INTEGER NOT NULL DEFAULT 0 CHECK (reopened_count >= 0),
  status            TEXT NOT NULL CHECK (status IN ('open','resolved')),
  quality_flags     TEXT NOT NULL DEFAULT '',
  CHECK (first_response_at IS NULL OR first_response_at >= created_at),
  CHECK (resolved_at IS NULL OR resolved_at >= created_at)
);
