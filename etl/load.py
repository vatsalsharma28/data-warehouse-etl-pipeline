"""Data loading module for warehouse persistence."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from utils.config_loader import get_database_url

logger = logging.getLogger("etl_pipeline.load")


@dataclass
class LoadResult:
    """Container for load operation results."""

    rows_loaded: dict[str, int] = field(default_factory=dict)
    mode: str = "full"
    success: bool = True
    errors: list[str] = field(default_factory=list)


class DataLoader:
    """Load transformed data into the data warehouse."""

    TABLE_MAP = {
        "dim_customer": "customers",
        "dim_product": "products",
        "dim_date": "dim_date",
        "fact_sales": "sales",
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.warehouse_dir = Path(config["paths"]["warehouse_dir"])
        self.warehouse_dir.mkdir(parents=True, exist_ok=True)
        self.db_url = get_database_url(config)
        self.engine: Engine = create_engine(self.db_url)
        self.etl_config = config.get("etl", {})

    def initialize_schema(self) -> None:
        """Create database schema and tables from SQL scripts."""
        logger.info("Initializing warehouse schema")
        schema_sql = self._read_sql_file("create_schema.sql")
        tables_sql = self._read_sql_file("create_tables.sql")

        with self.engine.begin() as conn:
            for statement in self._split_sql_statements(schema_sql + "\n" + tables_sql):
                if statement.strip():
                    conn.execute(text(statement))

        logger.info("Warehouse schema initialized successfully")

    def load(
        self,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        sales: pd.DataFrame,
        dim_date: pd.DataFrame,
        incremental: bool | None = None,
    ) -> LoadResult:
        """
        Load transformed data into warehouse tables.

        Args:
            customers: Transformed customer dimension data.
            products: Transformed product dimension data.
            sales: Transformed sales fact data.
            dim_date: Date dimension data.
            incremental: Override incremental load setting.

        Returns:
            LoadResult with row counts and status.
        """
        result = LoadResult()
        use_incremental = (
            incremental
            if incremental is not None
            else self.etl_config.get("enable_incremental_load", True)
        )
        result.mode = "incremental" if use_incremental else "full"

        datasets = {
            "dim_customer": self._prepare_customer_dim(customers),
            "dim_product": self._prepare_product_dim(products),
            "dim_date": self._prepare_date_dim(dim_date),
            "fact_sales": self._prepare_fact_sales(sales),
        }

        try:
            if use_incremental:
                result.rows_loaded = self._incremental_load(datasets)
            else:
                result.rows_loaded = self._full_load(datasets)

            logger.info("Load complete (%s mode): %s", result.mode, result.rows_loaded)
        except Exception as exc:
            result.success = False
            result.errors.append(str(exc))
            logger.error("Load failed: %s", exc)

        return result

    def _full_load(self, datasets: dict[str, pd.DataFrame]) -> dict[str, int]:
        """Replace all warehouse tables with fresh data."""
        rows_loaded: dict[str, int] = {}

        load_order = ["dim_customer", "dim_product", "dim_date", "fact_sales"]
        for table_name in load_order:
            df = datasets[table_name]
            df.to_sql(table_name, self.engine, if_exists="replace", index=False)
            rows_loaded[table_name] = len(df)
            logger.info("Full load: %d rows -> %s", len(df), table_name)

        return rows_loaded

    def _incremental_load(self, datasets: dict[str, pd.DataFrame]) -> dict[str, int]:
        """Upsert dimension tables and append new fact records."""
        rows_loaded: dict[str, int] = {}

        for dim_table in ["dim_customer", "dim_product", "dim_date"]:
            df = datasets[dim_table]
            if df.empty:
                rows_loaded[dim_table] = 0
                continue
            rows_loaded[dim_table] = self._upsert_dimension(dim_table, df)

        fact_df = datasets["fact_sales"]
        if fact_df.empty:
            rows_loaded["fact_sales"] = 0
        else:
            rows_loaded["fact_sales"] = self._incremental_fact_load(fact_df)

        return rows_loaded

    def _upsert_dimension(self, table_name: pd.DataFrame | str, df: pd.DataFrame) -> int:
        """Insert or update dimension records."""
        table = str(table_name)
        key_col = {
            "dim_customer": "customer_id",
            "dim_product": "product_id",
            "dim_date": "date_key",
        }[table]

        existing = pd.read_sql(f"SELECT {key_col} FROM {table}", self.engine)
        if existing.empty:
            df.to_sql(table, self.engine, if_exists="append", index=False)
            return len(df)

        new_records = df[~df[key_col].isin(existing[key_col])]
        if not new_records.empty:
            new_records.to_sql(table, self.engine, if_exists="append", index=False)

        updated = len(df) - len(new_records)
        logger.info(
            "Incremental %s: %d new, %d existing",
            table,
            len(new_records),
            updated,
        )
        return len(new_records)

    def _incremental_fact_load(self, df: pd.DataFrame) -> int:
        """Append only new sales records based on sale_id."""
        existing = pd.read_sql("SELECT sale_id FROM fact_sales", self.engine)
        if existing.empty:
            df.to_sql("fact_sales", self.engine, if_exists="append", index=False)
            return len(df)

        new_records = df[~df["sale_id"].isin(existing["sale_id"])]
        if not new_records.empty:
            new_records.to_sql("fact_sales", self.engine, if_exists="append", index=False)

        logger.info("Incremental fact_sales: %d new records", len(new_records))
        return len(new_records)

    def _prepare_customer_dim(self, df: pd.DataFrame) -> pd.DataFrame:
        """Select columns for dim_customer table."""
        if df.empty:
            return pd.DataFrame(
                columns=["customer_id", "first_name", "last_name", "email", "city", "state", "signup_date", "full_name"]
            )
        cols = ["customer_id", "first_name", "last_name", "email", "city", "state", "signup_date", "full_name"]
        return df[cols].copy()

    def _prepare_product_dim(self, df: pd.DataFrame) -> pd.DataFrame:
        """Select columns for dim_product table."""
        if df.empty:
            return pd.DataFrame(
                columns=["product_id", "product_name", "category", "price", "cost", "supplier", "margin", "margin_pct"]
            )
        cols = ["product_id", "product_name", "category", "price", "cost", "supplier", "margin", "margin_pct"]
        return df[cols].copy()

    def _prepare_date_dim(self, df: pd.DataFrame) -> pd.DataFrame:
        """Select columns for dim_date table."""
        if df.empty:
            return pd.DataFrame(
                columns=[
                    "date_key", "full_date", "year", "quarter", "month",
                    "month_name", "day", "day_of_week", "day_name", "is_weekend",
                ]
            )
        return df.copy()

    def _prepare_fact_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """Select columns for fact_sales table."""
        if df.empty:
            return pd.DataFrame(
                columns=["sale_id", "customer_id", "product_id", "quantity", "revenue", "date_key"]
            )
        cols = ["sale_id", "customer_id", "product_id", "quantity", "revenue", "date_key"]
        return df[cols].copy()

    def _read_sql_file(self, filename: str) -> str:
        """Read SQL script from warehouse directory."""
        filepath = self.warehouse_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"SQL file not found: {filepath}")
        return filepath.read_text(encoding="utf-8")

    def _split_sql_statements(self, sql: str) -> list[str]:
        """Split SQL file into individual executable statements."""
        statements: list[str] = []
        current: list[str] = []

        for line in sql.splitlines():
            stripped = line.strip()
            if stripped.startswith("--") or not stripped:
                continue
            current.append(line)
            if stripped.endswith(";"):
                statements.append("\n".join(current))
                current = []

        if current:
            statements.append("\n".join(current))

        return statements

    def execute_analytics_query(self, query_name: str) -> pd.DataFrame:
        """Execute a named analytics query from analytics_queries.sql."""
        sql_content = self._read_sql_file("analytics_queries.sql")
        queries = self._parse_named_queries(sql_content)

        if query_name not in queries:
            raise ValueError(f"Unknown query: {query_name}. Available: {list(queries.keys())}")

        return pd.read_sql(queries[query_name], self.engine)

    def _parse_named_queries(self, sql_content: str) -> dict[str, str]:
        """Parse SQL file with -- QUERY: name headers into a dictionary."""
        queries: dict[str, str] = {}
        current_name: str | None = None
        current_lines: list[str] = []

        for line in sql_content.splitlines():
            if line.strip().startswith("-- QUERY:"):
                if current_name and current_lines:
                    queries[current_name] = "\n".join(current_lines).strip()
                current_name = line.split(":", 1)[1].strip()
                current_lines = []
            elif current_name is not None:
                if not line.strip().startswith("--"):
                    current_lines.append(line)

        if current_name and current_lines:
            queries[current_name] = "\n".join(current_lines).strip()

        return queries

    def get_connection(self) -> sqlite3.Connection:
        """Return raw SQLite connection for testing."""
        db_path = self.config["database"]["sqlite_path"]
        return sqlite3.connect(db_path)
