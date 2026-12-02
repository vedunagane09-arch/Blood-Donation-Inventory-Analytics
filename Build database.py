# ============================================================
# BUILD THE DATABASE FROM THREE SEPARATE CSV FILES
#
# Run once:  python build_database.py
#
# 1. Creates data/stock.csv, data/donations.csv and
#    data/distribution.csv with sample data (only if they do
#    not exist yet, so you can replace them with your own).
# 2. Loads them into the database as three tables.
# 3. Creates the SQL view blood_inventory_summary (the join).
#
# Database: SQLite by default (blood_bank.db).
# For PostgreSQL set DATABASE_URL first, for example:
#   postgresql+psycopg2://user:password@localhost:5432/blood_bank
# ============================================================

import os
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from inventory_sql import DROP_VIEW_SQL, VIEW_SQL


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "blood_bank.db"

DB_URL = os.getenv("DATABASE_URL") or f"sqlite:///{DB_PATH.as_posix()}"

GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

# Component: shelf life in days
COMPONENTS = {
    "Whole Blood": 35,
    "Packed RBC": 42,
    "Platelets": 5,
    "Plasma": 365,
}

HOSPITALS = [
    "City General Hospital",
    "Sunrise Medical Centre",
    "Lakeview Hospital",
    "District Trauma Centre",
    "Children's Hospital",
    "Red Cross Clinic",
]

# Some groups are more common than others
GROUP_WEIGHTS = [30, 6, 32, 2, 7, 1, 38, 5]


def create_sample_csvs():
    """Create the three source files if they are missing."""

    DATA_DIR.mkdir(exist_ok=True)

    stock_file = DATA_DIR / "stock.csv"
    donations_file = DATA_DIR / "donations.csv"
    distribution_file = DATA_DIR / "distribution.csv"

    if all(f.exists() for f in [stock_file, donations_file, distribution_file]):
        print("CSV files already exist in /data, using them.")
        return

    rng = random.Random(42)
    today = date.today()

    # stock.csv

    stock_rows = []
    for group in GROUPS:
        for component in COMPONENTS:
            stock_rows.append({
                "blood_group": group,
                "component": component,
                "opening_stock": rng.randint(10, 40),
                "reorder_level": rng.randint(12, 25),
            })

    # donations.csv

    donation_rows = []
    for i in range(1, 501):
        component = rng.choice(list(COMPONENTS))
        donated_on = today - timedelta(days=rng.randint(0, 150))
        expires_on = donated_on + timedelta(days=COMPONENTS[component])

        donation_rows.append({
            "donation_id": f"DN{i:04d}",
            "donor_id": f"D{1000 + i}",
            "blood_group": rng.choices(GROUPS, GROUP_WEIGHTS)[0],
            "component": component,
            "units": rng.randint(1, 2),
            "donation_date": donated_on.isoformat(),
            "expiry_date": expires_on.isoformat(),
            "screening_status": rng.choices(
                ["Approved", "Rejected", "Pending"], [85, 8, 7]
            )[0],
        })

    # distribution.csv

    distribution_rows = []
    for i in range(1, 451):
        distribution_rows.append({
            "issue_id": f"IS{i:04d}",
            "blood_group": rng.choices(GROUPS, GROUP_WEIGHTS)[0],
            "component": rng.choice(list(COMPONENTS)),
            "hospital": rng.choice(HOSPITALS),
            "units_issued": rng.randint(1, 4),
            "issue_date": (
                today - timedelta(days=rng.randint(0, 150))
            ).isoformat(),
        })

    pd.DataFrame(stock_rows).to_csv(stock_file, index=False)
    pd.DataFrame(donation_rows).to_csv(donations_file, index=False)
    pd.DataFrame(distribution_rows).to_csv(distribution_file, index=False)

    print("Sample CSV files created in /data.")


def load_into_database():
    """Load the CSV files as tables, then create the SQL view."""

    stock = pd.read_csv(DATA_DIR / "stock.csv")
    donations = pd.read_csv(DATA_DIR / "donations.csv")
    distribution = pd.read_csv(DATA_DIR / "distribution.csv")

    engine = create_engine(DB_URL)

    with engine.begin() as conn:

        # The view depends on the tables, so drop it first

        conn.execute(text(DROP_VIEW_SQL))

        stock.to_sql("blood_stock", conn, if_exists="replace", index=False)
        donations.to_sql("donations", conn, if_exists="replace", index=False)
        distribution.to_sql(
            "distribution", conn, if_exists="replace", index=False
        )

        conn.execute(text(VIEW_SQL))

    engine.dispose()

    print(f"Loaded {len(stock)} stock rows, "
          f"{len(donations)} donations, "
          f"{len(distribution)} distribution records.")
    print("Created view: blood_inventory_summary")
    print("Database:", "PostgreSQL" if DB_URL.startswith("postgres")
          else f"SQLite ({DB_PATH.name})")


if __name__ == "__main__":
    create_sample_csvs()
    load_into_database()