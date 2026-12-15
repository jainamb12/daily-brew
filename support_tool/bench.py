"""bench.py: would search still be fast with 1 lakh orders? Measure it.

Builds a throwaway in-memory SQLite DB with 100,000 synthetic orders (same schema as db.py),
then times 500 random lookups by phone, order ID and AWB, first WITHOUT the secondary
indexes and then WITH them, and prints SQLite's query plan for each.

Run:  python support_tool/bench.py [--orders 100000]
"""
import argparse
import random
import sqlite3
import time

import db

QUERIES = {
    "phone (all orders, newest first)": "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
    "order ID": "SELECT * FROM orders WHERE order_id = ?",
    "AWB": "SELECT * FROM orders WHERE awb = ?",
}


def build(n, with_indexes):
    rng = random.Random(1)
    conn = sqlite3.connect(":memory:")
    schema = db.SCHEMA if with_indexes else "\n".join(
        line for line in db.SCHEMA.splitlines() if not line.startswith("CREATE INDEX"))
    conn.executescript(schema)
    phones = [str(rng.randint(6000000000, 9999999999)) for _ in range(n // 3)]
    rows = []
    for i in range(n):
        rows.append((f"DB{100000 + i}", rng.choice(phones), "Test User", f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}T10:00:00",
                     "delivered", "Delhivery", f"DL{1000000 + i}", "560034", "Cold Brew 6-pack x1", 540, None, None))
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    return conn, phones


def time_queries(conn, phones, n, runs=500):
    rng = random.Random(2)
    args = {
        "phone (all orders, newest first)": [rng.choice(phones) for _ in range(runs)],
        "order ID": [f"DB{100000 + rng.randrange(n)}" for _ in range(runs)],
        "AWB": [f"DL{1000000 + rng.randrange(n)}" for _ in range(runs)],
    }
    out = {}
    for name, sql in QUERIES.items():
        start = time.perf_counter()
        for a in args[name]:
            conn.execute(sql, (a,)).fetchall()
        ms = (time.perf_counter() - start) / runs * 1000
        plan = " | ".join(r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + sql, (args[name][0],)))
        out[name] = (ms, plan)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", type=int, default=100_000)
    n = ap.parse_args().orders
    print(f"{n:,} orders, avg time per lookup over 500 random lookups\n")
    print(f"| Lookup | No index (ms) | With index (ms) | Plan with index |\n|---|---|---|---|")
    without = time_queries(*build(n, False), n)
    with_ = time_queries(*build(n, True), n)
    for name in QUERIES:
        print(f"| {name} | {without[name][0]:.3f} | {with_[name][0]:.3f} | {with_[name][1]} |")
    print("\nPlans without index:")
    for name in QUERIES:
        print(f"  {name}: {without[name][1]}")


if __name__ == "__main__":
    main()
