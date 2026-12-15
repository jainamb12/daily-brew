"""generate_data.py: grow the 4 sample orders to ~1,000 and the 2 sample tickets to ~150.

The sample rows are kept exactly as given (first in the files). Generated rows follow
simple, realistic rules instead of pure randomness, so the tool has real cases to show:
  - status follows the dates: an order ships 0.5–2 days after it is placed, takes 2–7 days
    in transit, and is only "delivered" if that date is before the data's end date;
  - ~7% of shipments are slow (8–15 days) and ~3% get stuck (never delivered), so the
    "shipped > 7 days ago, not delivered" flag has something to catch;
  - ~4% are returned to origin (RTO); some customers order many times, most once or twice;
  - tickets mostly come from customers whose latest order is recent, and ~10 customers
    send a follow-up, so the "more than 1 open ticket" flag fires.

Two columns are ADDED at the end of orders.csv (the given columns are unchanged):
  shipped_at, delivered_at. Without shipped_at, "shipped more than 7 days ago" can only be
  guessed from created_at. The 4 sample rows leave them blank; the tool then falls back to
  created_at and marks that flag "approx".

Deterministic: same --seed gives the same files.
Run:  python support_tool/generate_data.py   (writes support_tool/data/orders.csv and tickets.csv)
"""
import argparse
import csv
import os
import random
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

PRODUCTS = [("Cold Brew 6-pack", 540, 40), ("Hazelnut Cold Brew 6-pack", 600, 15),
            ("Beans 250g", 399, 25), ("Instant Coffee", 249, 20)]  # name, price, weight
COURIERS = [("Delhivery", "DL", 40), ("BlueDart", "BD", 25), ("XpressBees", "XB", 15),
            ("Ecom Express", "EE", 12), ("Shadowfax", "SF", 8)]
PINCODES = ["560034", "560102", "400050", "400076", "110017", "110085", "411038", "500081",
            "600040", "700091", "380015", "122002", "201301", "302017", "226010", "682024",
            "160017", "452010", "395007", "641004", "751024", "781006", "530017", "411014"]
FIRST = ("Aarav Vivaan Aditya Arjun Sai Reyansh Krishna Ishaan Rohan Kabir Ananya Diya Aadhya Saanvi "
         "Myra Ira Kavya Priya Neha Pooja Sneha Riya Tanvi Nikhil Rahul Karan Varun Siddharth Manish "
         "Deepak Sunita Lakshmi Meenakshi Farah Imran Zoya Ayesha Harpreet Gurpreet Simran Joseph "
         "Mary Anjali Shreya Divya Vikram Abhishek Pranav Yash Ritika Megha Nandini Tejas Omkar").split()
LAST_INITIALS = "A B C D G J K M N P R S T V".split()

WISMO = ["where is my order??", "Order kab aayega?", "It's been a week, still no delivery",
         "Tracking hasn't updated in 3 days", "Can you share the tracking link please?",
         "mera order abhi tak nahi aaya", "Need my cold brew before the weekend, any update?",
         "Hi, what's the status of my order?", "Courier says out for delivery since yesterday",
         "Please tell me when my coffee will arrive"]
DELIVERED_MSGS = ["App says delivered but I didn't get anything", "Got my order but one bottle was leaking",
                  "Delivered to the wrong flat I think, can you check?"]
RETURNED_MSGS = ["I never got my coffee, refund please", "Why was my order sent back? I was home",
                 "Courier returned my parcel, I want a refund"]
FOLLOW_UPS = ["Any update on this??", "Still waiting. This is the 2nd time I'm asking.",
              "Hello?? No reply yet", "Please reply, it's urgent"]
CHANNELS = [("whatsapp", 50), ("email", 25), ("phone", 15), ("instagram", 10)]

ORDER_COLS = ["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb",
              "pincode", "items", "total", "shipped_at", "delivered_at"]
TICKET_COLS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]


def pick(rng, weighted):
    return rng.choices([w[:-1] if len(w) > 2 else w[0] for w in weighted], [w[-1] for w in weighted])[0]


def random_between(rng, lo, hi):
    return (lo + timedelta(seconds=rng.uniform(0, max((hi - lo).total_seconds(), 0)))).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S") if dt else ""


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def make_customers(rng, n, taken_phones):
    customers = []
    while len(customers) < n:
        phone = str(rng.choice("6789")) + "".join(rng.choice("0123456789") for _ in range(9))
        if phone in taken_phones:
            continue
        taken_phones.add(phone)
        customers.append({"phone": phone, "name": f"{rng.choice(FIRST)} {rng.choice(LAST_INITIALS)}",
                          "pincode": rng.choice(PINCODES)})
    return customers


def make_order(rng, cust, created, end, used_awbs):
    n_items = rng.choices([1, 2, 3], [70, 24, 6])[0]
    names = []
    while len(names) < n_items:
        p = pick(rng, PRODUCTS)
        if p[0] not in [x[0] for x in names]:
            names.append(p)
    items, total = [], 0
    for name, price in names:
        qty = rng.choices([1, 2, 3], [75, 20, 5])[0]
        items.append(f"{name} x{qty}")
        total += price * qty

    shipped = created + timedelta(hours=rng.uniform(12, 48))
    kind = rng.choices(["normal", "slow", "stuck", "rto"], [87.5, 7, 1.5, 4])[0]
    transit = {"normal": rng.uniform(2, 7), "slow": rng.uniform(8, 15), "stuck": 999, "rto": rng.uniform(6, 12)}[kind]
    delivered = shipped + timedelta(days=transit)

    courier = awb = ""
    if shipped > end:
        status, shipped, delivered = "packed", None, None
    else:
        courier, prefix = pick(rng, COURIERS)
        while True:
            awb = prefix + str(rng.randint(100000, 999999))
            if awb not in used_awbs:
                used_awbs.add(awb)
                break
        if delivered > end:
            status, delivered = "shipped", None
        elif kind == "rto":
            status, delivered = "returned", None
        else:
            status = "delivered"
    return {"customer_phone": cust["phone"], "customer_name": cust["name"], "created_at": iso(created),
            "status": status, "courier": courier, "awb": awb, "pincode": cust["pincode"],
            "items": "; ".join(items), "total": total, "shipped_at": iso(shipped), "delivered_at": iso(delivered)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", type=int, default=1000)
    ap.add_argument("--tickets", type=int, default=150)
    ap.add_argument("--end", default="2026-12-15T20:00:00", help="latest timestamp in the data")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    end = datetime.fromisoformat(args.end)
    start = end - timedelta(days=90)

    seed_orders = read_csv(os.path.join(DATA, "seed_orders.csv"))
    seed_tickets = read_csv(os.path.join(DATA, "seed_tickets.csv"))
    for o in seed_orders:
        o.update(shipped_at="", delivered_at="")

    phones = {o["customer_phone"] for o in seed_orders}
    used_awbs = {o["awb"] for o in seed_orders if o["awb"]}
    customers = make_customers(rng, 420, phones)
    # A few loyal customers order a lot, most order once or twice.
    # Capped: an uncapped Pareto gave one customer 64 orders in 90 days, which is not believable.
    weights = [min(rng.paretovariate(2.0), 6.0) for _ in customers]

    generated = []
    for _ in range(args.orders - len(seed_orders)):
        cust = rng.choices(customers, weights)[0]
        created = start + timedelta(seconds=rng.uniform(0, (end - start).total_seconds()))
        created = created.replace(microsecond=0)
        generated.append(make_order(rng, cust, created, end, used_awbs))

    # Order IDs follow time: orders before the samples get IDs below DB10231, later ones from DB10235.
    generated.sort(key=lambda o: o["created_at"])
    first_seed = min(o["created_at"] for o in seed_orders)
    before = [o for o in generated if o["created_at"] < first_seed]
    after = [o for o in generated if o["created_at"] >= first_seed]
    for i, o in enumerate(before):
        o["order_id"] = f"DB{10231 - len(before) + i}"
    for i, o in enumerate(after):
        o["order_id"] = f"DB{10235 + i}"
    orders = seed_orders + generated

    # Tickets: mostly from customers with a recent order.
    latest = {}
    for o in orders:
        if o["customer_phone"] not in latest or o["created_at"] > latest[o["customer_phone"]]["created_at"]:
            latest[o["customer_phone"]] = o
    recent_cutoff = iso(end - timedelta(days=30))
    candidates = [o for o in latest.values() if o["created_at"] >= recent_cutoff
                  and o["customer_phone"] not in {t["customer_phone"] for t in seed_tickets}]
    rng.shuffle(candidates)

    tickets = []
    n_new = args.tickets - len(seed_tickets)
    n_followups, n_unknown = 10, 3
    for o in candidates[: n_new - n_followups - n_unknown]:
        last_event = max(o["created_at"], o["shipped_at"], o["delivered_at"])
        # Somewhere between the order's last event and the end of the data (never after it,
        # and not all piled up on the end timestamp).
        lo = datetime.fromisoformat(last_event) + timedelta(hours=1)
        t_created = random_between(rng, min(lo, end - timedelta(minutes=30)), end)
        msg = {"delivered": DELIVERED_MSGS, "returned": RETURNED_MSGS}.get(o["status"], WISMO)
        stuck = o["status"] == "shipped" and o["shipped_at"] < iso(end - timedelta(days=7))
        tickets.append({"customer_phone": o["customer_phone"], "created_at": iso(t_created),
                        "channel": pick(rng, CHANNELS), "message": rng.choice(msg),
                        # Older tickets are more likely to be closed already; stuck shipments stay open.
                        "status": "open" if stuck or rng.random() < 0.6 else "closed"})
    # Follow-ups: same customer, a later open ticket, so they have 2 open tickets.
    for t in rng.sample([t for t in tickets if t["status"] == "open"], n_followups):
        first = datetime.fromisoformat(t["created_at"])
        later = random_between(rng, first, min(first + timedelta(hours=30), end))
        tickets.append({**t, "created_at": iso(later), "message": rng.choice(FOLLOW_UPS),
                        "channel": t["channel"]})
    # Tickets from numbers with no orders (customer wrote from another phone).
    for phone in [c["phone"] for c in make_customers(rng, n_unknown, phones)]:
        tickets.append({"customer_phone": phone, "created_at": iso(end - timedelta(hours=rng.uniform(1, 72))),
                        "channel": "whatsapp", "message": "hi where is my order", "status": "open"})

    tickets.sort(key=lambda t: t["created_at"])
    for i, t in enumerate(tickets):
        t["ticket_id"] = f"T{503 + i}"
    tickets = seed_tickets + tickets

    with open(os.path.join(DATA, "orders.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ORDER_COLS)
        w.writeheader()
        w.writerows(orders)
    with open(os.path.join(DATA, "tickets.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, TICKET_COLS)
        w.writeheader()
        w.writerows(tickets)
    statuses = {}
    for o in orders:
        statuses[o["status"]] = statuses.get(o["status"], 0) + 1
    print(f"orders.csv: {len(orders)} rows {statuses}")
    print(f"tickets.csv: {len(tickets)} rows, open={sum(t['status'] == 'open' for t in tickets)}")


if __name__ == "__main__":
    main()
