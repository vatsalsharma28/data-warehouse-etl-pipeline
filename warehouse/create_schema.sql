-- Data Warehouse Schema Definition
-- Star Schema for Sales Analytics

-- Enable foreign key constraints (SQLite)
PRAGMA foreign_keys = ON;

-- Schema metadata table for tracking ETL runs
CREATE TABLE IF NOT EXISTS etl_metadata (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    pipeline_version TEXT NOT NULL,
    run_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    load_mode TEXT NOT NULL,
    rows_extracted INTEGER DEFAULT 0,
    rows_loaded INTEGER DEFAULT 0,
    status TEXT NOT NULL,
    error_message TEXT
);

-- Index definitions for query performance
-- (Applied after table creation in create_tables.sql)
