"""Unit tests for the data transformation module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from etl.transform import DataTransformer, TransformationResult


@pytest.fixture
def config(tmp_path: Path) -> dict:
    """Create test configuration."""
    return {
        "paths": {
            "raw_data_dir": str(tmp_path / "raw"),
            "processed_data_dir": str(tmp_path / "processed"),
            "warehouse_dir": str(tmp_path / "warehouse"),
        },
        "etl": {
            "deduplicate": True,
            "fill_missing_numeric": 0,
            "fill_missing_categorical": "Unknown",
        },
        "logging": {"level": "WARNING"},
    }


@pytest.fixture
def sample_customers() -> pd.DataFrame:
    """Sample customer data with duplicates and missing values."""
    return pd.DataFrame({
        "customer_id": [1, 1, 2, 3],
        "first_name": ["Alice", "Alice", "Bob", "Charlie"],
        "last_name": ["Smith", "Smith", "Jones", "Brown"],
        "email": ["ALICE@TEST.COM", "alice@test.com", "bob@test.com", "charlie@test.com"],
        "city": ["new york", None, "Los Angeles", "Chicago"],
        "state": ["ny", "ny", "CA", "IL"],
        "signup_date": ["2023-01-15", "2023-01-15", "2023-02-20", "2023-03-10"],
    })


@pytest.fixture
def sample_products() -> pd.DataFrame:
    """Sample product data."""
    return pd.DataFrame({
        "product_id": [1, 2, 2],
        "product_name": ["Widget A", "Widget B", "Widget B"],
        "category": ["electronics", "clothing", "clothing"],
        "price": [29.99, 49.99, 49.99],
        "cost": [15.00, 25.00, 25.00],
        "supplier": ["SupplierX", "SupplierY", "SupplierY"],
    })


@pytest.fixture
def sample_sales() -> pd.DataFrame:
    """Sample sales data."""
    return pd.DataFrame({
        "sale_id": [1, 2, 3],
        "customer_id": [1, 2, 1],
        "product_id": [1, 2, 1],
        "quantity": [2, 1, 3],
        "unit_price": [29.99, 49.99, 29.99],
        "transaction_date": ["2024-01-10", "2024-02-15", "2024-01-20"],
    })


@pytest.fixture
def transformer(config: dict) -> DataTransformer:
    """Create DataTransformer instance."""
    return DataTransformer(config)


class TestDataTransformer:
    """Tests for DataTransformer class."""

    def test_transform_returns_result(
        self,
        transformer: DataTransformer,
        sample_customers: pd.DataFrame,
        sample_products: pd.DataFrame,
        sample_sales: pd.DataFrame,
    ) -> None:
        """Test full transformation returns TransformationResult."""
        result = transformer.transform(sample_customers, sample_products, sample_sales)

        assert isinstance(result, TransformationResult)
        assert not result.customers.empty
        assert not result.products.empty
        assert not result.sales.empty
        assert not result.dim_date.empty

    def test_remove_duplicates(self, transformer: DataTransformer, sample_customers: pd.DataFrame) -> None:
        """Test duplicate removal on customers."""
        result = transformer._transform_customers(sample_customers)

        assert len(result) == 3

    def test_handle_missing_values(self, transformer: DataTransformer, sample_customers: pd.DataFrame) -> None:
        """Test missing value imputation."""
        result = transformer._transform_customers(sample_customers)

        assert result["city"].isna().sum() == 0

    def test_revenue_calculation(
        self,
        transformer: DataTransformer,
        sample_products: pd.DataFrame,
        sample_sales: pd.DataFrame,
    ) -> None:
        """Test revenue column is calculated correctly."""
        products = transformer._transform_products(sample_products)
        sales = transformer._transform_sales(sample_sales, products)

        assert "revenue" in sales.columns
        assert sales.loc[sales["sale_id"] == 1, "revenue"].iloc[0] == pytest.approx(59.98)

    def test_date_dimension_creation(
        self,
        transformer: DataTransformer,
        sample_customers: pd.DataFrame,
        sample_products: pd.DataFrame,
        sample_sales: pd.DataFrame,
    ) -> None:
        """Test date dimension table creation."""
        result = transformer.transform(sample_customers, sample_products, sample_sales)

        assert "date_key" in result.dim_date.columns
        assert "month_name" in result.dim_date.columns
        assert "is_weekend" in result.dim_date.columns
        assert len(result.dim_date) >= 2

    def test_date_key_added_to_sales(
        self,
        transformer: DataTransformer,
        sample_customers: pd.DataFrame,
        sample_products: pd.DataFrame,
        sample_sales: pd.DataFrame,
    ) -> None:
        """Test date_key is added to sales fact data."""
        result = transformer.transform(sample_customers, sample_products, sample_sales)

        assert "date_key" in result.sales.columns

    def test_processed_files_saved(
        self,
        transformer: DataTransformer,
        sample_customers: pd.DataFrame,
        sample_products: pd.DataFrame,
        sample_sales: pd.DataFrame,
        config: dict,
    ) -> None:
        """Test that processed CSV files are saved."""
        transformer.transform(sample_customers, sample_products, sample_sales)
        processed_dir = Path(config["paths"]["processed_data_dir"])

        assert (processed_dir / "customers.csv").exists()
        assert (processed_dir / "sales.csv").exists()
        assert (processed_dir / "dim_date.csv").exists()

    def test_margin_calculation(self, transformer: DataTransformer, sample_products: pd.DataFrame) -> None:
        """Test product margin calculations."""
        result = transformer._transform_products(sample_products)

        assert "margin" in result.columns
        assert "margin_pct" in result.columns
        assert result.loc[result["product_id"] == 1, "margin"].iloc[0] == pytest.approx(14.99)

    def test_empty_dataframes(self, transformer: DataTransformer) -> None:
        """Test transformation handles empty DataFrames."""
        empty = pd.DataFrame()
        result = transformer.transform(empty, empty, empty)

        assert result.customers.empty
        assert result.sales.empty
