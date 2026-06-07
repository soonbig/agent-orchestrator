"""Function tools exposed to the agents.

Each tool is a thin, typed wrapper around ``retail_service``. The docstrings
matter: the model uses them to decide when to call each tool, so they read like
an API contract. Tools also receive the shared ``SessionContext`` so they can
record/scope behaviour per conversation.
"""

from __future__ import annotations

import uuid

from agents import RunContextWrapper, function_tool

from ..context import SessionContext
from . import retail_service


@function_tool
def get_order_status(
    ctx: RunContextWrapper[SessionContext], order_id: str
) -> dict:
    """Look up the status, ETA, carrier, tracking number, and line items for a
    specific order id (format: ORD-NNNNN). Use this when a customer asks where
    their order is or about delivery timing."""
    return retail_service.lookup_order(order_id.strip().upper())


@function_tool
def list_customer_orders(
    ctx: RunContextWrapper[SessionContext], customer_id: str
) -> dict:
    """List every order for a customer id (format: CUST-NNNN). Use this when a
    customer asks about their order history or 'my recent orders'."""
    return retail_service.list_orders_for_customer(customer_id.strip().upper())


@function_tool
def check_stock(ctx: RunContextWrapper[SessionContext], sku: str) -> dict:
    """Check real-time inventory for a product SKU across all warehouses and
    return total availability. Use this when a customer asks if an item is in
    stock or when it will be available."""
    return retail_service.check_inventory(sku.strip().upper())


@function_tool
def find_products(ctx: RunContextWrapper[SessionContext], query: str) -> dict:
    """Search the product catalogue by keyword (name, category, or
    description). Use this to help a customer discover products."""
    return retail_service.search_products(query)


@function_tool
def get_product_details(
    ctx: RunContextWrapper[SessionContext], sku: str
) -> dict:
    """Return full detail (name, category, price, description) for a product
    SKU. Use this after finding a product the customer is interested in."""
    return retail_service.get_product(sku.strip().upper())


@function_tool
def create_support_ticket(
    ctx: RunContextWrapper[SessionContext],
    reason: str,
    summary: str,
    priority: str = "normal",
) -> dict:
    """Create a human-escalation ticket and queue the conversation for a live
    agent. Call this ONLY when the issue cannot be resolved by automation (e.g.
    refunds/disputes, repeated failures, explicit request for a human, or
    sensitive complaints). Provide a short ``reason`` and a ``summary`` of the
    conversation so the human agent has full context and the customer does not
    need to repeat themselves. ``priority`` is one of: low, normal, high,
    urgent."""
    ticket = {
        "ticket_id": f"ESC-{uuid.uuid4().hex[:6].upper()}",
        "reason": reason,
        "summary": summary,
        "priority": priority.lower(),
        "customer_id": ctx.context.customer_id,
        "language": ctx.context.language,
        "channel": ctx.context.channel,
        "queue": _route_queue(ctx.context.language),
    }
    ctx.context.escalations.append(ticket)
    return ticket


def _route_queue(language: str) -> str:
    """Pick a human queue. Production would route by skill + language + load."""
    return f"tier2-{language}" if language != "en" else "tier2-general"
