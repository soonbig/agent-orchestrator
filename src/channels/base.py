"""Channel + modality adapters (multi-channel / multi-modal support).

The agent graph is channel-agnostic. A thin adapter normalises an inbound
message from any channel (web chat, phone/IVR via STT, SMS, WhatsApp) into
plain text plus metadata, and renders the agent's reply back into a form that
channel can deliver. This is the seam that lets one solution serve phone and web
with consistent behaviour.

For the demo the adapters are stubs that document the integration points; the
phone adapter shows exactly where speech-to-text / text-to-speech and image/file
handling would attach.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class InboundMessage:
    text: str
    channel: str
    modality: str = "text"


class ChannelAdapter(ABC):
    """Normalises transport-specific input/output to/from plain text."""

    name: str = "base"

    @abstractmethod
    def to_text(self, raw: object) -> InboundMessage:
        """Convert a raw channel payload into normalised text + metadata."""

    @abstractmethod
    def render(self, reply: str) -> object:
        """Render an agent text reply into a channel-appropriate response."""


class WebChatAdapter(ChannelAdapter):
    name = "web"

    def to_text(self, raw: object) -> InboundMessage:
        return InboundMessage(text=str(raw), channel="web", modality="text")

    def render(self, reply: str) -> object:
        return {"type": "text", "body": reply}


class PhoneAdapter(ChannelAdapter):
    """Voice channel. Inbound audio -> STT -> text; outbound text -> TTS."""

    name = "phone"

    def to_text(self, raw: object) -> InboundMessage:
        # Production: call a streaming STT service here (e.g. the platform's
        # speech engine). For the demo we accept a pre-transcribed string.
        transcript = str(raw)
        return InboundMessage(text=transcript, channel="phone",
                              modality="voice")

    def render(self, reply: str) -> object:
        # Production: synthesise speech (TTS) and stream to the caller. We also
        # keep replies concise/voice-friendly upstream via agent instructions.
        return {"type": "ssml", "body": reply}


ADAPTERS: dict[str, ChannelAdapter] = {
    "web": WebChatAdapter(),
    "phone": PhoneAdapter(),
}


def get_adapter(channel: str) -> ChannelAdapter:
    return ADAPTERS.get(channel, ADAPTERS["web"])
