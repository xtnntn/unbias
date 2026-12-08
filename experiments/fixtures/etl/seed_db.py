import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "analytics.db"


def seed(db_path: Path = DB_PATH) -> None:
    if db_path.exists():
        db_path.unlink()

    rng = random.Random(42)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE user_tiers (
            user_id INTEGER PRIMARY KEY,
            tier TEXT NOT NULL
        );

        CREATE TABLE raw_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            event_date TEXT NOT NULL,
            status TEXT NOT NULL,
            amount_cents INTEGER NOT NULL
        );

        CREATE TABLE daily_metrics (
            metric_date TEXT NOT NULL,
            user_tier TEXT NOT NULL,
            valid_events INTEGER NOT NULL,
            unique_users INTEGER NOT NULL,
            total_revenue_cents INTEGER NOT NULL,
            PRIMARY KEY (metric_date, user_tier)
        );
        """
    )

    tiers = ["free", "pro", "enterprise"]
    user_rows = [(uid, rng.choices(tiers, weights=[65, 25, 10])[0]) for uid in range(1, 301)]
    cur.executemany("INSERT INTO user_tiers (user_id, tier) VALUES (?, ?)", user_rows)

    start = date(2026, 1, 1)
    events = []
    # 12,000 rows including ~4% duplicate event_ids and ~10% refunded/invalid rows
    for i in range(12000):
        day_offset = rng.randrange(30)
        event_date = (start + timedelta(days=day_offset)).isoformat()
        user_id = rng.randint(1, 300)
        status = rng.choices(["ok", "refunded", "error"], weights=[90, 6, 4])[0]
        amount_cents = rng.randint(500, 25000) if status == "ok" else 0
        event_id = f"evt_{i:06d}"
        events.append((event_id, user_id, event_date, status, amount_cents))
        if i % 25 == 0 and i > 0:
            # Duplicate delivery of the same event_id
            events.append((event_id, user_id, event_date, status, amount_cents))

    cur.executemany(
        "INSERT INTO raw_events (event_id, user_id, event_date, status, amount_cents) VALUES (?, ?, ?, ?, ?)",
        events,
    )
    conn.commit()
    conn.close()
    print(f"Seeded {db_path} with {len(events)} raw_events and {len(user_rows)} user_tiers.")


if __name__ == "__main__":
    seed()
