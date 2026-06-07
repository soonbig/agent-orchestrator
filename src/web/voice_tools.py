"""Tool schemas + dispatch for the Realtime (voice) agent.

The Realtime model emits function calls; the browser relays each call to
``/api/tools/call``, which dispatches here. Execution stays server-side and
authoritative (it hits the same mock retail DB as the text demo), so the voice
agent can never invent order/stock data.

Schemas are defined once in Python and served to the browser via
``/api/realtime/config`` so the two never drift.
"""

from __future__ import annotations

import uuid
from typing import Any

from ..i18n import detect_language
from ..tools import retail_service

# JSON-schema tool definitions in the Realtime API's function-tool format.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": "get_order_status",
        "description": "Look up status, ETA, carrier, tracking, and items for "
                       "an order id (format ORD-NNNNN).",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
    {
        "type": "function",
        "name": "list_customer_orders",
        "description": "List all orders for a customer id (format CUST-NNNN).",
        "parameters": {
            "type": "object",
            "properties": {"customer_id": {"type": "string"}},
            "required": ["customer_id"],
        },
    },
    {
        "type": "function",
        "name": "check_stock",
        "description": "Check real-time inventory for a product SKU across "
                       "warehouses.",
        "parameters": {
            "type": "object",
            "properties": {"sku": {"type": "string"}},
            "required": ["sku"],
        },
    },
    {
        "type": "function",
        "name": "find_products",
        "description": "Search the product catalogue by keyword.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "type": "function",
        "name": "get_product_details",
        "description": "Return full detail for a product SKU.",
        "parameters": {
            "type": "object",
            "properties": {"sku": {"type": "string"}},
            "required": ["sku"],
        },
    },
    {
        "type": "function",
        "name": "create_support_ticket",
        "description": "Escalate to a human agent. Call when the issue needs a "
                       "human (refund/dispute, complaint, repeated failure, or "
                       "explicit request). Provide a reason and a full summary "
                       "so the human has context.",
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {"type": "string"},
                "summary": {"type": "string"},
                "priority": {
                    "type": "string",
                    "enum": ["low", "normal", "high", "urgent"],
                },
            },
            "required": ["reason", "summary"],
        },
    },
]


def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Execute a tool by name and return a JSON-serialisable result."""
    if name == "get_order_status":
        return retail_service.lookup_order(str(args["order_id"]).strip().upper())
    if name == "list_customer_orders":
        return retail_service.list_orders_for_customer(
            str(args["customer_id"]).strip().upper())
    if name == "check_stock":
        return retail_service.check_inventory(str(args["sku"]).strip().upper())
    if name == "find_products":
        return retail_service.search_products(str(args["query"]))
    if name == "get_product_details":
        return retail_service.get_product(str(args["sku"]).strip().upper())
    if name == "create_support_ticket":
        summary = str(args.get("summary", ""))
        lang = detect_language(summary) if summary else "en"
        return {
            "ticket_id": f"ESC-{uuid.uuid4().hex[:6].upper()}",
            "reason": args.get("reason", ""),
            "summary": summary,
            "priority": str(args.get("priority", "normal")).lower(),
            "language": lang,
            "queue": f"tier2-{lang}" if lang != "en" else "tier2-general",
        }
    return {"error": f"unknown tool: {name}"}


VOICE_INSTRUCTIONS = (
    "You are a warm, concise voice assistant for a global retailer. You help "
    "with order status/tracking, product discovery, and real-time stock. "
    "Always use your tools to fetch real data - never invent order numbers, "
    "prices, stock levels, or tracking info. Keep replies short and natural for "
    "speech: one idea per sentence, no lists, and read identifiers slowly "
    "(e.g. 'order O-R-D 5-0-0-0-1'). Detect the caller's language and respond "
    "in it. If the issue needs a human (refund, dispute, complaint, repeated "
    "failure, or the caller asks), call create_support_ticket with a full "
    "summary, then give them the ticket id and reassure them a live agent will "
    "continue with full context."
)
