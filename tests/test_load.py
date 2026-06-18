"""Unit tests for the data loading module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from etl.load import DataLoader, LoadResult


@pytest.fixture
def config(tmp_path: Path) -> dict:
    """Create test configuration with SQLite database."""
    warehouse_dir = tmp_path / "warehouse"
    warehouse_dir.mkdir()

    project_root = Path(__file__).resolve().parent.parent
    for sql_file in ["create_schema.sql", "create_tables.sql", "analytics_queries.sql"]:
        src = project_root / "warehouse" / sql_file
        if src.exists():
            (warehouse_dir / sql_file).write_text(src.read_text(encoding="utf-8"))

    return {
        "paths": {
            "raw_data_dir": str(tmp_path / "raw"),
            "processed_data_dir": str(tmp_path / "processed"),
            "warehouse_dir": str(warehouse_dir),
        },
        "database": {
            "engine": "sqlite",
            "sqlite_path": str(warehouse_dir / "test.db"),
        },
        "etl": {"enable_incremental_load": True},
        "logging": {"level": "WARNING"},
    }


@pytest.fixture
def sample_data() -> dict[str, pd.DataFrame]:
    """Sample transformed data for loading."""
    customers = pd.DataFrame({
        "customer_id": [1, 2],
        "first_name": ["Alice", "Bob"],
        "last_name": ["Smith", "Jones"],
        "email": ["alice@test.com", "bob@test.com"],
        "city": ["New York", "Los Angeles"],
        "state": ["NY", "CA"],
        "signup_date": pd.to_datetime(["2023-01-15", "2023-02-20"]),
        "full_name": ["Alice Smith", "Bob Jones"],
    })

    products = pd.DataFrame({
        "product_id": [1, 2],
        "product_name": ["Widget A", "Widget B"],
        "category": ["Electronics", "Clothing"],
        "price": [29.99, 49.99],
        "cost": [15.00, 25.00],
        "supplier": ["SupplierX", "SupplierY"],
        "margin": [14.99, 24.99],
        "margin_pct": [50.0, 50.0],
    })

    dim_date = pd.DataFrame({
        "date_key": [20240110, 20240215],
        "full_date": pd.to_datetime(["2024-01-10", "2024-02-15"]),
        "year": [2024, 2024],
        "quarter": [1, 1],
        "month": [1, 2],
        "month_name": ["January", "February"],
        "day": [10, 15],
        "day_of_week": [2, 3],
        "day_name": ["Wednesday", "Thursday"],
        "is_weekend": [0, 0],
    })

    sales = pd.DataFrame({
        "sale_id": [1, 2],
        "customer_id": [1, 2],
        "product_id": [1, 2],
        "quantity": [2, 1],
        "revenue": [59.98, 49.99],
        "date_key": [20240110, 20240215],
        "transaction_date": pd.to_datetime(["2024-01-10", "2024-02-15"]),
    })

    return {
        "customers": customers,
        "products": products,
        "dim_date": dim_date,
        "sales": sales,
    }


@pytest.fixture
def loader(config: dict) -> DataLoader:
    """Create DataLoader with initialized schema."""
    loader = DataLoader(config)
    loader.initialize_schema()
    return loader


class TestDataLoader:
    """Tests for DataLoader class."""

    def test_initialize_schema(self, loader: DataLoader) -> None:
        """Test warehouse schema creation."""
        tables = pd.read_sql(
            "SELECT name FROM sqlite_master WHERE type='table'",
            loader.engine,
        )
        table_names = tables["name"].tolist()

        assert "dim_customer" in table_names
        assert "dim_product" in table_names
        assert "dim_date" in table_names
        assert "fact_sales" in table_names

    def test_full_load(self, loader: DataLoader, sample_data: dict) -> None:
        """Test full load mode."""
        result = loader.load(
            customers=sample_data["customers"],
            products=sample_data["products"],
            sales=sample_data["sales"],
            dim_date=sample_data["dim_date"],
            incremental=False,
        )

        assert isinstance(result, LoadResult)
        assert result.success
        assert result.mode == "full"
        assert result.rows_loaded["fact_sales"] == 2

    def test_incremental_load(self, loader: DataLoader, sample_data: dict) -> None:
        """Test incremental load appends only new records."""
        loader.load(
            customers=sample_data["customers"],
            products=sample_data["products"],
            sales=sample_data["sales"],
            dim_date=sample_data["dim_date"],
            incremental=True,
        )

        new_sales = sample_data["sales"].copy()
        new_row = pd.DataFrame({
            "sale_id": [3],
            "customer_id": [1],
            "product_id": [2],
            "quantity": [1],
            "revenue": [49.99],
            "date_key": [20240301],
            "transaction_date": pd.to_datetime(["2024-03-01"]),
        })
        new_sales = pd.concat([sample_data["sales"], new_row], ignore_index=True)

        new_date = pd.DataFrame({
            "date_key": [20240301],
            "full_date": pd.to_datetime(["2024-03-01"]),
            "year": [2024],
            "quarter": [1],
            "month": [3],
            "month_name": ["March"],
            "day": [1],
            "day_of_week": [4],
            "day_name": ["Friday"],
            "is_weekend": [0],
        })
        dim_date = pd.concat([sample_data["dim_date"], new_date], ignore_index=True)

        result = loader.load(
            customers=sample_data["customers"],
            products=sample_data["products"],
            sales=new_sales,
            dim_date=dim_date,
            incremental=True,
        )

        assert result.rows_loaded["fact_sales"] == 1

        total = pd.read_sql("SELECT COUNT(*) as cnt FROM fact_sales", loader.engine)
        assert total["cnt"].iloc[0] == 3

    def test_analytics_query_execution(self, loader: DataLoader, sample_data: dict) -> None:
        """Test named analytics query execution."""
        loader.load(
            customers=sample_data["customers"],
            products=sample_data["products"],
            sales=sample_data["sales"],
            dim_date=sample_data["dim_date"],
            incremental=False,
        )

        df = loader.execute_analytics_query("top_selling_products")

        assert not df.empty
        assert "total_revenue" in df.columns

    def test_unknown_query_raises(self, loader: DataLoader) -> None:
        """Test unknown query name raises ValueError."""
        with pytest.raises(ValueError, match="Unknown query"):
            loader.execute_analytics_query("nonexistent_query")

    def test_load_empty_dataframes(self, loader: DataLoader) -> None:
        """Test loading empty DataFrames."""
        empty = pd.DataFrame()
        result = loader.load(empty, empty, empty, empty, incremental=False)

        assert result.success
        assert result.rows_loaded["fact_sales"] == 0
