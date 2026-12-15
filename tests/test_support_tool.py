"""Tests for the support tool, on the 4 given sample orders + 2 sample tickets (known answers).

Run from the repo root:  python -m unittest discover tests
"""
import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "support_tool"))
import db  # noqa: E402
from replies import suggest_reply  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "support_tool", "data")
AS_OF = "2026-11-27T10:00:00"  # the day after the sample tickets


class SampleDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.tmp.name, "t.db")
        db.build(cls.db_path, os.path.join(DATA, "seed_orders.csv"), os.path.join(DATA, "seed_tickets.csv"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.conn = db.connect(self.db_path)

    def tearDown(self):
        self.conn.close()

    # --- search ---
    def test_search_by_phone_newest_first(self):
        r = db.search(self.conn, "9876500011", AS_OF)
        self.assertEqual([o["order_id"] for o in r["orders"]], ["DB10233", "DB10231"])
        self.assertEqual(r["matched_by"], "phone")

    def test_search_phone_formats(self):
        for q in ["+91 98765 00011", "098765-00011", "919876500011"]:
            self.assertEqual(db.search(self.conn, q, AS_OF)["phone"], "9876500011", q)

    def test_search_by_order_id_returns_all_customer_orders(self):
        r = db.search(self.conn, "db10231", AS_OF)  # lower case on purpose
        self.assertEqual(r["matched_by"], "order_id")
        self.assertEqual(len(r["orders"]), 2)

    def test_search_by_awb(self):
        r = db.search(self.conn, "DL883355", AS_OF)
        self.assertEqual((r["matched_by"], r["customer_name"]), ("awb", "Meera S"))

    def test_search_not_found_and_bad_phone(self):
        self.assertIn("error", db.search(self.conn, "DB99999", AS_OF))
        self.assertIn("error", db.search(self.conn, "12345", AS_OF))
        self.assertIn("error", db.search(self.conn, "", AS_OF))

    # --- flags ---
    def test_stuck_flag_uses_7_days(self):
        # DB10231 has no shipped_at, so created_at (20 Nov 10:12) is used: 7 days later it is not yet stuck...
        self.assertEqual(db.stuck_orders(self.conn, "2026-11-27T10:00:00"), [])
        # ...a few hours later it is, and the flag says it is approximate.
        stuck = db.stuck_orders(self.conn, "2026-11-27T11:00:00")
        self.assertEqual([o["order_id"] for o in stuck], ["DB10231"])
        self.assertIn("approx", stuck[0]["flags"][0]["label"])

    def test_delivered_and_returned_never_stuck(self):
        ids = [o["order_id"] for o in db.stuck_orders(self.conn, "2027-06-01T00:00:00")]
        self.assertEqual(ids, ["DB10231"])

    def test_multi_ticket_customers(self):
        self.assertEqual(db.multi_ticket_customers(self.conn), [])  # sample: 1 ticket each

    # --- tickets + replies ---
    def test_open_tickets_use_latest_order(self):
        by_id = {t["ticket"]["ticket_id"]: t for t in db.open_tickets(self.conn, AS_OF)}
        self.assertEqual(by_id["T501"]["latest_order"]["order_id"], "DB10233")  # packed, newest
        self.assertIn("packed", by_id["T501"]["suggested_reply"]["text"])
        self.assertIn("refund ₹540", by_id["T502"]["suggested_reply"]["text"])   # returned

    def test_reply_templates_per_status(self):
        base = {"order_id": "DB1", "customer_name": "Asha R", "courier": "Delhivery", "awb": "DL1",
                "pincode": "560034", "items": "x", "total": 540, "created_at": "2026-11-20T10:00:00",
                "shipped_at": "2026-11-21T10:00:00", "delivered_at": "2026-11-24T10:00:00"}
        t = {"message": "where is my order"}
        cases = {"packed": "packed", "shipped": "AWB DL1", "delivered": "delivered on 24 Nov", "returned": "refund"}
        for status, expected in cases.items():
            text = suggest_reply(t, {**base, "status": status}, "2026-11-22T10:00:00")["text"]
            self.assertIn(expected, text, status)
        self.assertIn("escalation", suggest_reply(t, {**base, "status": "shipped"}, "2026-12-05T10:00:00")["text"])
        self.assertIn("photo", suggest_reply({"message": "bottle leaking"}, {**base, "status": "delivered"}, "2026-11-25")["text"])
        self.assertIn("couldn't find an order", suggest_reply(t, None, AS_OF)["text"])

    def test_save_reply_once(self):
        db.save_reply(self.conn, "T502", "Edited by agent")
        row = self.conn.execute("SELECT status, sent_reply FROM tickets WHERE ticket_id='T502'").fetchone()
        self.assertEqual(tuple(row), ("replied", "Edited by agent"))
        with self.assertRaises(ValueError):
            db.save_reply(self.conn, "T502", "again")  # no longer open
        with self.assertRaises(ValueError):
            db.save_reply(self.conn, "T501", "   ")     # empty


class GeneratedDataTest(unittest.TestCase):
    """Checks on the ~1,000-row file, if it has been generated."""

    def setUp(self):
        path = os.path.join(DATA, "orders.csv")
        if not os.path.exists(path):
            self.skipTest("run support_tool/generate_data.py first")
        with open(path, encoding="utf-8") as f:
            self.orders = list(csv.DictReader(f))

    def test_size_keys_and_seed_rows(self):
        self.assertGreaterEqual(len(self.orders), 1000)
        ids = [o["order_id"] for o in self.orders]
        self.assertEqual(len(ids), len(set(ids)))
        awbs = [o["awb"] for o in self.orders if o["awb"]]
        self.assertEqual(len(awbs), len(set(awbs)))
        self.assertEqual(ids[:4], ["DB10231", "DB10232", "DB10233", "DB10234"])

    def test_status_matches_dates(self):
        for o in self.orders[4:]:
            if o["status"] == "packed":
                self.assertEqual((o["courier"], o["shipped_at"]), ("", ""))
            if o["status"] == "delivered":
                self.assertTrue(o["shipped_at"] < o["delivered_at"])
            if o["status"] in ("shipped", "delivered", "returned"):
                self.assertTrue(o["created_at"] < o["shipped_at"] and o["awb"])


if __name__ == "__main__":
    unittest.main()
