"""Pure data-access functions over the mock retail database.

These contain no LLM/agent dependencies so they can be unit-tested directly and
swapped for real API calls later. The agent-facing tool wrappers in
``src/tools/agent_tools.py`` simply call into here.
"""

from __future__ import annotations

from typing import Any

from ..db.seed import get_connection


def lookup_order(order_id: str) -> dict[str, Any]:
    """Return order status, ETA, tracking, and line items for an order id."""
    with get_connection() as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        if order is None:
            return {"found": False, "order_id": order_id}

        items = conn.execute(
            """
            SELECT oi.sku, oi.quantity, p.name
            FROM order_items oi JOIN products p ON p.sku = oi.sku
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()

    return {
        "found": True,
        "order_id": order["order_id"],
        "customer_id": order["customer_id"],
        "status": order["status"],
        "placed_at": order["placed_at"],
        "eta": order["eta"],
        "carrier": order["carrier"],
        "tracking_no": order["tracking_no"],
        "items": [
            {"sku": r["sku"], "name": r["name"], "quantity": r["quantity"]}
            for r in items
        ],
    }


def list_orders_for_customer(customer_id: str) -> dict[str, Any]:
    """Return all orders belonging to a customer."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT order_id, status, placed_at, eta "
            "FROM orders WHERE customer_id = ? ORDER BY placed_at DESC",
            (customer_id,),
        ).fetchall()
    return {
        "customer_id": customer_id,
        "orders": [dict(r) for r in rows],
        "count": len(rows),
    }


def check_inventory(sku: str) -> dict[str, Any]:
    """Return per-warehouse stock and total availability for a SKU."""
    with get_connection() as conn:
        product = conn.execute(
            "SELECT * FROM products WHERE sku = ?", (sku,)
        ).fetchone()
        if product is None:
            return {"found": False, "sku": sku}
        rows = conn.execute(
            "SELECT warehouse, quantity FROM inventory WHERE sku = ?", (sku,)
        ).fetchall()

    total = sum(r["quantity"] for r in rows)
    return {
        "found": True,
        "sku": sku,
        "name": product["name"],
        "price_usd": product["price_usd"],
        "total_available": total,
        "in_stock": total > 0,
        "by_warehouse": [dict(r) for r in rows],
    }


def search_products(query: str) -> dict[str, Any]:
    """Case-insensitive search over product name, category, and description."""
    like = f"%{query.lower()}%"
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT sku, name, category, price_usd, description
            FROM products
            WHERE lower(name) LIKE ?
               OR lower(category) LIKE ?
               OR lower(description) LIKE ?
            """,
            (like, like, like),
        ).fetchall()
    return {"query": query, "results": [dict(r) for r in rows],
            "count": len(rows)}


def get_product(sku: str) -> dict[str, Any]:
    """Return full product detail for a SKU."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM products WHERE sku = ?", (sku,)
        ).fetchone()
    return dict(row) if row else {"found": False, "sku": sku}
