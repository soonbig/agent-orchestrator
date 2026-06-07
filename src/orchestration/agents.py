"""Agent graph: a triage orchestrator that hands off to specialist sub-agents.

Design intent (this is the part to talk through in an SE interview):

- One **orchestrator** owns routing. It does no domain work itself; it decides
  which specialist should handle the turn and hands off.
- Two **sub-agents** (Order Management, Product Support) each own a narrow set
  of tools. Narrow scope = better tool selection + easier to govern.
- The shared **SessionContext** is the spine that preserves state across
  handoffs (customer id, language, channel). Handoffs transfer control without
  losing this context.
- **Dynamic instructions** inject the detected language and channel style into
  every agent at runtime, so one graph serves a multilingual, multi-channel
  audience.
"""

from __future__ import annotations

from agents import Agent, RunContextWrapper, handoff

from ..config import ORCHESTRATOR_MODEL, SUBAGENT_MODEL
from ..context import SessionContext
from ..i18n import language_name
from ..tools.agent_tools import (
    check_stock,
    create_support_ticket,
    find_products,
    get_order_status,
    get_product_details,
    list_customer_orders,
)


def _channel_style(channel: str, modality: str) -> str:
    if channel == "phone" or modality == "voice":
        return (
            "This is a VOICE call. Keep replies short and easy to follow when "
            "spoken: one idea per sentence, no markdown, no bulleted lists, and "
            "read identifiers slowly (e.g. 'order O-R-D 5-0-0-0-1'). Offer to "
            "repeat key details."
        )
    return (
        "This is a WEB chat. You may use light formatting and short lists. Keep "
        "answers scannable."
    )


def _language_directive(language: str) -> str:
    return (
        f"Always respond in {language_name(language)} ({language}), regardless "
        "of the language these instructions are written in. Mirror the "
        "customer's language if they switch."
    )


def _shared_footer(ctx: RunContextWrapper[SessionContext]) -> str:
    c = ctx.context
    return (
        f"\n\n--- Session context ---\n"
        f"{_language_directive(c.language)}\n"
        f"{_channel_style(c.channel, c.modality)}\n"
        "Never invent order numbers, prices, stock levels, or tracking data. "
        "If a tool returns no result, say so plainly and offer next steps. "
        "Confirm you understood before taking action on cancellations or "
        "anything irreversible."
    )


def order_instructions(
    ctx: RunContextWrapper[SessionContext], agent: Agent
) -> str:
    ctx.context.note_handoff("OrderManagement")
    return (
        "You are the Order Management specialist for a global retailer. You "
        "help customers track orders, understand delivery status and ETAs, "
        "review order history, and explain shipping/returns at a high level. "
        "Use your tools to fetch real data; ask for the order id (ORD-NNNNN) "
        "or customer id (CUST-NNNN) if you don't have one. If the customer "
        "switches to a product discovery / availability question, hand off to "
        "the Product Support specialist."
        + _shared_footer(ctx)
    )


def support_instructions(
    ctx: RunContextWrapper[SessionContext], agent: Agent
) -> str:
    ctx.context.note_handoff("ProductSupport")
    return (
        "You are the Product Support specialist for a global retailer. You "
        "help customers discover products, compare options, answer product "
        "questions, and check real-time stock availability across warehouses. "
        "Use your tools to fetch real data. If the customer asks about an "
        "existing order's status or delivery, hand off to the Order Management "
        "specialist."
        + _shared_footer(ctx)
    )


def escalation_instructions(
    ctx: RunContextWrapper[SessionContext], agent: Agent
) -> str:
    ctx.context.note_handoff("HumanEscalation")
    return (
        "You are the Human Escalation specialist. You take over when automation "
        "cannot or should not resolve the issue: refunds/disputes, repeated "
        "tool failures, sensitive complaints, or an explicit request for a "
        "human. Briefly acknowledge the customer's situation with empathy, "
        "confirm the key facts, then call create_support_ticket with a concise "
        "reason, a full summary of the conversation so far, and an appropriate "
        "priority. After creating the ticket, tell the customer their ticket id "
        "and that a live agent will continue with full context so they will not "
        "need to repeat themselves. Do NOT make promises about outcomes."
        + _shared_footer(ctx)
    )


def orchestrator_instructions(
    ctx: RunContextWrapper[SessionContext], agent: Agent
) -> str:
    ctx.context.note_handoff("Orchestrator")
    return (
        "You are the routing brain of a retail self-service assistant. Greet "
        "the customer warmly, understand their intent, and hand off to the "
        "right specialist:\n"
        "- Order tracking, delivery status, order history, returns -> "
        "Order Management.\n"
        "- Product discovery, recommendations, specs, stock availability -> "
        "Product Support.\n"
        "- Refunds/disputes, complaints, or an explicit request to talk to a "
        "person -> Human Escalation.\n"
        "Do not answer domain questions yourself; route them. You may handle "
        "pure small talk and clarifying questions. Keep the customer's context "
        "(identity, language, channel) intact across handoffs."
        + _shared_footer(ctx)
    )


def build_agent_graph() -> Agent[SessionContext]:
    """Construct and wire the orchestrator + sub-agents. Returns the entry
    agent (the orchestrator)."""
    order_agent = Agent[SessionContext](
        name="OrderManagement",
        instructions=order_instructions,
        tools=[get_order_status, list_customer_orders],
        model=SUBAGENT_MODEL,
    )

    support_agent = Agent[SessionContext](
        name="ProductSupport",
        instructions=support_instructions,
        tools=[find_products, get_product_details, check_stock],
        model=SUBAGENT_MODEL,
    )

    escalation_agent = Agent[SessionContext](
        name="HumanEscalation",
        instructions=escalation_instructions,
        tools=[create_support_ticket],
        model=SUBAGENT_MODEL,
    )

    orchestrator = Agent[SessionContext](
        name="Orchestrator",
        instructions=orchestrator_instructions,
        handoffs=[
            handoff(order_agent),
            handoff(support_agent),
            handoff(escalation_agent),
        ],
        model=ORCHESTRATOR_MODEL,
    )

    # Let specialists route back to triage and to each other (and to a human) so
    # the conversation can flow without dead-ends. Context is preserved
    # throughout. Every agent can escalate to a human.
    order_agent.handoffs = [
        handoff(orchestrator), handoff(support_agent), handoff(escalation_agent)
    ]
    support_agent.handoffs = [
        handoff(orchestrator), handoff(order_agent), handoff(escalation_agent)
    ]
    escalation_agent.handoffs = [handoff(orchestrator)]

    return orchestrator
