"""
Sales Analytics Dashboard - Streamlit Application

Run with: streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from utils.config_loader import get_database_url, load_config

# Page configuration
st.set_page_config(
    page_title="Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_engine():
    """Create cached database engine."""
    config = load_config()
    return create_engine(get_database_url(config))


@st.cache_data(ttl=300)
def run_query(query: str) -> pd.DataFrame:
    """Execute SQL query and return DataFrame."""
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


def load_kpis(date_from: str, date_to: str) -> dict:
    """Load KPI metrics for the selected date range."""
    query = f"""
        SELECT
            COUNT(DISTINCT f.sale_id) AS total_transactions,
            COUNT(DISTINCT f.customer_id) AS total_customers,
            SUM(f.quantity) AS total_units,
            ROUND(SUM(f.revenue), 2) AS total_revenue,
            ROUND(AVG(f.revenue), 2) AS avg_order_value
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
    """
    df = run_query(query)
    return df.iloc[0].to_dict() if not df.empty else {}


def render_kpi_cards(kpis: dict) -> None:
    """Render KPI metric cards."""
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Total Revenue", f"${kpis.get('total_revenue', 0):,.2f}")
    with col2:
        st.metric("Transactions", f"{int(kpis.get('total_transactions', 0)):,}")
    with col3:
        st.metric("Customers", f"{int(kpis.get('total_customers', 0)):,}")
    with col4:
        st.metric("Units Sold", f"{int(kpis.get('total_units', 0)):,}")
    with col5:
        st.metric("Avg Order Value", f"${kpis.get('avg_order_value', 0):,.2f}")


def render_revenue_charts(date_from: str, date_to: str) -> None:
    """Render revenue trend and monthly charts."""
    col1, col2 = st.columns(2)

    monthly_query = f"""
        SELECT d.year, d.month, d.month_name,
               SUM(f.revenue) AS monthly_revenue,
               COUNT(f.sale_id) AS transactions
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY d.year, d.month, d.month_name
        ORDER BY d.year, d.month
    """
    monthly_df = run_query(monthly_query)
    if not monthly_df.empty:
        monthly_df["period"] = monthly_df["month_name"] + " " + monthly_df["year"].astype(str)

        with col1:
            fig = px.bar(
                monthly_df,
                x="period",
                y="monthly_revenue",
                title="Monthly Revenue",
                labels={"monthly_revenue": "Revenue ($)", "period": "Month"},
                color="monthly_revenue",
                color_continuous_scale="Blues",
            )
            fig.update_layout(showlegend=False, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.line(
                monthly_df,
                x="period",
                y="transactions",
                title="Monthly Transactions",
                labels={"transactions": "Count", "period": "Month"},
                markers=True,
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

    daily_query = f"""
        SELECT d.full_date, SUM(f.revenue) AS daily_revenue
        FROM fact_sales f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY d.full_date
        ORDER BY d.full_date
    """
    daily_df = run_query(daily_query)
    if not daily_df.empty:
        fig = px.area(
            daily_df,
            x="full_date",
            y="daily_revenue",
            title="Daily Revenue Trend",
            labels={"daily_revenue": "Revenue ($)", "full_date": "Date"},
        )
        st.plotly_chart(fig, use_container_width=True)


def render_product_analysis(date_from: str, date_to: str) -> None:
    """Render product performance charts."""
    query = f"""
        SELECT p.product_name, p.category,
               SUM(f.quantity) AS total_quantity,
               SUM(f.revenue) AS total_revenue
        FROM fact_sales f
        JOIN dim_product p ON f.product_id = p.product_id
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY p.product_name, p.category
        ORDER BY total_revenue DESC
        LIMIT 15
    """
    df = run_query(query)

    if df.empty:
        st.info("No product data available for the selected date range.")
        return

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            df.head(10),
            x="total_revenue",
            y="product_name",
            orientation="h",
            title="Top 10 Products by Revenue",
            labels={"total_revenue": "Revenue ($)", "product_name": "Product"},
            color="category",
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        category_query = f"""
            SELECT p.category, SUM(f.revenue) AS total_revenue
            FROM fact_sales f
            JOIN dim_product p ON f.product_id = p.product_id
            JOIN dim_date d ON f.date_key = d.date_key
            WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
            GROUP BY p.category
            ORDER BY total_revenue DESC
        """
        cat_df = run_query(category_query)
        fig = px.pie(
            cat_df,
            values="total_revenue",
            names="category",
            title="Revenue by Category",
            hole=0.4,
        )
        st.plotly_chart(fig, use_container_width=True)


def render_customer_analysis(date_from: str, date_to: str) -> None:
    """Render customer analysis charts and tables."""
    city_query = f"""
        SELECT c.city, c.state, SUM(f.revenue) AS total_revenue,
               COUNT(DISTINCT c.customer_id) AS customers
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_id = c.customer_id
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY c.city, c.state
        ORDER BY total_revenue DESC
        LIMIT 15
    """
    city_df = run_query(city_query)

    top_customers_query = f"""
        SELECT c.full_name, c.city, c.state,
               COUNT(f.sale_id) AS orders,
               SUM(f.revenue) AS total_spent
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_id = c.customer_id
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY c.full_name, c.city, c.state
        ORDER BY total_spent DESC
        LIMIT 10
    """
    top_df = run_query(top_customers_query)

    col1, col2 = st.columns(2)

    with col1:
        if not city_df.empty:
            fig = px.bar(
                city_df,
                x="city",
                y="total_revenue",
                color="state",
                title="Revenue by City",
                labels={"total_revenue": "Revenue ($)", "city": "City"},
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        if not top_df.empty:
            st.subheader("Top Customers")
            st.dataframe(
                top_df.style.format({"total_spent": "${:,.2f}"}),
                use_container_width=True,
                hide_index=True,
            )


def render_download_section(date_from: str, date_to: str) -> None:
    """Provide CSV download for filtered sales data."""
    query = f"""
        SELECT f.sale_id, c.full_name AS customer, p.product_name, p.category,
               f.quantity, f.revenue, d.full_date AS transaction_date,
               c.city, c.state
        FROM fact_sales f
        JOIN dim_customer c ON f.customer_id = c.customer_id
        JOIN dim_product p ON f.product_id = p.product_id
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE d.full_date BETWEEN '{date_from}' AND '{date_to}'
        ORDER BY d.full_date DESC
    """
    df = run_query(query)

    if not df.empty:
        csv = df.to_csv(index=False)
        st.download_button(
            label="Download Sales Data (CSV)",
            data=csv,
            file_name=f"sales_report_{date_from}_{date_to}.csv",
            mime="text/csv",
        )


def main() -> None:
    """Main dashboard application."""
    st.title("📊 Sales Analytics Dashboard")
    st.markdown("Interactive business intelligence dashboard powered by the Data Warehouse ETL Pipeline")

    # Sidebar filters
    st.sidebar.header("Filters")

    date_range_query = """
        SELECT MIN(full_date) AS min_date, MAX(full_date) AS max_date
        FROM dim_date
    """
    try:
        date_bounds = run_query(date_range_query)
        min_date = pd.to_datetime(date_bounds["min_date"].iloc[0]).date()
        max_date = pd.to_datetime(date_bounds["max_date"].iloc[0]).date()
    except Exception:
        min_date = datetime(2023, 1, 1).date()
        max_date = datetime.now().date()

    default_start = max(min_date, max_date - timedelta(days=365))

    date_from = st.sidebar.date_input("Start Date", value=default_start, min_value=min_date, max_value=max_date)
    date_to = st.sidebar.date_input("End Date", value=max_date, min_value=min_date, max_value=max_date)

    if date_from > date_to:
        st.error("Start date must be before end date.")
        return

    date_from_str = date_from.strftime("%Y-%m-%d")
    date_to_str = date_to.strftime("%Y-%m-%d")

    st.sidebar.markdown("---")
    st.sidebar.info(f"Showing data from **{date_from_str}** to **{date_to_str}**")

    # KPI Section
    st.header("Key Performance Indicators")
    kpis = load_kpis(date_from_str, date_to_str)
    render_kpi_cards(kpis)

    st.markdown("---")

    # Revenue Charts
    st.header("Revenue Analysis")
    render_revenue_charts(date_from_str, date_to_str)

    st.markdown("---")

    # Product Analysis
    st.header("Product Analysis")
    render_product_analysis(date_from_str, date_to_str)

    st.markdown("---")

    # Customer Analysis
    st.header("Customer Analysis")
    render_customer_analysis(date_from_str, date_to_str)

    st.markdown("---")

    # Download
    st.header("Export Data")
    render_download_section(date_from_str, date_to_str)

    st.markdown("---")
    st.caption("Data Warehouse & ETL Pipeline Project | Built with Python, SQL, and Streamlit")


if __name__ == "__main__":
    main()
