# ETL Workflow

## Pipeline Stages

The ETL pipeline follows a three-stage architecture orchestrated by `etl/pipeline.py`.

```mermaid
sequenceDiagram
    participant Main as main.py
    participant Pipe as ETLPipeline
    participant Ext as DataExtractor
    participant Trans as DataTransformer
    participant Load as DataLoader
    participant DB as SQLite Warehouse

    Main->>Pipe: run(incremental=True)
    Pipe->>Ext: extract()
    Ext->>Ext: Read CSV files
    Ext->>Ext: Validate schema
    Ext-->>Pipe: ExtractionResult

    Pipe->>Trans: transform(data)
    Trans->>Trans: Deduplicate
    Trans->>Trans: Clean & enrich
    Trans->>Trans: Build date dimension
    Trans->>Trans: Save processed CSVs
    Trans-->>Pipe: TransformationResult

    Pipe->>Load: initialize_schema()
    Load->>DB: Execute SQL scripts

    Pipe->>Load: load(data, incremental)
    Load->>DB: Upsert dimensions
    Load->>DB: Append facts
    Load-->>Pipe: LoadResult

    Pipe-->>Main: PipelineResult
```

## Stage 1: Extract

**Input:** CSV files in `data/raw/`

| File | Key Columns |
|------|-------------|
| `customers.csv` | customer_id, first_name, last_name, email, city, state, signup_date |
| `products.csv` | product_id, product_name, category, price, cost, supplier |
| `sales.csv` | sale_id, customer_id, product_id, quantity, unit_price, transaction_date |

**Operations:**
1. Read each CSV with pandas
2. Parse date columns
3. Validate required columns exist
4. Log row counts and file paths
5. Return `ExtractionResult` with DataFrames and stats

**Error Handling:**
- Missing files: logged as warnings, pipeline continues with available data
- Schema violations: logged as errors per dataset

## Stage 2: Transform

**Input:** Raw DataFrames from Extract stage

**Operations:**

| Step | Description |
|------|-------------|
| Deduplication | Remove duplicates by primary key (customer_id, product_id, sale_id) |
| Missing Values | Fill numeric with 0, categorical with "Unknown" |
| Data Cleaning | Normalize email (lowercase), city (title case), state (uppercase) |
| Enrichment | Calculate revenue, margin, margin_pct, full_name |
| Date Dimension | Generate dim_date from unique transaction dates |
| Date Keys | Add date_key (YYYYMMDD) to sales fact data |
| Validation | Coerce columns to expected data types |
| Persistence | Save cleaned data to `data/processed/` |

**Output:** `TransformationResult` with cleaned DataFrames

## Stage 3: Load

**Input:** Transformed DataFrames

**Load Modes:**

### Full Refresh
- Drops and recreates all tables
- Loads complete dataset
- Use: `--full-refresh` flag or initial setup

### Incremental Load (Default)
- **Dimensions:** Insert only new records (by primary key)
- **Facts:** Append only new sale_ids
- Use: Default behavior for daily runs

**Operations:**
1. Execute `create_schema.sql` and `create_tables.sql`
2. Map DataFrames to warehouse tables
3. Load in order: dimensions first, then facts (referential integrity)
4. Log row counts per table

## Running the Pipeline

```bash
# Generate sample data
python main.py --generate-data

# Run full ETL (incremental)
python main.py

# Full refresh load
python main.py --full-refresh

# Run ETL + analytics report
python main.py --analytics
```

## Data Flow Summary

```
CSV Files → Extract → Raw DataFrames
    → Transform → Cleaned DataFrames + Date Dimension
    → Load → Star Schema Warehouse
    → Analytics SQL → Business Reports
    → Streamlit → Interactive Dashboard
```

## Incremental Load Strategy

The pipeline tracks existing records by primary keys:

- `dim_customer`: customer_id
- `dim_product`: product_id
- `dim_date`: date_key
- `fact_sales`: sale_id

New records are identified via anti-join against existing warehouse data, ensuring idempotent daily runs without duplicate facts.

## Logging

All stages log to:
- **Console:** Real-time progress
- **File:** `logs/etl_pipeline.log` (rotating, 10MB max)

Log format: `timestamp | LEVEL | module | message`

## Configuration

Pipeline behavior is controlled via `config/config.yaml`:

```yaml
etl:
  batch_size: 1000
  enable_incremental_load: true
  deduplicate: true
  fill_missing_numeric: 0
  fill_missing_categorical: "Unknown"
```
