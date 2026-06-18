"""Data extraction module for reading CSV source files."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger("etl_pipeline.extract")


@dataclass
class ExtractionResult:
    """Container for extracted datasets and metadata."""

    customers: pd.DataFrame = field(default_factory=pd.DataFrame)
    products: pd.DataFrame = field(default_factory=pd.DataFrame)
    sales: pd.DataFrame = field(default_factory=pd.DataFrame)
    stats: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class DataExtractor:
    """Extract data from CSV files in the raw data directory."""

    EXPECTED_FILES = {
        "customers": ["customer_id", "first_name", "last_name", "email", "city", "state", "signup_date"],
        "products": ["product_id", "product_name", "category", "price", "cost", "supplier"],
        "sales": [
            "sale_id",
            "customer_id",
            "product_id",
            "quantity",
            "unit_price",
            "transaction_date",
        ],
    }

    DATE_COLUMNS = {
        "customers": ["signup_date"],
        "products": [],
        "sales": ["transaction_date"],
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.raw_dir = Path(config["paths"]["raw_data_dir"])
        self.files = config["files"]

    def extract(self) -> ExtractionResult:
        """
        Extract all configured datasets from CSV files.

        Returns:
            ExtractionResult with DataFrames and extraction statistics.
        """
        result = ExtractionResult()
        logger.info("Starting data extraction from %s", self.raw_dir)

        for dataset_name in self.EXPECTED_FILES:
            filename = self.files.get(dataset_name, f"{dataset_name}.csv")
            filepath = self.raw_dir / filename

            try:
                df = self._read_csv(filepath, dataset_name)
                setattr(result, dataset_name, df)
                result.stats[dataset_name] = {
                    "file": str(filepath),
                    "rows": len(df),
                    "columns": list(df.columns),
                    "status": "success",
                }
                logger.info("Extracted %s: %d rows from %s", dataset_name, len(df), filepath)
            except FileNotFoundError:
                message = f"File not found: {filepath}"
                result.errors.append(message)
                result.stats[dataset_name] = {"file": str(filepath), "status": "missing", "rows": 0}
                logger.warning(message)
            except Exception as exc:
                message = f"Failed to extract {dataset_name}: {exc}"
                result.errors.append(message)
                result.stats[dataset_name] = {"file": str(filepath), "status": "error", "rows": 0}
                logger.error(message)

        total_rows = sum(s.get("rows", 0) for s in result.stats.values())
        logger.info("Extraction complete. Total rows extracted: %d", total_rows)
        return result

    def _read_csv(self, filepath: Path, dataset_name: str) -> pd.DataFrame:
        """Read and validate a single CSV file."""
        if not filepath.exists():
            raise FileNotFoundError(f"CSV file does not exist: {filepath}")

        date_cols = self.DATE_COLUMNS.get(dataset_name, [])
        df = pd.read_csv(filepath, parse_dates=date_cols if date_cols else None)

        expected_cols = self.EXPECTED_FILES[dataset_name]
        missing_cols = set(expected_cols) - set(df.columns)
        if missing_cols:
            raise ValueError(f"Missing columns in {filepath.name}: {missing_cols}")

        return df

    def extract_single(self, dataset_name: str) -> pd.DataFrame:
        """Extract a single dataset by name."""
        if dataset_name not in self.EXPECTED_FILES:
            raise ValueError(f"Unknown dataset: {dataset_name}")

        filename = self.files.get(dataset_name, f"{dataset_name}.csv")
        filepath = self.raw_dir / filename
        return self._read_csv(filepath, dataset_name)
