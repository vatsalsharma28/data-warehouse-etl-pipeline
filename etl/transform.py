"""Data transformation module for cleaning and enriching datasets."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger("etl_pipeline.transform")


@dataclass
class TransformationResult:
    """Container for transformed datasets and metadata."""

    customers: pd.DataFrame = field(default_factory=pd.DataFrame)
    products: pd.DataFrame = field(default_factory=pd.DataFrame)
    sales: pd.DataFrame = field(default_factory=pd.DataFrame)
    dim_date: pd.DataFrame = field(default_factory=pd.DataFrame)
    stats: dict[str, Any] = field(default_factory=dict)


class DataTransformer:
    """Clean, validate, and enrich extracted data for warehouse loading."""

    CUSTOMER_SCHEMA = {
        "customer_id": "int64",
        "first_name": "object",
        "last_name": "object",
        "email": "object",
        "city": "object",
        "state": "object",
        "signup_date": "datetime64[ns]",
    }

    PRODUCT_SCHEMA = {
        "product_id": "int64",
        "product_name": "object",
        "category": "object",
        "price": "float64",
        "cost": "float64",
        "supplier": "object",
    }

    SALES_SCHEMA = {
        "sale_id": "int64",
        "customer_id": "int64",
        "product_id": "int64",
        "quantity": "int64",
        "unit_price": "float64",
        "transaction_date": "datetime64[ns]",
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.etl_config = config.get("etl", {})
        self.processed_dir = Path(config["paths"]["processed_data_dir"])
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def transform(
        self,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        sales: pd.DataFrame,
    ) -> TransformationResult:
        """
        Apply full transformation pipeline to extracted datasets.

        Args:
            customers: Raw customer DataFrame.
            products: Raw product DataFrame.
            sales: Raw sales DataFrame.

        Returns:
            TransformationResult with cleaned and enriched data.
        """
        result = TransformationResult()
        logger.info("Starting data transformation")

        result.customers = self._transform_customers(customers)
        result.products = self._transform_products(products)
        result.sales = self._transform_sales(sales, result.products)

        result.dim_date = self._create_date_dimension(result.sales)
        result.sales = self._add_date_keys(result.sales, result.dim_date)

        self._save_processed(result)
        result.stats = self._build_stats(result)
        logger.info("Transformation complete: %s", result.stats)
        return result

    def _transform_customers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate customer data."""
        if df.empty:
            return df

        original_count = len(df)
        df = df.copy()
        df = self._remove_duplicates(df, subset=["customer_id"])
        df = self._handle_missing_values(df, numeric_cols=[], categorical_cols=["city", "state"])
        df["email"] = df["email"].str.lower().str.strip()
        df["city"] = df["city"].str.title().str.strip()
        df["state"] = df["state"].str.upper().str.strip()
        df["full_name"] = df["first_name"].str.strip() + " " + df["last_name"].str.strip()
        df = self._validate_schema(df, self.CUSTOMER_SCHEMA)

        logger.info("Customers: %d -> %d rows after cleaning", original_count, len(df))
        return df

    def _transform_products(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate product data."""
        if df.empty:
            return df

        original_count = len(df)
        df = df.copy()
        df = self._remove_duplicates(df, subset=["product_id"])
        df = self._handle_missing_values(df, numeric_cols=["price", "cost"], categorical_cols=["category"])
        df["product_name"] = df["product_name"].str.strip()
        df["category"] = df["category"].str.title().str.strip()
        df["margin"] = df["price"] - df["cost"]
        df["margin_pct"] = np.where(df["price"] > 0, (df["margin"] / df["price"]) * 100, 0.0)
        df = self._validate_schema(df, self.PRODUCT_SCHEMA)

        logger.info("Products: %d -> %d rows after cleaning", original_count, len(df))
        return df

    def _transform_sales(self, df: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
        """Clean, validate, and enrich sales data."""
        if df.empty:
            return df

        original_count = len(df)
        df = df.copy()
        df = self._remove_duplicates(df, subset=["sale_id"])
        df = self._handle_missing_values(df, numeric_cols=["quantity", "unit_price"], categorical_cols=[])
        df["quantity"] = df["quantity"].clip(lower=1)
        df["unit_price"] = df["unit_price"].clip(lower=0)

        if not products.empty:
            price_map = products.set_index("product_id")["price"]
            df["unit_price"] = df.apply(
                lambda row: row["unit_price"] if row["unit_price"] > 0 else price_map.get(row["product_id"], 0),
                axis=1,
            )

        df["revenue"] = df["quantity"] * df["unit_price"]
        df["transaction_date"] = pd.to_datetime(df["transaction_date"])
        df = self._validate_schema(df, {**self.SALES_SCHEMA, "revenue": "float64"})

        logger.info("Sales: %d -> %d rows after cleaning", original_count, len(df))
        return df

    def _create_date_dimension(self, sales: pd.DataFrame) -> pd.DataFrame:
        """Build date dimension table from sales transaction dates."""
        if sales.empty:
            return pd.DataFrame(
                columns=[
                    "date_key",
                    "full_date",
                    "year",
                    "quarter",
                    "month",
                    "month_name",
                    "day",
                    "day_of_week",
                    "day_name",
                    "is_weekend",
                ]
            )

        dates = pd.to_datetime(sales["transaction_date"].dt.date.unique())
        dim_date = pd.DataFrame({"full_date": dates})
        dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
        dim_date["year"] = dim_date["full_date"].dt.year
        dim_date["quarter"] = dim_date["full_date"].dt.quarter
        dim_date["month"] = dim_date["full_date"].dt.month
        dim_date["month_name"] = dim_date["full_date"].dt.month_name()
        dim_date["day"] = dim_date["full_date"].dt.day
        dim_date["day_of_week"] = dim_date["full_date"].dt.dayofweek
        dim_date["day_name"] = dim_date["full_date"].dt.day_name()
        dim_date["is_weekend"] = dim_date["day_of_week"].isin([5, 6]).astype(int)
        dim_date = dim_date.sort_values("date_key").reset_index(drop=True)

        logger.info("Created date dimension with %d records", len(dim_date))
        return dim_date

    def _add_date_keys(self, sales: pd.DataFrame, dim_date: pd.DataFrame) -> pd.DataFrame:
        """Join date_key onto sales fact table."""
        if sales.empty or dim_date.empty:
            return sales

        sales = sales.copy()
        sales["date_key"] = sales["transaction_date"].dt.strftime("%Y%m%d").astype(int)
        return sales

    def _remove_duplicates(self, df: pd.DataFrame, subset: list[str]) -> pd.DataFrame:
        """Remove duplicate rows if deduplication is enabled."""
        if not self.etl_config.get("deduplicate", True):
            return df
        before = len(df)
        df = df.drop_duplicates(subset=subset, keep="last")
        removed = before - len(df)
        if removed > 0:
            logger.info("Removed %d duplicate rows on %s", removed, subset)
        return df

    def _handle_missing_values(
        self,
        df: pd.DataFrame,
        numeric_cols: list[str],
        categorical_cols: list[str],
    ) -> pd.DataFrame:
        """Fill missing values using configured defaults."""
        fill_numeric = self.etl_config.get("fill_missing_numeric", 0)
        fill_categorical = self.etl_config.get("fill_missing_categorical", "Unknown")

        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].fillna(fill_numeric)

        for col in categorical_cols:
            if col in df.columns:
                df[col] = df[col].fillna(fill_categorical)

        return df

    def _validate_schema(self, df: pd.DataFrame, schema: dict[str, str]) -> pd.DataFrame:
        """Validate and coerce DataFrame columns to expected types."""
        for col, dtype in schema.items():
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
            try:
                if "datetime" in dtype:
                    df[col] = pd.to_datetime(df[col])
                else:
                    df[col] = df[col].astype(dtype)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Schema validation failed for column '{col}': {exc}") from exc
        return df

    def _save_processed(self, result: TransformationResult) -> None:
        """Persist transformed datasets to processed directory."""
        result.customers.to_csv(self.processed_dir / "customers.csv", index=False)
        result.products.to_csv(self.processed_dir / "products.csv", index=False)
        result.sales.to_csv(self.processed_dir / "sales.csv", index=False)
        result.dim_date.to_csv(self.processed_dir / "dim_date.csv", index=False)
        logger.info("Saved processed data to %s", self.processed_dir)

    def _build_stats(self, result: TransformationResult) -> dict[str, Any]:
        """Build transformation summary statistics."""
        return {
            "customers_rows": len(result.customers),
            "products_rows": len(result.products),
            "sales_rows": len(result.sales),
            "dim_date_rows": len(result.dim_date),
            "total_revenue": float(result.sales["revenue"].sum()) if not result.sales.empty else 0.0,
        }
