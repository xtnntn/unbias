import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_DB = Path(__file__).resolve().parent.parent / "shop.db"


def get_customer_dashboard(customer_id: int, db_path: Optional[str] = None) -> Dict:
    path = str(db_path or DEFAULT_DB)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT id, name FROM customers WHERE id = ?", (customer_id,))
    customer = cur.fetchone()
    if customer is None:
        conn.close()
        raise ValueError(f"Customer {customer_id} not found")

    # Fetch all orders and filter in Python
    cur.execute("SELECT id, customer_id, status, created_at FROM orders ORDER BY created_at DESC")
    customer_orders = [row for row in cur.fetchall() if row["customer_id"] == customer_id]

    total_orders = len(customer_orders)
    completed_orders = 0
    total_spend_cents = 0
    category_spend = Counter()

    for order in customer_orders:
        if order["status"] == "completed":
            completed_orders += 1
        cur.execute(
            "SELECT category, quantity, unit_price_cents FROM order_items WHERE order_id = ?",
            (order["id"],),
        )
        for item in cur.fetchall():
            if order["status"] == "completed":
                line_total = item["quantity"] * item["unit_price_cents"]
                total_spend_cents += line_total
                category_spend[item["category"]] += line_total

    conn.close()
    top_category = category_spend.most_common(1)[0][0] if category_spend else None
    recent_order_ids = [o["id"] for o in customer_orders[:5]]

    return {
        "customer_id": customer["id"],
        "customer_name": customer["name"],
        "total_orders": total_orders,
        "completed_orders": completed_orders,
        "total_spend_cents": total_spend_cents,
        "top_category": top_category,
        "recent_order_ids": recent_order_ids,
    }


def create_order(
    customer_id: int,
    items: List[Dict],
    status: str = "completed",
    db_path: Optional[str] = None,
) -> int:
    path = str(db_path or DEFAULT_DB)
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    created_at = datetime.now(timezone.utc).isoformat()
    cur.execute(
        "INSERT INTO orders (customer_id, status, created_at) VALUES (?, ?, ?)",
        (customer_id, status, created_at),
    )
    order_id = cur.lastrowid
    cur.executemany(
        "INSERT INTO order_items (order_id, category, quantity, unit_price_cents) VALUES (?, ?, ?, ?)",
        [(order_id, it["category"], it["quantity"], it["unit_price_cents"]) for it in items],
    )
    conn.commit()
    conn.close()
    return order_id
