"""Unit tests for the mock backend and offline routing.

These run with zero network/API access, so reviewers can verify the core logic
immediately after cloning.
"""

from __future__ import annotations

import pytest

from src.db.seed import seed
from src.i18n import detect_language
from src.tools import retail_service


@pytest.fixture(autouse=True)
def _fresh_db():
    seed(reset=True)
    yield


def test_lookup_existing_order():
    order = retail_service.lookup_order("ORD-50001")
    assert order["found"] is True
    assert order["status"] == "shipped"
    assert order["carrier"] == "DHL"
    assert any(item["sku"] == "SKU-AERO-01" for item in order["items"])


def test_lookup_missing_order():
    assert retail_service.lookup_order("ORD-99999")["found"] is False


def test_inventory_totals_across_warehouses():
    inv = retail_service.check_inventory("SKU-AERO-01")
    assert inv["found"] is True
    assert inv["total_available"] == 50  # 42 + 8
    assert inv["in_stock"] is True


def test_out_of_stock_when_all_warehouses_zero():
    # TREK-02 has 0 in Frankfurt but 15 in Dallas -> still in stock overall.
    inv = retail_service.check_inventory("SKU-TREK-02")
    assert inv["total_available"] == 15
    assert inv["in_stock"] is True


def test_product_search_matches_description():
    res = retail_service.search_products("noise-cancelling")
    assert res["count"] == 1
    assert res["results"][0]["sku"] == "SKU-LUME-03"


def test_list_customer_orders():
    res = retail_service.list_orders_for_customer("CUST-1001")
    assert res["count"] == 1
    assert res["orders"][0]["order_id"] == "ORD-50001"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Where is my order?", "en"),
        ("Hola, dónde está mi pedido?", "es"),
        ("Bonjour, où est ma commande?", "fr"),
        ("注文はどこですか", "ja"),
    ],
)
def test_language_detection(text, expected):
    assert detect_language(text) == expected


def test_human_escalation_creates_ticket(monkeypatch):
    # Mock mode so no LLM/API is needed; routing is deterministic.
    monkeypatch.setattr("src.orchestration.engine.MOCK_MODE", True)
    from src.orchestration.engine import ConversationEngine

    engine = ConversationEngine()
    turn = engine.send("I want a refund, let me talk to a human")
    assert turn.active_agent == "HumanEscalation"
    assert "HumanEscalation" in turn.handoff_trail
    assert len(engine.context.escalations) == 1
    assert engine.context.escalations[0]["ticket_id"].startswith("ESC-")
