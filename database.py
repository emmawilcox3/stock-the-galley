"""Data tier: everything that talks to SQLite lives in this file."""
import os
import random
import sqlite3
from datetime import date, timedelta

from dotenv import load_dotenv

load_dotenv()  # reads the .env file so os.getenv() can see its values

# The database file location comes from the environment if set, with a safe default.
DB_PATH = os.getenv("DATABASE_PATH", "galley.db")


def get_connection():
    """Open a connection. Row factory lets us read columns by name (row['name'])."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the tables if they don't exist yet, then seed demo data once."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit TEXT NOT NULL,
                supplier TEXT NOT NULL,
                current_stock REAL NOT NULL DEFAULT 0,
                reorder_point REAL NOT NULL DEFAULT 0,
                lead_time_days INTEGER NOT NULL DEFAULT 1,
                cost_per_unit REAL NOT NULL DEFAULT 0,
                shelf_life_days INTEGER,
                weather_sensitive INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ingredient_id INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK (kind IN ('usage', 'delivery')),
                quantity REAL NOT NULL,
                log_date TEXT NOT NULL,
                note TEXT,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients (id)
            );
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0]
    if count == 0:
        _seed_demo_data()


def _seed_demo_data():
    """Fill the pantry with pirate-themed ingredients plus 14 days of usage history."""
    # (name, category, unit, supplier, stock, reorder_pt, lead_days, cost,
    #  shelf_life, weather_sensitive, typical_daily_usage)
    items = [
        ("Kraken Burger Patties", "Meat", "lb", "Salty Dog Meats", 40, 30, 2, 4.50, 4, 0, 18),
        ("Plank Pancake Mix", "Dry Goods", "lb", "Dockside Dry Goods", 80, 25, 3, 1.20, None, 0, 9),
        ("Seagull Farm Eggs", "Dairy", "dozen", "Seagull Farms", 12, 10, 2, 3.80, 14, 0, 6),
        ("Cannonball Cheddar", "Dairy", "lb", "Seagull Farms", 25, 10, 2, 5.25, 21, 0, 5),
        ("Kraken-Sized Buns", "Bakery", "dozen", "Barnacle Bakery", 8, 6, 1, 6.00, 3, 0, 4),
        ("Treasure Chest Nacho Chips", "Dry Goods", "case", "Dockside Dry Goods", 5, 3, 3, 22.00, None, 0, 1.2),
        ("Rum Barrel Root Beer Syrup", "Beverages", "gal", "Grog & Co", 6, 3, 5, 18.00, None, 1, 0.7),
        ("Blackbeard's Coffee Beans", "Beverages", "lb", "Grog & Co", 30, 15, 4, 9.50, None, 0, 6),
        ("Crow's Nest Lettuce", "Produce", "case", "Harbor Greens", 3, 2, 1, 28.00, 5, 0, 1),
        ("Ship's Ice (bags)", "Beverages", "bag", "Frostbeard Ice", 20, 15, 1, 3.50, None, 1, 12),
    ]
    rng = random.Random(7)  # fixed seed so the demo data is the same every time
    today = date.today()

    with get_connection() as conn:
        for (name, cat, unit, sup, stock, rp, lead, cost, shelf, wx, daily) in items:
            cur = conn.execute(
                """INSERT INTO ingredients
                   (name, category, unit, supplier, current_stock, reorder_point,
                    lead_time_days, cost_per_unit, shelf_life_days, weather_sensitive)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, cat, unit, sup, stock, rp, lead, cost, shelf, wx),
            )
            ingredient_id = cur.lastrowid
            for days_ago in range(1, 15):
                used = round(daily * rng.uniform(0.8, 1.2), 1)
                log_date = (today - timedelta(days=days_ago)).isoformat()
                conn.execute(
                    """INSERT INTO movements (ingredient_id, kind, quantity, log_date, note)
                       VALUES (?, 'usage', ?, ?, 'Seeded history')""",
                    (ingredient_id, used, log_date),
                )


# ---------- READ ----------
def get_all_ingredients():
    with get_connection() as conn:
        return conn.execute("SELECT * FROM ingredients ORDER BY name").fetchall()


def get_ingredient(ingredient_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)
        ).fetchone()


def get_usage_total(ingredient_id, days):
    """Total quantity used in the last `days` days."""
    since = (date.today() - timedelta(days=days)).isoformat()
    with get_connection() as conn:
        row = conn.execute(
            """SELECT COALESCE(SUM(quantity), 0) AS total FROM movements
               WHERE ingredient_id = ? AND kind = 'usage' AND log_date >= ?""",
            (ingredient_id, since),
        ).fetchone()
    return row["total"]


def get_recent_movements(limit=20):
    with get_connection() as conn:
        return conn.execute(
            """SELECT m.*, i.name AS ingredient_name, i.unit
               FROM movements m JOIN ingredients i ON i.id = m.ingredient_id
               ORDER BY m.log_date DESC, m.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()


# ---------- CREATE ----------
def add_ingredient(data):
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO ingredients
               (name, category, unit, supplier, current_stock, reorder_point,
                lead_time_days, cost_per_unit, shelf_life_days, weather_sensitive)
               VALUES (:name, :category, :unit, :supplier, :current_stock, :reorder_point,
                       :lead_time_days, :cost_per_unit, :shelf_life_days, :weather_sensitive)""",
            data,
        )
        return cur.lastrowid


def log_movement(ingredient_id, kind, quantity, log_date, note=""):
    """Record a usage or delivery AND update current stock in one transaction."""
    sign = -1 if kind == "usage" else 1
    with get_connection() as conn:  # commits on success, rolls back on error
        conn.execute(
            """INSERT INTO movements (ingredient_id, kind, quantity, log_date, note)
               VALUES (?, ?, ?, ?, ?)""",
            (ingredient_id, kind, quantity, log_date, note),
        )
        conn.execute(
            """UPDATE ingredients
               SET current_stock = MAX(0, current_stock + ?) WHERE id = ?""",
            (sign * quantity, ingredient_id),
        )


# ---------- UPDATE ----------
def update_ingredient(ingredient_id, data):
    data = dict(data, id=ingredient_id)
    with get_connection() as conn:
        conn.execute(
            """UPDATE ingredients SET
                 name = :name, category = :category, unit = :unit, supplier = :supplier,
                 current_stock = :current_stock, reorder_point = :reorder_point,
                 lead_time_days = :lead_time_days, cost_per_unit = :cost_per_unit,
                 shelf_life_days = :shelf_life_days, weather_sensitive = :weather_sensitive
               WHERE id = :id""",
            data,
        )