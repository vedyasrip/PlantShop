from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "plants_temp.sqlite"
PORT = 8000

PLANTS = [
    (1, "Monstera Deliciosa", 34.00, "Bright indirect light", "Medium nursery pot", "https://images.unsplash.com/photo-1614594975525-e45190c55d0b?auto=format&fit=crop&w=900&q=80"),
    (2, "Snake Plant", 22.00, "Low to bright light", "Tall ceramic pot", "https://images.unsplash.com/photo-1593691509543-c55fb32d8de5?auto=format&fit=crop&w=900&q=80"),
    (3, "Fiddle Leaf Fig", 58.00, "Bright filtered light", "Large floor plant", "https://images.unsplash.com/photo-1598880940080-ff9a29891b85?auto=format&fit=crop&w=900&q=80"),
    (4, "Pilea Peperomioides", 18.00, "Soft indirect light", "Tabletop planter", "https://images.unsplash.com/photo-1604762524889-3e2fcc145683?auto=format&fit=crop&w=900&q=80"),
    (5, "ZZ Plant", 28.00, "Low-light friendly", "Matte black pot", "https://images.unsplash.com/photo-1632207691143-643e2a9a9361?auto=format&fit=crop&w=900&q=80"),
    (6, "Calathea Orbifolia", 31.00, "Medium indirect light", "Humidity-loving pot", "https://images.unsplash.com/photo-1617103996702-96ff29b1c467?auto=format&fit=crop&w=900&q=80"),
]


def connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    with connect() as db:
        db.execute("DROP TABLE IF EXISTS plants")
        db.execute("DROP TABLE IF EXISTS orders")
        db.execute(
            """
            CREATE TABLE plants (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                light TEXT NOT NULL,
                size TEXT NOT NULL,
                image_url TEXT NOT NULL
            )
            """
        )
        db.execute(
            """
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_ids TEXT NOT NULL,
                total REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        db.executemany(
            "INSERT INTO plants (id, name, price, light, size, image_url) VALUES (?, ?, ?, ?, ?, ?)",
            PLANTS,
        )


class PlantShopHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.path = "/home.html"
            return super().do_GET()
        if path == "/api/plants":
            with connect() as db:
                db.row_factory = sqlite3.Row
                rows = db.execute("SELECT * FROM plants ORDER BY id").fetchall()
            return self.send_json([dict(row) for row in rows])
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/checkout":
            return self.send_json({"error": "Not found"}, 404)

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            item_ids = [int(item) for item in payload.get("items", [])]
        except (ValueError, TypeError, json.JSONDecodeError):
            return self.send_json({"error": "Invalid checkout payload"}, 400)

        if not item_ids:
            return self.send_json({"error": "Cart is empty"}, 400)

        placeholders = ",".join("?" for _ in item_ids)
        with connect() as db:
            rows = db.execute(f"SELECT id, price FROM plants WHERE id IN ({placeholders})", item_ids).fetchall()
            prices = {row[0]: row[1] for row in rows}
            if any(item_id not in prices for item_id in item_ids):
                return self.send_json({"error": "One or more plants are unavailable"}, 400)
            total = sum(prices[item_id] for item_id in item_ids)
            cursor = db.execute(
                "INSERT INTO orders (item_ids, total) VALUES (?, ?)",
                (json.dumps(item_ids), total),
            )
        return self.send_json({"order_id": cursor.lastrowid, "total": round(total, 2)})


if __name__ == "__main__":
    init_db()
    server = ThreadingHTTPServer(("localhost", PORT), PlantShopHandler)
    print(f"Plant shop running at http://localhost:{PORT}")
    print(f"Temporary SQLite database: {DB_PATH}")
    server.serve_forever()
