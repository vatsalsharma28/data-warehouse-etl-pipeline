"""Unit tests for the data extraction module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from etl.extract import DataExtractor, ExtractionResult


@pytest.fixture
def config(tmp_path: Path) -> dict:
    """Create test configuration with temporary directories."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    customers = pd.DataFrame({
        "customer_id": [1, 2],
        "first_name": ["Alice", "Bob"],
        "last_name": ["Smith", "Jones"],
        "email": ["alice@test.com", "bob@test.com"],
        "city": ["New York", "Los Angeles"],
        "state": ["NY", "CA"],
        "signup_date": ["2023-01-15", "2023-02-20"],
    })
    customers.to_csv(raw_dir / "customers.csv", index=False)

    products = pd.DataFrame({
        "product_id": [1, 2],
        "product_name": ["Widget A", "Widget B"],
        "category": ["Electronics", "Clothing"],
        "price": [29.99, 49.99],
        "cost": [15.00, 25.00],
        "supplier": ["SupplierX", "SupplierY"],
    })
    products.to_csv(raw_dir / "products.csv", index=False)

    sales = pd.DataFrame({
        "sale_id": [1, 2],
        "customer_id": [1, 2],
        "product_id": [1, 2],
        "quantity": [2, 1],
        "unit_price": [29.99, 49.99],
        "transaction_date": ["2024-01-10", "2024-02-15"],
    })
    sales.to_csv(raw_dir / "sales.csv", index=False)

    return {
        "paths": {
            "raw_data_dir": str(raw_dir),
            "processed_data_dir": str(tmp_path / "processed"),
            "warehouse_dir": str(tmp_path / "warehouse"),
            "logs_dir": str(tmp_path / "logs"),
        },
        "files": {
            "customers": "customers.csv",
            "products": "products.csv",
            "sales": "sales.csv",
        },
        "database": {
            "engine": "sqlite",
            "sqlite_path": str(tmp_path / "warehouse" / "test.db"),
        },
        "etl": {
            "deduplicate": True,
            "fill_missing_numeric": 0,
            "fill_missing_categorical": "Unknown",
        },
        "logging": {"level": "WARNING"},
    }


@pytest.fixture
def extractor(config: dict) -> DataExtractor:
    """Create DataExtractor instance."""
    return DataExtractor(config)


class TestDataExtractor:
    """Tests for DataExtractor class."""

    def test_extract_all_datasets(self, extractor: DataExtractor) -> None:
        """Test successful extraction of all datasets."""
        result = extractor.extract()

        assert isinstance(result, ExtractionResult)
        assert len(result.customers) == 2
        assert len(result.products) == 2
        assert len(result.sales) == 2
        assert len(result.errors) == 0
        assert result.stats["customers"]["status"] == "success"

    def test_extract_logs_statistics(self, extractor: DataExtractor) -> None:
        """Test that extraction stats are populated."""
        result = extractor.extract()

        assert result.stats["customers"]["rows"] == 2
        assert result.stats["products"]["rows"] == 2
        assert result.stats["sales"]["rows"] == 2

    def test_extract_missing_file_gracefully(self, config: dict) -> None:
        """Test graceful handling of missing files."""
        config["paths"]["raw_data_dir"] = "/nonexistent/path"
        extractor = DataExtractor(config)
        result = extractor.extract()

        assert len(result.errors) == 3
        assert result.customers.empty
        assert result.stats["customers"]["status"] == "missing"

    def test_extract_single_dataset(self, extractor: DataExtractor) -> None:
        """Test single dataset extraction."""
        df = extractor.extract_single("customers")

        assert len(df) == 2
        assert "customer_id" in df.columns

    def test_extract_unknown_dataset_raises(self, extractor: DataExtractor) -> None:
        """Test that unknown dataset name raises ValueError."""
        with pytest.raises(ValueError, match="Unknown dataset"):
            extractor.extract_single("invalid_dataset")

    def test_extract_validates_columns(self, config: dict) -> None:
        """Test schema validation on extraction."""
        raw_dir = Path(config["paths"]["raw_data_dir"])
        bad_df = pd.DataFrame({"id": [1], "name": ["test"]})
        bad_df.to_csv(raw_dir / "customers.csv", index=False)

        extractor = DataExtractor(config)
        result = extractor.extract()

        assert result.stats["customers"]["status"] == "error"
        assert any("customers" in err for err in result.errors)
