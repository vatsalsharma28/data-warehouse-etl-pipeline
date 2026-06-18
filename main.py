#!/usr/bin/env python3
"""
Data Warehouse and ETL Pipeline - Main Entry Point

Usage:
    python main.py                  # Run full ETL pipeline
    python main.py --full-refresh   # Full refresh (non-incremental) load
    python main.py --analytics      # Run analytics queries and print report
    python main.py --generate-data  # Generate sample datasets
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure project root is on Python path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from etl.pipeline import ETLPipeline
from utils.config_loader import load_config
from utils.logging_config import setup_logging


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Data Warehouse and ETL Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help="Perform full refresh load instead of incremental",
    )
    parser.add_argument(
        "--analytics",
        action="store_true",
        help="Run analytics queries after ETL",
    )
    parser.add_argument(
        "--generate-data",
        action="store_true",
        help="Generate sample CSV datasets",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to configuration file",
    )
    return parser.parse_args()


def generate_sample_data() -> None:
    """Generate realistic sample datasets."""
    from scripts.generate_sample_data import main as generate_main

    generate_main()


def run_analytics_report(pipeline: ETLPipeline) -> None:
    """Print analytics report to console."""
    report = pipeline.generate_report()

    print("\n" + "=" * 60)
    print("ANALYTICS REPORT")
    print("=" * 60)

    for query_name, df in report.items():
        print(f"\n--- {query_name.replace('_', ' ').title()} ---")
        if df is not None and not df.empty:
            print(df.to_string(index=False))
        else:
            print("No data available")


def main() -> int:
    """Main entry point for the ETL pipeline."""
    args = parse_args()

    try:
        config = load_config(args.config)
        logger = setup_logging(config)

        if args.generate_data:
            logger.info("Generating sample datasets...")
            generate_sample_data()
            logger.info("Sample data generation complete")
            return 0

        pipeline = ETLPipeline(config)
        incremental = not args.full_refresh

        result = pipeline.run(incremental=incremental)

        if result.extraction:
            print(f"\nExtraction stats: {result.extraction.stats}")
        if result.transformation:
            print(f"Transformation stats: {result.transformation.stats}")
        if result.load:
            print(f"Load stats ({result.load.mode}): {result.load.rows_loaded}")

        print(f"\nPipeline duration: {result.duration_seconds:.2f}s")

        if args.analytics:
            run_analytics_report(pipeline)

        if not result.success:
            print(f"\nErrors: {result.errors}", file=sys.stderr)
            return 1

        print("\nETL pipeline completed successfully!")
        return 0

    except Exception as exc:
        print(f"Fatal error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
