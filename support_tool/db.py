"""db.py: SQLite storage and every query the support tool needs.

Why SQLite: it ships with Python (zero setup), it is a real database with real B-tree
indexes (so the same code holds up at 1 lakh orders, see bench.py), and support agents
editing replies need writes, which CSV files do not handle safely.

Indexes (each one matches a query below):
  orders(order_id)                    PRIMARY KEY       -> search by order ID
  orders(customer_phone, created_at)  idx_orders_phone  -> all orders of a customer, newest first, no sort step
  orders(awb)                         idx_orders_awb    -> search by AWB
  orders(status, shipped_at)          idx_orders_status -> "shipped > 7 days and not delivered" flag
  tickets(status, customer_phone)     idx_tickets_open  -> open tickets, and customers with >1 open ticket
"""
import csv
import os
import re
import sqlite3
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
DB_PATH = os.path.join(DATA, "support.db")

STUCK_AFTER_DAYS = 7   # assignment: "shipped more than 7 days ago and still not delivered"
PACKED_AFTER_DAYS = 3  # our own extra flag: KB promises shipping in 1-2 business days

SCHEMA = """
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS tickets;
CREATE TABLE orders (
    order_id       TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    customer_name  TEXT,
    created_at     TEXT NOT NULL,          -- ISO 8601, so string order == time order
    status         TEXT NOT NULL CHECK (status IN ('packed','shipped','delivered','returned')),
    courier        TEXT,
    awb            TEXT,
    pincode        TEXT,
    items          TEXT,
    total          INTEGER,
    shipped_at     TEXT,                   -- NULL for the 4 sample rows (not in the given data)
    delivered_at   TEXT
);
CREATE TABLE tickets (
    ticket_id      TEXT PRIMARY KEY,
    customer_phone TEXT NOT NULL,
    created_at     TEXT NOT NULL,
    channel        TEXT,
    message        TEXT,
    status         TEXT NOT NULL,          -- open | closed | replied
    sent_reply     TEXT,
    replied_at     TEXT
);
CREATE INDEX idx_orders_phone  ON orders(customer_phone, created_at);
CREATE INDEX idx_orders_awb    ON orders(awb);
CREATE INDEX idx_orders_status ON orders(status, shipped_at);
CREATE INDEX idx_tickets_open  ON tickets(status, customer_phone);
"""


def build(db_path=DB_PATH, orders_csv=None, tickets_csv=None):
    orders_csv = orders_csv or os.path.join(DATA, "orders.csv")
    tickets_csv = tickets_csv or os.path.join(DATA, "tickets.csv")
    if not os.path.exists(orders_csv):
        raise SystemExit(f"{orders_csv} not found. Run: python support_tool/generate_data.py")
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    with open(orders_csv, encoding="utf-8", newline="") as f:
        rows = [{k: (v or None) for k, v in r.items()} for r in csv.DictReader(f)]  # "" -> NULL
    conn.executemany("""INSERT INTO orders VALUES (:order_id, :customer_phone, :customer_name, :created_at,
        :status, :courier, :awb, :pincode, :items, :total, :shipped_at, :delivered_at)""",
                     [{"shipped_at": None, "delivered_at": None, **r} for r in rows])
    with open(tickets_csv, encoding="utf-8", newline="") as f:
        trows = [{k: (v or None) for k, v in r.items()} for r in csv.DictReader(f)]
    conn.executemany("""INSERT INTO tickets (ticket_id, customer_phone, created_at, channel, message, status)
        VALUES (:ticket_id, :customer_phone, :created_at, :channel, :message, :status)""", trows)
    conn.commit()
    conn.close()
    return len(rows), len(trows)


def connect(db_path=DB_PATH):
    if not os.path.exists(db_path):
        build(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()


def _minus_days(as_of, days):
    return (datetime.fromisoformat(as_of) - timedelta(days=days)).isoformat()


# ---------- flags ----------

def order_flags(order, as_of):
    """Flags for one order row (dict). 'approx' = shipped_at unknown, created_at used instead."""
    flags = []
    if order["status"] == "shipped":
        ref = order["shipped_at"] or order["created_at"]
        if ref < _minus_days(as_of, STUCK_AFTER_DAYS):
            days = (datetime.fromisoformat(as_of) - datetime.fromisoformat(ref)).days
            flags.append({"code": "stuck", "label": f"Shipped {days} days ago, not delivered"
                          + (" (approx: no ship date, using order date)" if not order["shipped_at"] else "")})
    if order["status"] == "packed" and order["created_at"] < _minus_days(as_of, PACKED_AFTER_DAYS):
        days = (datetime.fromisoformat(as_of) - datetime.fromisoformat(order["created_at"])).days
        flags.append({"code": "slow_pack", "label": f"Packed {days} days ago, not shipped yet"})
    return flags


def stuck_orders(conn, as_of):
    rows = conn.execute("""
        SELECT * FROM orders
        WHERE status = 'shipped' AND COALESCE(shipped_at, created_at) < ?
        ORDER BY COALESCE(shipped_at, created_at)""", (_minus_days(as_of, STUCK_AFTER_DAYS),)).fetchall()
    return [{**dict(r), "flags": order_flags(dict(r), as_of)} for r in rows]


def multi_ticket_customers(conn):
    rows = conn.execute("""
        SELECT t.customer_phone, COUNT(*) AS open_tickets, GROUP_CONCAT(t.ticket_id, ', ') AS ticket_ids,
               (SELECT customer_name FROM orders o WHERE o.customer_phone = t.customer_phone LIMIT 1) AS customer_name
        FROM tickets t WHERE t.status = 'open'
        GROUP BY t.customer_phone HAVING COUNT(*) > 1
        ORDER BY open_tickets DESC, t.customer_phone""").fetchall()
    return [dict(r) for r in rows]


# ---------- search ----------

def normalize_phone(text):
    digits = re.sub(r"\D", "", text)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else None


def search(conn, query, as_of):
    """Look up by phone, order ID or AWB; return that customer's orders, newest first."""
    q = (query or "").strip()
    if not q:
        return {"error": "Type a phone number, order ID (DB...) or AWB."}
    phone, matched_by = None, None
    if re.fullmatch(r"[\d\s+\-()]+", q):
        phone, matched_by = normalize_phone(q), "phone"
        if not phone:
            return {"error": f"'{q}' is not a 10-digit Indian mobile number."}
    else:
        key = q.upper().replace(" ", "")
        row = conn.execute("SELECT customer_phone FROM orders WHERE order_id = ?", (key,)).fetchone()
        matched_by = "order_id"
        if not row:
            row = conn.execute("SELECT customer_phone FROM orders WHERE awb = ?", (key,)).fetchone()
            matched_by = "awb"
        if not row:
            return {"error": f"No order or AWB matches '{q}'."}
        phone = row["customer_phone"]

    orders = [dict(r) for r in conn.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC", (phone,))]
    if not orders:
        return {"error": f"No orders for phone {phone}."}
    tickets = [dict(r) for r in conn.execute(
        "SELECT * FROM tickets WHERE customer_phone = ? ORDER BY created_at DESC", (phone,))]
    for o in orders:
        o["flags"] = order_flags(o, as_of)
    return {"matched_by": matched_by, "query": q, "phone": phone, "customer_name": orders[0]["customer_name"],
            "orders": orders, "tickets": tickets}


# ---------- tickets ----------

def open_tickets(conn, as_of):
    from replies import suggest_reply  # local import keeps db.py usable on its own
    multi = {r["customer_phone"]: r["open_tickets"] for r in multi_ticket_customers(conn)}
    out = []
    rows = [dict(t) for t in conn.execute("SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at")]
    # A follow-up ("any update??") has no detail on its own, so the reply looks at all of the
    # customer's open messages together (e.g. an earlier "bottle was leaking").
    thread = {}
    for t in rows:
        thread.setdefault(t["customer_phone"], []).append(t["message"] or "")
    for t in rows:
        latest = conn.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                              (t["customer_phone"],)).fetchone()
        latest = dict(latest) if latest else None
        flags = order_flags(latest, as_of) if latest else []
        if t["customer_phone"] in multi:
            flags.append({"code": "multi_ticket", "label": f"{multi[t['customer_phone']]} open tickets from this customer"})
        out.append({"ticket": t, "latest_order": latest, "flags": flags,
                    "suggested_reply": suggest_reply({**t, "message": " / ".join(thread[t["customer_phone"]])},
                                                     latest, as_of)})
    return out


def save_reply(conn, ticket_id, reply):
    """Store the (possibly edited) reply and mark the ticket replied. Does not message anyone."""
    reply = (reply or "").strip()
    if not reply:
        raise ValueError("Reply is empty.")
    cur = conn.execute("UPDATE tickets SET sent_reply = ?, replied_at = ?, status = 'replied' "
                       "WHERE ticket_id = ? AND status = 'open'", (reply, now_iso(), ticket_id))
    conn.commit()
    if cur.rowcount == 0:
        raise ValueError(f"Ticket {ticket_id} is not open (or does not exist).")
