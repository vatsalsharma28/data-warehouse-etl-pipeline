# System Architecture

## Overview

The Data Warehouse and ETL Pipeline is an end-to-end data engineering solution that ingests sales data from CSV files, transforms it through a modular ETL pipeline, loads it into a star-schema data warehouse, and exposes business insights through SQL analytics and a Streamlit dashboard.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Sources["Data Sources"]
        CSV1[customers.csv]
        CSV2[products.csv]
        CSV3[sales.csv]
    end

    subgraph ETL["ETL Pipeline"]
        EX[Extract Layer<br/>extract.py]
        TR[Transform Layer<br/>transform.py]
        LD[Load Layer<br/>load.py]
        OR[Orchestrator<br/>pipeline.py]
    end

    subgraph Storage["Data Warehouse"]
        DC[(dim_customer)]
        DP[(dim_product)]
        DD[(dim_date)]
        FS[(fact_sales)]
    end

    subgraph Analytics["Analytics & Reporting"]
        SQL[analytics_queries.sql]
        RPT[Business Reports]
        DASH[Streamlit Dashboard]
    end

    CSV1 --> EX
    CSV2 --> EX
    CSV3 --> EX
    EX --> TR
    TR --> LD
    OR --> EX
    OR --> TR
    OR --> LD
    LD --> DC
    LD --> DP
    LD --> DD
    LD --> FS
    FS --> SQL
    DC --> SQL
    DP --> SQL
    DD --> SQL
    SQL --> RPT
    SQL --> DASH
```

## Component Details

### 1. Extract Layer (`etl/extract.py`)

- Reads CSV files from `data/raw/`
- Validates expected schema columns
- Logs extraction statistics (row counts, file paths)
- Handles missing files gracefully without crashing the pipeline

### 2. Transform Layer (`etl/transform.py`)

- Removes duplicate records
- Imputes missing values with configurable defaults
- Validates and coerces data types
- Calculates derived fields (revenue, margin, full_name)
- Builds date dimension table with calendar attributes

### 3. Load Layer (`etl/load.py`)

- Initializes warehouse schema from SQL scripts
- Supports full refresh and incremental load modes
- Upserts dimension tables, appends new fact records
- Executes named analytics queries programmatically

### 4. Data Warehouse (Star Schema)

| Table | Type | Description |
|-------|------|-------------|
| `fact_sales` | Fact | Sales transactions with revenue metrics |
| `dim_customer` | Dimension | Customer demographics and location |
| `dim_product` | Dimension | Product catalog with pricing |
| `dim_date` | Dimension | Calendar attributes for time analysis |

### 5. Dashboard (`dashboard/app.py`)

- Interactive Streamlit application
- KPI cards, revenue charts, product/customer analysis
- Date range filters and CSV export

## Deployment Architecture

```mermaid
flowchart LR
    subgraph Local["Local Development"]
        PY[Python + SQLite]
        ST[Streamlit :8501]
    end

    subgraph Docker["Docker Deployment"]
        DC1[ETL Container]
        DC2[Dashboard :8501]
    end

    subgraph AWS["AWS-Ready Structure"]
        S3[S3 Raw Data]
        GLUE[Glue / Lambda ETL]
        RDS[RDS PostgreSQL]
        QS[QuickSight]
    end

    PY --> ST
    DC1 --> DC2
    S3 --> GLUE --> RDS --> QS
```

## Technology Choices

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| Language | Python 3.11 | Industry standard for data engineering |
| Data Processing | Pandas, NumPy | Efficient tabular data manipulation |
| Database | SQLite / PostgreSQL | Lightweight dev, production-ready option |
| ORM/DB Access | SQLAlchemy | Database-agnostic connection management |
| Visualization | Streamlit, Plotly | Rapid interactive dashboard development |
| Containerization | Docker | Reproducible deployments |
| Testing | pytest | Standard Python testing framework |
| Configuration | YAML | Human-readable, environment-aware config |

## Security Considerations

- Database credentials via environment variables (`${DB_PASSWORD}`)
- `.env` files excluded from version control
- SQL injection prevention through parameterized queries (SQLAlchemy `text()`)
- Input validation at extraction and transformation layers
