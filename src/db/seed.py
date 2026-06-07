"""Mock retail database: schema + seed data + a tiny access layer.

This stands in for the customer's real systems (OMS, inventory, CRM). In a
production deployment these would be live integrations (e.g. Salesforce,
an order management API, a warehouse inventory service). The agent tools call
this module exactly the way they would call a real backend, so swapping in a
real integration is a localized change.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from ..config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    locale      TEXT NOT NULL DEFAULT 'en',
    tier        TEXT NOT NULL DEFAULT 'standard'
);

CREATE TABLE IF NOT EXISTS products (
    sku         TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    price_usd   REAL NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory (
    sku        TEXT NOT NULL,
    warehouse  TEXT NOT NULL,
    quantity   INTEGER NOT NULL,
    PRIMARY KEY (sku, warehouse),
    FOREIGN KEY (sku) REFERENCES products(sku)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id     TEXT PRIMARY KEY,
    customer_id  TEXT NOT NULL,
    status       TEXT NOT NULL,
    placed_at    TEXT NOT NULL,
    eta          TEXT,
    carrier      TEXT,
    tracking_no  TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id  TEXT NOT NULL,
    sku       TEXT NOT NULL,
    quantity  INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (sku) REFERENCES products(sku)
);
"""

CUSTOMERS = [
    ("CUST-1001", "Maria Garcia", "maria@example.com", "es", "gold"),
    ("CUST-1002", "Kenji Tanaka", "kenji@example.com", "ja", "standard"),
    ("CUST-1003", "Lena Fischer", "lena@example.com", "de", "standard"),
]

PRODUCTS = [
    ("SKU-AERO-01", "Aero Running Shoe", "footwear", 129.99,
     "Lightweight road-running shoe with responsive foam midsole."),
    ("SKU-TREK-02", "Trek 30L Backpack", "bags", 89.50,
     "Weather-resistant 30-litre hiking backpack with hydration sleeve."),
    ("SKU-LUME-03", "Lume Wireless Earbuds", "electronics", 149.00,
     "Noise-cancelling earbuds with 8-hour battery and wireless charging."),
    ("SKU-WARM-04", "Warmth Merino Jacket", "apparel", 199.00,
     "Mid-weight merino wool jacket, machine washable, unisex sizing."),
]

INVENTORY = [
    ("SKU-AERO-01", "EU-FRANKFURT", 42),
    ("SKU-AERO-01", "US-DALLAS", 8),
    ("SKU-TREK-02", "EU-FRANKFURT", 0),
    ("SKU-TREK-02", "US-DALLAS", 15),
    ("SKU-LUME-03", "EU-FRANKFURT", 120),
    ("SKU-WARM-04", "EU-FRANKFURT", 3),
    ("SKU-WARM-04", "APAC-TOKYO", 27),
]

ORDERS = [
    ("ORD-50001", "CUST-1001", "shipped", "2025-05-30", "2025-06-09",
     "DHL", "DHL-9923-AERO"),
    ("ORD-50002", "CUST-1002", "processing", "2025-06-04", "2025-06-12",
     None, None),
    ("ORD-50003", "CUST-1003", "delivered", "2025-05-18", "2025-05-22",
     "UPS", "UPS-1187-WARM"),
]

ORDER_ITEMS = [
    ("ORD-50001", "SKU-AERO-01", 1),
    ("ORD-50001", "SKU-LUME-03", 2),
    ("ORD-50002", "SKU-TREK-02", 1),
    ("ORD-50003", "SKU-WARM-04", 1),
]


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row access by column name."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def seed(reset: bool = True) -> None:
    """Create the schema and load deterministic seed data."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        cur = conn.cursor()
        if reset:
            for table in ("order_items", "orders", "inventory",
                          "products", "customers"):
                cur.execute(f"DROP TABLE IF EXISTS {table}")
        cur.executescript(SCHEMA)
        cur.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?)", CUSTOMERS)
        cur.executemany(
            "INSERT INTO products VALUES (?, ?, ?, ?, ?)", PRODUCTS)
        cur.executemany(
            "INSERT INTO inventory VALUES (?, ?, ?)", INVENTORY)
        cur.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", ORDERS)
        cur.executemany(
            "INSERT INTO order_items VALUES (?, ?, ?)", ORDER_ITEMS)
        conn.commit()


if __name__ == "__main__":
    seed()
    print(f"Seeded mock retail database at {DB_PATH}")
