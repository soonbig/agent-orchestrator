"""Conversation engine: multi-turn driver around the agent graph.

Responsibilities:
- Own the SessionContext for a conversation and update detected language.
- Maintain conversation history across turns.
- Continue from the last active specialist so a handoff persists across turns
  (this is what makes context-switching feel seamless).
- Provide an offline MOCK_MODE so the repo is runnable without an API key.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config import MOCK_MODE
from ..context import SessionContext
from ..i18n import detect_language
from ..tools import retail_service


@dataclass
class Turn:
    reply: str
    active_agent: str
    handoff_trail: list[str]


class ConversationEngine:
    def __init__(self, channel: str = "web", modality: str = "text") -> None:
        self.context = SessionContext(channel=channel, modality=modality)
        if MOCK_MODE:
            self._entry = None
        else:
            from .agents import build_agent_graph  # lazy: needs the SDK

            self._entry = build_agent_graph()
        self._current = self._entry
        self._history: list = []

    def send(self, message: str) -> Turn:
        # Multilingual: detect once per turn and store on context. Every agent's
        # dynamic instructions read this to choose the response language.
        self.context.language = detect_language(message)

        if MOCK_MODE:
            return self._mock_send(message)

        from agents import Runner

        self._history.append({"role": "user", "content": message})
        result = Runner.run_sync(
            self._current, self._history, context=self.context
        )
        # Persist full history and continue from whichever agent ended the turn.
        self._history = result.to_input_list()
        self._current = result.last_agent
        return Turn(
            reply=result.final_output,
            active_agent=result.last_agent.name,
            handoff_trail=list(self.context.handoff_trail),
        )

    # ------------------------------------------------------------------
    # Offline fallback: deterministic keyword routing + real tool calls.
    # Demonstrates the *shape* of the system without an LLM.
    # ------------------------------------------------------------------
    def _mock_send(self, message: str) -> Turn:
        text = message.lower()
        order_words = ("order", "track", "delivery", "shipped", "where is",
                       "ord-")
        stock_words = ("stock", "available", "inventory", "in stock", "buy",
                       "sku-", "recommend", "looking for")
        escalate_words = ("human", "agent", "representative", "refund",
                          "complaint", "speak to", "manager", "dispute")

        import re
        import uuid

        if any(w in text for w in escalate_words):
            self.context.note_handoff("HumanEscalation")
            ticket = {
                "ticket_id": f"ESC-{uuid.uuid4().hex[:6].upper()}",
                "reason": "customer requested human / sensitive issue",
                "summary": message,
                "priority": "high",
                "language": self.context.language,
                "channel": self.context.channel,
                "queue": (f"tier2-{self.context.language}"
                          if self.context.language != "en"
                          else "tier2-general"),
            }
            self.context.escalations.append(ticket)
            reply = (
                f"[mock] I've escalated this to a live agent. Ticket "
                f"{ticket['ticket_id']} created in queue '{ticket['queue']}'. "
                "They'll continue with full context - no need to repeat yourself."
            )
            return Turn(reply=reply, active_agent="HumanEscalation",
                        handoff_trail=list(self.context.handoff_trail))

        if any(w in text for w in order_words):
            self.context.note_handoff("OrderManagement")
            m = re.search(r"ord-\d+", text)
            if m:
                data = retail_service.lookup_order(m.group().upper())
                reply = (
                    f"[mock] Order {data['order_id']} is '{data['status']}', "
                    f"ETA {data.get('eta')}, carrier {data.get('carrier')}."
                    if data.get("found")
                    else f"[mock] I couldn't find order {m.group().upper()}."
                )
            else:
                reply = ("[mock] Sure - what's your order number "
                         "(format ORD-NNNNN)?")
            agent = "OrderManagement"
        elif any(w in text for w in stock_words):
            self.context.note_handoff("ProductSupport")
            m = re.search(r"sku-[a-z]+-\d+", text)
            if m:
                data = retail_service.check_inventory(m.group().upper())
                reply = (
                    f"[mock] {data['name']} has {data['total_available']} units "
                    f"in stock." if data.get("found")
                    else f"[mock] No product found for {m.group().upper()}."
                )
            else:
                hits = retail_service.search_products(message)
                names = ", ".join(r["name"] for r in hits["results"]) or "none"
                reply = f"[mock] Matching products: {names}."
            agent = "ProductSupport"
        else:
            self.context.note_handoff("Orchestrator")
            reply = ("[mock] Hi! I can help with orders or products. "
                     "What do you need?")
            agent = "Orchestrator"

        return Turn(reply=reply, active_agent=agent,
                    handoff_trail=list(self.context.handoff_trail))
