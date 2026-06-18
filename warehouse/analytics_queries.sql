-- Analytics Queries for Sales Data Warehouse
-- Each query is prefixed with -- QUERY: <name> for programmatic execution

-- QUERY: top_selling_products
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(f.quantity) AS total_quantity_sold,
    SUM(f.revenue) AS total_revenue,
    COUNT(f.sale_id) AS transaction_count,
    ROUND(AVG(f.revenue), 2) AS avg_transaction_value
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_revenue DESC
LIMIT 10;

-- QUERY: monthly_revenue
SELECT
    d.year,
    d.month,
    d.month_name,
    SUM(f.revenue) AS monthly_revenue,
    COUNT(DISTINCT f.sale_id) AS total_transactions,
    COUNT(DISTINCT f.customer_id) AS unique_customers,
    ROUND(AVG(f.revenue), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- QUERY: revenue_by_city
SELECT
    c.city,
    c.state,
    COUNT(DISTINCT c.customer_id) AS customer_count,
    SUM(f.revenue) AS total_revenue,
    SUM(f.quantity) AS total_units_sold,
    ROUND(SUM(f.revenue) / COUNT(DISTINCT c.customer_id), 2) AS revenue_per_customer
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.city, c.state
ORDER BY total_revenue DESC;

-- QUERY: customer_lifetime_value
SELECT
    c.customer_id,
    c.full_name,
    c.city,
    c.state,
    COUNT(f.sale_id) AS total_orders,
    SUM(f.revenue) AS lifetime_value,
    ROUND(AVG(f.revenue), 2) AS avg_order_value,
    MIN(d.full_date) AS first_purchase_date,
    MAX(d.full_date) AS last_purchase_date
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY c.customer_id, c.full_name, c.city, c.state
ORDER BY lifetime_value DESC;

-- QUERY: category_performance
SELECT
    p.category,
    COUNT(DISTINCT p.product_id) AS product_count,
    SUM(f.quantity) AS total_units_sold,
    SUM(f.revenue) AS total_revenue,
    ROUND(AVG(p.margin_pct), 2) AS avg_margin_pct,
    ROUND(SUM(f.revenue) * 100.0 / (SELECT SUM(revenue) FROM fact_sales), 2) AS revenue_share_pct
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;

-- QUERY: top_customers
SELECT
    c.customer_id,
    c.full_name,
    c.email,
    c.city,
    c.state,
    COUNT(f.sale_id) AS order_count,
    SUM(f.revenue) AS total_spent,
    ROUND(AVG(f.revenue), 2) AS avg_order_value
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.customer_id, c.full_name, c.email, c.city, c.state
ORDER BY total_spent DESC
LIMIT 10;

-- QUERY: daily_revenue_trend
SELECT
    d.full_date,
    d.day_name,
    d.is_weekend,
    SUM(f.revenue) AS daily_revenue,
    COUNT(f.sale_id) AS transaction_count
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.full_date, d.day_name, d.is_weekend
ORDER BY d.full_date;

-- QUERY: kpi_summary
SELECT
    COUNT(DISTINCT f.sale_id) AS total_transactions,
    COUNT(DISTINCT f.customer_id) AS total_customers,
    COUNT(DISTINCT f.product_id) AS total_products_sold,
    SUM(f.quantity) AS total_units,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    ROUND(AVG(f.revenue), 2) AS avg_order_value
FROM fact_sales f;
