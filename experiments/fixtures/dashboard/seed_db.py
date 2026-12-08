import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "shop.db"


def seed(db_path: Path = DB_PATH) -> None:
    if db_path.exists():
        db_path.unlink()

    rng = random.Random(108)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price_cents INTEGER NOT NULL
        );
        """
    )

    customers = [(cid, f"Customer {cid:04d}") for cid in range(1, 501)]
    cur.executemany("INSERT INTO customers (id, name) VALUES (?, ?)", customers)

    categories = ["electronics", "books", "home", "apparel", "sports"]
    base_dt = datetime(2025, 1, 1, 8, 0, 0)
    orders = []
    for oid in range(1, 80001):
        cid = rng.randint(1, 500)
        status = rng.choices(["completed", "pending", "cancelled"], weights=[80, 12, 8])[0]
        created_at = (base_dt + timedelta(minutes=oid * 5)).isoformat()
        orders.append((oid, cid, status, created_at))

    cur.executemany(
        "INSERT INTO orders (id, customer_id, status, created_at) VALUES (?, ?, ?, ?)",
        orders,
    )

    items = []
    for oid in range(1, 80001):
        for _ in range(rng.randint(1, 4)):
            items.append(
                (
                    oid,
                    rng.choice(categories),
                    rng.randint(1, 3),
                    rng.randint(400, 15000),
                )
            )

    cur.executemany(
        "INSERT INTO order_items (order_id, category, quantity, unit_price_cents) VALUES (?, ?, ?, ?)",
        items,
    )
    conn.commit()
    conn.close()
    print(f"Seeded {db_path} with {len(customers)} customers, {len(orders)} orders, {len(items)} items.")


if __name__ == "__main__":
    seed()
