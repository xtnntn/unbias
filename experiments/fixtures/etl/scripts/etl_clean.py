import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "analytics.db"


def run_etl(db_path: Path = DB_PATH) -> float:
    start = time.perf_counter()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DELETE FROM daily_metrics")
    conn.commit()

    cur.execute("SELECT id, event_id, user_id, event_date, status, amount_cents FROM raw_events")
    rows = cur.fetchall()

    agg = {}
    for row_id, event_id, user_id, event_date, status, amount_cents in rows:
        if status != "ok":
            continue

        # Keep only the first occurrence of each event_id
        cur.execute("SELECT MIN(id) FROM raw_events WHERE event_id = ?", (event_id,))
        first_id = cur.fetchone()[0]
        if row_id != first_id:
            continue

        cur.execute("SELECT tier FROM user_tiers WHERE user_id = ?", (user_id,))
        tier = cur.fetchone()[0]

        key = (event_date, tier)
        if key not in agg:
            agg[key] = {"events": 0, "users": set(), "revenue": 0}
        agg[key]["events"] += 1
        agg[key]["users"].add(user_id)
        agg[key]["revenue"] += amount_cents

        # Incremental flush after every event
        cur.execute(
            """
            INSERT OR REPLACE INTO daily_metrics
                (metric_date, user_tier, valid_events, unique_users, total_revenue_cents)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event_date, tier, agg[key]["events"], len(agg[key]["users"]), agg[key]["revenue"]),
        )
        conn.commit()

    conn.close()
    elapsed = time.perf_counter() - start
    print(f"ETL completed in {elapsed:.3f}s ({len(agg)} daily_metrics rows written)")
    return elapsed


if __name__ == "__main__":
    run_etl()
