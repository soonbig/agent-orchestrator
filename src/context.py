"""Shared conversation context.

A single context object travels with the conversation and is visible to every
agent and tool. This is the mechanism that preserves state when the
orchestrator hands off between sub-agents: the customer identity, detected
language, and channel do not reset on handoff.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SessionContext:
    """State that persists across agent handoffs within one conversation."""

    channel: str = "web"                 # web | phone | sms | whatsapp
    modality: str = "text"               # text | voice | image | file
    language: str = "en"                 # ISO-639-1, set by the language router
    customer_id: Optional[str] = None    # set once the customer is identified
    # Lightweight audit trail of which sub-agent handled which turn. Useful in a
    # demo to *show* that routing and context preservation actually happened.
    handoff_trail: list[str] = field(default_factory=list)
    # Records human-escalation tickets raised during the conversation, so the
    # demo can show that context (not just a "transfer") is handed to the human.
    escalations: list[dict] = field(default_factory=list)

    def note_handoff(self, agent_name: str) -> None:
        if not self.handoff_trail or self.handoff_trail[-1] != agent_name:
            self.handoff_trail.append(agent_name)
