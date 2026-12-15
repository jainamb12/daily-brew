"""server.py: the "Where is my order?" web tool. Standard library only.

Run:   python support_tool/server.py            -> http://127.0.0.1:8000
       python support_tool/server.py --rebuild  -> reload the CSVs into SQLite first (drops saved replies)
       AS_OF=2026-12-16T10:00:00 python support_tool/server.py   -> pretend "now" is that time (for demos)

Binds to 127.0.0.1 only: this is an internal tool with customer phone numbers and no login,
so it must not be reachable from other machines on the network.

API (all JSON):
  GET  /api/search?q=<phone | order ID | AWB>
  GET  /api/tickets          open tickets + latest order + flags + suggested reply
  GET  /api/flags            stuck shipments and customers with >1 open ticket
  POST /api/tickets/<id>/reply   body {"reply": "..."} -> saves the edited reply, marks the ticket replied
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import db

STATIC = os.path.join(db.HERE, "static")


def as_of(params):
    value = params.get("as_of", [None])[0] or os.environ.get("AS_OF") or db.now_iso()
    return datetime.fromisoformat(value).isoformat()  # raises ValueError on junk -> 400


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        if url.path in ("/", "/index.html"):
            with open(os.path.join(STATIC, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        try:
            now = as_of(params)
        except ValueError:
            return self._send(400, {"error": "as_of must be an ISO date like 2026-12-16T10:00:00"})
        conn = db.connect()
        try:
            if url.path == "/api/search":
                result = db.search(conn, params.get("q", [""])[0], now)
                return self._send(404 if "error" in result else 200, result)
            if url.path == "/api/tickets":
                return self._send(200, {"as_of": now, "tickets": db.open_tickets(conn, now)})
            if url.path == "/api/flags":
                return self._send(200, {"as_of": now, "stuck_orders": db.stuck_orders(conn, now),
                                        "multi_ticket_customers": db.multi_ticket_customers(conn)})
            return self._send(404, {"error": "not found"})
        finally:
            conn.close()

    def do_POST(self):
        m = re.fullmatch(r"/api/tickets/([A-Za-z0-9]+)/reply", urlparse(self.path).path)
        if not m:
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > 20_000:
            return self._send(413, {"error": "reply too long"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "invalid JSON"})
        conn = db.connect()
        try:
            db.save_reply(conn, m.group(1), body.get("reply"))
            return self._send(200, {"ok": True, "ticket_id": m.group(1)})
        except ValueError as e:
            return self._send(409, {"error": str(e)})
        finally:
            conn.close()

    def log_message(self, fmt, *args):  # quieter console: one short line per request
        sys.stderr.write(f"{self.command} {self.path} -> {args[1] if len(args) > 1 else ''}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--rebuild", action="store_true", help="reload CSVs into SQLite (drops saved replies)")
    args = ap.parse_args()
    if args.rebuild or not os.path.exists(db.DB_PATH):
        n_orders, n_tickets = db.build()
        print(f"Built {db.DB_PATH}: {n_orders} orders, {n_tickets} tickets")
    print(f"Support tool on http://127.0.0.1:{args.port}  (as of: {os.environ.get('AS_OF') or 'now'})")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
