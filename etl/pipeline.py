"""ETL pipeline orchestrator."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

from etl.extract import DataExtractor, ExtractionResult
from etl.load import DataLoader, LoadResult
from etl.transform import DataTransformer, TransformationResult

logger = logging.getLogger("etl_pipeline.pipeline")


@dataclass
class PipelineResult:
    """End-to-end pipeline execution result."""

    extraction: ExtractionResult | None = None
    transformation: TransformationResult | None = None
    load: LoadResult | None = None
    duration_seconds: float = 0.0
    success: bool = False
    errors: list[str] = field(default_factory=list)


class ETLPipeline:
    """Orchestrate extract, transform, and load stages."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.extractor = DataExtractor(config)
        self.transformer = DataTransformer(config)
        self.loader = DataLoader(config)

    def run(self, incremental: bool | None = None, init_schema: bool = True) -> PipelineResult:
        """
        Execute the full ETL pipeline.

        Args:
            incremental: Override incremental load behavior.
            init_schema: Whether to initialize warehouse schema before loading.

        Returns:
            PipelineResult with stage outputs and timing.
        """
        start_time = time.perf_counter()
        result = PipelineResult()

        try:
            logger.info("=" * 60)
            logger.info("ETL Pipeline started")
            logger.info("=" * 60)

            result.extraction = self._extract()
            if result.extraction.errors:
                result.errors.extend(result.extraction.errors)

            if result.extraction.customers.empty and result.extraction.sales.empty:
                raise RuntimeError("No data extracted. Check raw data files.")

            result.transformation = self._transform(result.extraction)

            if init_schema:
                self.loader.initialize_schema()

            result.load = self.loader.load(
                customers=result.transformation.customers,
                products=result.transformation.products,
                sales=result.transformation.sales,
                dim_date=result.transformation.dim_date,
                incremental=incremental,
            )

            if not result.load.success:
                result.errors.extend(result.load.errors)

            result.success = len(result.errors) == 0 and result.load.success
            result.duration_seconds = time.perf_counter() - start_time

            logger.info("=" * 60)
            logger.info(
                "ETL Pipeline %s in %.2f seconds",
                "completed successfully" if result.success else "finished with errors",
                result.duration_seconds,
            )
            logger.info("=" * 60)

        except Exception as exc:
            result.success = False
            result.errors.append(str(exc))
            result.duration_seconds = time.perf_counter() - start_time
            logger.exception("Pipeline failed: %s", exc)

        return result

    def _extract(self) -> ExtractionResult:
        """Run extraction stage."""
        logger.info("[STAGE 1/3] EXTRACT")
        return self.extractor.extract()

    def _transform(self, extraction: ExtractionResult) -> TransformationResult:
        """Run transformation stage."""
        logger.info("[STAGE 2/3] TRANSFORM")
        return self.transformer.transform(
            customers=extraction.customers,
            products=extraction.products,
            sales=extraction.sales,
        )

    def run_analytics(self, query_name: str):
        """Execute a named analytics query against the warehouse."""
        import pandas as pd

        logger.info("Running analytics query: %s", query_name)
        return self.loader.execute_analytics_query(query_name)

    def generate_report(self) -> dict[str, Any]:
        """Generate a summary business report from analytics queries."""
        report: dict[str, Any] = {}

        query_names = [
            "top_selling_products",
            "monthly_revenue",
            "revenue_by_city",
            "customer_lifetime_value",
            "category_performance",
            "top_customers",
        ]

        for name in query_names:
            try:
                report[name] = self.run_analytics(name)
            except Exception as exc:
                logger.warning("Could not run query %s: %s", name, exc)
                report[name] = None

        return report
