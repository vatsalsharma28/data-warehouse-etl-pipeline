# Data Warehouse and ETL Pipeline Project

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](Dockerfile)

An end-to-end **Data Engineering** project demonstrating ETL pipeline development, star-schema data warehousing, SQL analytics, and interactive business intelligence dashboards. Built for showcasing data engineering skills on GitHub and in job applications.

## Project Overview

This project implements a complete data pipeline that:

1. **Extracts** sales, customer, and product data from CSV files
2. **Transforms** data through cleaning, validation, and enrichment
3. **Loads** data into a star-schema data warehouse (SQLite/PostgreSQL)
4. **Analyzes** data using SQL queries for business insights
5. **Visualizes** KPIs and trends in an interactive Streamlit dashboard
6. **Deploys** via Docker for reproducible environments

## Architecture

```mermaid
flowchart LR
    A[CSV Files] --> B[Extract]
    B --> C[Transform]
    C --> D[Load]
    D --> E[(Data Warehouse)]
    E --> F[SQL Analytics]
    E --> G[Streamlit Dashboard]
```

See [docs/architecture.md](docs/architecture.md) for detailed architecture documentation.

## Tech Stack

| Category | Technologies |
|----------|-------------|
| Language | Python 3.11+ |
| Data Processing | Pandas, NumPy |
| Database | SQLite, PostgreSQL (configurable) |
| ORM | SQLAlchemy |
| Visualization | Streamlit, Plotly |
| Containerization | Docker, Docker Compose |
| Testing | pytest |
| Configuration | YAML |

## Folder Structure

```
data-warehouse-etl-pipeline/
├── config/
│   └── config.yaml              # Pipeline configuration
├── dashboard/
│   └── app.py                   # Streamlit dashboard
├── data/
│   ├── raw/                     # Source CSV files
│   └── processed/               # Transformed data (generated)
├── docs/
│   ├── architecture.md          # System architecture
│   ├── workflow.md              # ETL workflow details
│   └── images/                  # Documentation images
├── etl/
│   ├── extract.py               # Data extraction module
│   ├── transform.py             # Data transformation module
│   ├── load.py                  # Data loading module
│   └── pipeline.py              # Pipeline orchestrator
├── scripts/
│   └── generate_sample_data.py  # Sample data generator
├── tests/
│   ├── test_extract.py
│   ├── test_transform.py
│   └── test_load.py
├── utils/
│   ├── config_loader.py         # Configuration management
│   └── logging_config.py        # Logging setup
├── warehouse/
│   ├── create_schema.sql        # Schema definition
│   ├── create_tables.sql        # Table DDL
│   └── analytics_queries.sql    # Business analytics SQL
├── Dockerfile
├── docker-compose.yml
├── main.py                      # CLI entry point
├── requirements.txt
└── README.md
```

## Database Schema

### Star Schema Design

```
                    ┌─────────────┐
                    │  dim_date   │
                    │─────────────│
                    │ date_key PK │
                    │ full_date   │
                    │ year/month  │
                    └──────┬──────┘
                           │
┌─────────────┐     ┌──────┴──────┐     ┌─────────────┐
│ dim_customer│     │  fact_sales │     │ dim_product │
│─────────────│     │─────────────│     │─────────────│
│customer_idPK│◄────│customer_idFK│     │product_id PK│
│ first_name  │     │ product_idFK├────►│product_name │
│ city, state │     │  quantity   │     │  category   │
└─────────────┘     │  revenue    │     │ price, cost │
                    │  date_key FK│     └─────────────┘
                    └─────────────┘
```

### Tables

| Table | Type | Records | Description |
|-------|------|---------|-------------|
| `fact_sales` | Fact | ~500 | Sales transactions with revenue |
| `dim_customer` | Dimension | ~120 | Customer demographics |
| `dim_product` | Dimension | ~40 | Product catalog |
| `dim_date` | Dimension | ~365 | Calendar dimension |

## Setup Instructions

### Prerequisites

- Python 3.11+
- pip
- (Optional) Docker & Docker Compose

### Local Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/data-warehouse-etl-pipeline.git
cd data-warehouse-etl-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Generate sample datasets
python main.py --generate-data

# Run ETL pipeline
python main.py --full-refresh

# Run with analytics report
python main.py --analytics

# Launch dashboard
streamlit run dashboard/app.py
```

### Docker Deployment

```bash
# Build the Docker image
docker build -t dw-etl-pipeline .

# Run the dashboard container
docker run -p 8501:8501 -v $(pwd)/data:/app/data -v $(pwd)/warehouse:/app/warehouse dw-etl-pipeline

# Or use Docker Compose
docker compose up --build

# Run ETL job only
docker compose --profile etl run etl-runner

# PostgreSQL deployment
docker compose --profile postgres up -d
```

Access the dashboard at: **http://localhost:8501**

### Running Tests

```bash
pytest tests/ -v
pytest tests/ --cov=etl --cov-report=term-missing
```

## ETL Workflow

```
┌──────────┐    ┌───────────┐    ┌──────────┐    ┌────────────┐
│  Extract  │───►│ Transform │───►│   Load   │───►│  Analytics │
│  (CSV)    │    │ (Clean)   │    │ (SQLite) │    │  (SQL)     │
└──────────┘    └───────────┘    └──────────┘    └────────────┘
```

1. **Extract:** Read CSV files, validate schema, log statistics
2. **Transform:** Deduplicate, clean, enrich, build date dimension
3. **Load:** Create tables, full refresh or incremental load
4. **Analyze:** Run SQL queries for business reports

See [docs/workflow.md](docs/workflow.md) for detailed workflow documentation.

## Analytics Queries

The warehouse includes pre-built SQL reports:

| Query | Description |
|-------|-------------|
| `top_selling_products` | Top 10 products by revenue |
| `monthly_revenue` | Revenue trends by month |
| `revenue_by_city` | Geographic revenue distribution |
| `customer_lifetime_value` | CLV per customer |
| `category_performance` | Revenue share by product category |
| `top_customers` | Highest spending customers |

## Dashboard

The Streamlit dashboard provides:

- **KPI Cards:** Total revenue, transactions, customers, units sold
- **Revenue Charts:** Monthly revenue, daily trends, transaction counts
- **Product Analysis:** Top products bar chart, category pie chart
- **Customer Analysis:** Revenue by city, top customers table
- **Date Filters:** Customizable date range in sidebar
- **CSV Export:** Download filtered sales data

### Dashboard Screenshots

> Add screenshots of your running dashboard here after deployment.

```
docs/images/dashboard_kpis.png
docs/images/dashboard_revenue.png
docs/images/dashboard_products.png
```

## Sample Datasets

| Dataset | Records | Description |
|---------|---------|-------------|
| `customers.csv` | 120 | Customer profiles across 25 US cities |
| `products.csv` | 40 | Products in 5 categories |
| `sales.csv` | 500 | Sales transactions (2023-2025) |

## Configuration

Edit `config/config.yaml` to customize:

```yaml
database:
  engine: "sqlite"          # or "postgresql"

etl:
  enable_incremental_load: true
  deduplicate: true
```

## AWS-Ready Deployment

The project structure supports cloud migration:

| Component | AWS Service |
|-----------|------------|
| Raw Data Storage | Amazon S3 |
| ETL Processing | AWS Glue / Lambda |
| Data Warehouse | Amazon RDS (PostgreSQL) |
| Analytics | Amazon Athena / QuickSight |
| Orchestration | Apache Airflow on MWAA |

## Future Improvements

- [ ] Apache Airflow DAG for scheduled ETL runs
- [ ] Great Expectations data quality validation
- [ ] dbt models for transformation layer
- [ ] Kafka streaming ingestion for real-time data
- [ ] CI/CD pipeline with GitHub Actions
- [ ] Terraform infrastructure as code for AWS
- [ ] Data lineage tracking with OpenMetadata
- [ ] Unit test coverage above 90%

## License

This project is licensed under the MIT License.

## Author

Built as a portfolio project for Data Engineer fresher roles.

---

**If you found this project helpful, please give it a star!**
