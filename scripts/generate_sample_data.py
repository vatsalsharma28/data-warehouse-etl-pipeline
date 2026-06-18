"""Generate realistic sample datasets for the ETL pipeline."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
    "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Christopher", "Karen", "Daniel", "Lisa", "Matthew", "Nancy",
    "Anthony", "Betty", "Mark", "Margaret", "Donald", "Sandra", "Steven", "Ashley",
    "Paul", "Kimberly", "Andrew", "Emily", "Joshua", "Donna", "Kenneth", "Michelle",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
]

CITIES_STATES = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
    ("Phoenix", "AZ"), ("Philadelphia", "PA"), ("San Antonio", "TX"), ("San Diego", "CA"),
    ("Dallas", "TX"), ("San Jose", "CA"), ("Austin", "TX"), ("Jacksonville", "FL"),
    ("Fort Worth", "TX"), ("Columbus", "OH"), ("Charlotte", "NC"), ("Seattle", "WA"),
    ("Denver", "CO"), ("Boston", "MA"), ("Nashville", "TN"), ("Detroit", "MI"),
    ("Portland", "OR"), ("Las Vegas", "NV"), ("Miami", "FL"), ("Atlanta", "GA"),
    ("Minneapolis", "MN"),
]

PRODUCTS = [
    ("Wireless Bluetooth Headphones", "Electronics", 79.99, 45.00, "TechSound Inc"),
    ("USB-C Charging Cable", "Electronics", 19.99, 8.50, "CablePro"),
    ("Laptop Stand Adjustable", "Electronics", 49.99, 22.00, "ErgoDesk"),
    ("Mechanical Keyboard RGB", "Electronics", 129.99, 65.00, "KeyMaster"),
    ("Wireless Mouse Ergonomic", "Electronics", 39.99, 18.00, "ClickTech"),
    ("4K Webcam HD", "Electronics", 89.99, 42.00, "VisionCam"),
    ("Portable SSD 1TB", "Electronics", 119.99, 70.00, "StorageMax"),
    ("Smart Watch Fitness", "Electronics", 199.99, 110.00, "FitGear"),
    ("Noise Cancelling Earbuds", "Electronics", 149.99, 75.00, "AudioWave"),
    ("Tablet Stand Foldable", "Electronics", 29.99, 12.00, "ErgoDesk"),
    ("Organic Cotton T-Shirt", "Clothing", 24.99, 10.00, "GreenWear"),
    ("Denim Jeans Slim Fit", "Clothing", 59.99, 28.00, "DenimCo"),
    ("Running Shoes Pro", "Clothing", 89.99, 45.00, "RunFast"),
    ("Winter Jacket Insulated", "Clothing", 129.99, 65.00, "WarmGear"),
    ("Yoga Pants Stretch", "Clothing", 44.99, 18.00, "FlexFit"),
    ("Leather Belt Classic", "Clothing", 34.99, 15.00, "LeatherCraft"),
    ("Sunglasses Polarized", "Clothing", 49.99, 20.00, "SunStyle"),
    ("Wool Sweater Knit", "Clothing", 69.99, 32.00, "CozyKnit"),
    ("Stainless Steel Water Bottle", "Home & Kitchen", 29.99, 12.00, "HydroLife"),
    ("Coffee Maker Programmable", "Home & Kitchen", 79.99, 38.00, "BrewMaster"),
    ("Air Fryer 5 Quart", "Home & Kitchen", 99.99, 50.00, "KitchenPro"),
    ("Blender High Speed", "Home & Kitchen", 69.99, 32.00, "BlendTech"),
    ("Non-Stick Cookware Set", "Home & Kitchen", 149.99, 75.00, "ChefWare"),
    ("Robot Vacuum Cleaner", "Home & Kitchen", 299.99, 160.00, "CleanBot"),
    ("Essential Oil Diffuser", "Home & Kitchen", 34.99, 14.00, "AromaHome"),
    ("LED Desk Lamp", "Home & Kitchen", 39.99, 16.00, "BrightLight"),
    ("Memory Foam Pillow", "Home & Kitchen", 49.99, 20.00, "SleepWell"),
    ("Yoga Mat Premium", "Sports", 34.99, 14.00, "FitGear"),
    ("Dumbbell Set 20lb", "Sports", 59.99, 28.00, "IronFit"),
    ("Resistance Bands Kit", "Sports", 24.99, 10.00, "FlexFit"),
    ("Camping Tent 4-Person", "Sports", 199.99, 100.00, "OutdoorPro"),
    ("Hiking Backpack 40L", "Sports", 79.99, 38.00, "TrailMax"),
    ("Bicycle Helmet Safety", "Sports", 44.99, 20.00, "SafeRide"),
    ("Tennis Racket Pro", "Sports", 89.99, 42.00, "CourtKing"),
    ("Soccer Ball Official", "Sports", 29.99, 12.00, "GoalSport"),
    ("Programming Python Book", "Books", 39.99, 18.00, "TechBooks"),
    ("Data Science Handbook", "Books", 49.99, 22.00, "TechBooks"),
    ("Fiction Bestseller Novel", "Books", 14.99, 6.00, "PageTurner"),
    ("Cookbook Mediterranean", "Books", 29.99, 12.00, "CulinaryPress"),
    ("Self-Help Motivation", "Books", 19.99, 8.00, "MindPress"),
]

SUPPLIERS_EXTRA = ["GlobalSupply", "PrimeVendor", "DirectSource", "QualityGoods"]


def generate_customers(n: int = 120, seed: int = 42) -> pd.DataFrame:
    """Generate customer records."""
    random.seed(seed)
    np.random.seed(seed)

    records = []
    start_date = datetime(2022, 1, 1)

    for i in range(1, n + 1):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        city, state = random.choice(CITIES_STATES)
        email = f"{first.lower()}.{last.lower()}{i}@email.com"
        signup = start_date + timedelta(days=random.randint(0, 730))

        records.append({
            "customer_id": i,
            "first_name": first,
            "last_name": last,
            "email": email,
            "city": city,
            "state": state,
            "signup_date": signup.strftime("%Y-%m-%d"),
        })

    return pd.DataFrame(records)


def generate_products(n: int = 40, seed: int = 42) -> pd.DataFrame:
    """Generate product records."""
    random.seed(seed)
    records = []

    for i, (name, category, price, cost, supplier) in enumerate(PRODUCTS[:n], start=1):
        records.append({
            "product_id": i,
            "product_name": name,
            "category": category,
            "price": round(price * random.uniform(0.95, 1.05), 2),
            "cost": cost,
            "supplier": supplier,
        })

    # Add more products if needed
    while len(records) < n:
        base = random.choice(PRODUCTS)
        idx = len(records) + 1
        records.append({
            "product_id": idx,
            "product_name": f"{base[0]} v{idx}",
            "category": base[1],
            "price": round(base[2] * random.uniform(0.9, 1.1), 2),
            "cost": base[3],
            "supplier": random.choice(SUPPLIERS_EXTRA),
        })

    return pd.DataFrame(records)


def generate_sales(
    n: int = 500,
    n_customers: int = 120,
    n_products: int = 40,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate sales transaction records."""
    random.seed(seed)
    np.random.seed(seed)

    records = []
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2025, 5, 31)

    for i in range(1, n + 1):
        customer_id = random.randint(1, n_customers)
        product_id = random.randint(1, n_products)
        quantity = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0]

        product = PRODUCTS[min(product_id - 1, len(PRODUCTS) - 1)]
        base_price = product[2]
        unit_price = round(base_price * random.uniform(0.95, 1.0), 2)

        days_range = (end_date - start_date).days
        transaction_date = start_date + timedelta(days=random.randint(0, days_range))

        records.append({
            "sale_id": i,
            "customer_id": customer_id,
            "product_id": product_id,
            "quantity": quantity,
            "unit_price": unit_price,
            "transaction_date": transaction_date.strftime("%Y-%m-%d"),
        })

    return pd.DataFrame(records)


def main() -> None:
    """Generate and save all sample datasets."""
    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    customers = generate_customers(120)
    products = generate_products(40)
    sales = generate_sales(500, n_customers=120, n_products=40)

    customers.to_csv(raw_dir / "customers.csv", index=False)
    products.to_csv(raw_dir / "products.csv", index=False)
    sales.to_csv(raw_dir / "sales.csv", index=False)

    print(f"Generated {len(customers)} customers -> {raw_dir / 'customers.csv'}")
    print(f"Generated {len(products)} products -> {raw_dir / 'products.csv'}")
    print(f"Generated {len(sales)} sales -> {raw_dir / 'sales.csv'}")


if __name__ == "__main__":
    main()
