# Extension Themes — Direct Answers

These are the four questions the brief asks the solution to be "prepared to deal
with." For each: how the prototype already addresses it, and how production
would extend it.

---

## 1. Sub-agents & maintaining context when switching between them

**In the prototype.** `src/orchestration/agents.py` defines an orchestrator plus
two specialists (Order Management, Product Support). The orchestrator routes by
intent and hands off; specialists can hand back or to each other. A single
`SessionContext` (`src/context.py`) is shared by every agent and tool, so
customer identity, language, and channel persist across every handoff. The CLI
prints the live `handoff_trail` so you can *see* a conversation move
ProductSupport → OrderManagement → ProductSupport without losing state.

**Why this matters.** Specialists keep toolsets narrow (better accuracy,
cleaner ownership) while the customer experiences one seamless assistant.

**Production extension.** Add domains as new sub-agents (billing, warranty,
loyalty) behind the same orchestrator. Persist `SessionContext` to a durable
store keyed by conversation id so context survives disconnects and channel
switches. Add guardrail agents around the graph for PII/safety.

---

## 2. Multi-lingual audiences

**In the prototype.** `src/i18n.py` detects the customer's language each turn and
writes it to `SessionContext`. Every agent's **dynamic instructions** inject
"respond in `<language>`," so one agent graph serves all languages — no
per-locale duplication. Tests cover EN/ES/FR/JA detection.

**Why this matters.** A global retailer cannot maintain N copies of every flow.
Centralising language as context keeps the system DRY and consistent.

**Production extension.** Swap the heuristic detector for a dedicated
language-ID model or the platform's built-in detection. Add locale-aware
formatting (currency, dates, addresses), localized fallback/handoff messages,
and language-specific human-agent queues for escalation.

---

## 3. Multi-channel (phone, web, …)

**In the prototype.** `src/channels/base.py` defines a `ChannelAdapter`
abstraction with `WebChatAdapter` and `PhoneAdapter`. The agent graph is
channel-agnostic; the adapter normalises inbound payloads to text and renders
replies appropriately. Channel is stored on `SessionContext`, and agents adapt
their **style** to it — voice replies are kept short, list-free, and read
identifiers slowly (`python -m src.app --channel phone` shows this).

**Why this matters.** Behaviour stays consistent across channels while the
*presentation* adapts to each medium's constraints.

**Production extension.** Implement real adapters: telephony/IVR via SIP into a
CCaaS platform (Genesys, NICE, Five9, Amazon Connect) with streaming STT/TTS and
barge-in; SMS/WhatsApp via their messaging APIs; web via websocket. Support
mid-conversation channel handoff (e.g. web → phone) by reloading the persisted
`SessionContext`.

---

## 4. Multi-modal (text, voice, images, files)

**In the prototype.** `SessionContext.modality` tracks the input type, and the
`PhoneAdapter` marks the voice integration point (STT in, TTS/SSML out). Voice
style adaptation is already wired through agent instructions.

**Why this matters.** Retail support is increasingly image-driven ("here's a
photo of the damaged item", "is this the right replacement part?") and
document-driven (receipts, return labels).

**Production extension.** Add an `ImageAdapter`/`FileAdapter` that routes
attachments to a vision-capable model or a dedicated tool (e.g. classify product
defects from a photo, extract order id from a receipt via OCR). Add a tool that
fetches a product image so voice/web replies can include or describe visuals.
Modality, like language and channel, stays a context attribute so the same agent
graph handles it.

---

## Cross-cutting: escalation to humans

All four themes share one safety net: when confidence is low, the action is
irreversible, or the customer asks, the agent should hand off to a **human**
agent — passing the full `SessionContext` and conversation summary so the
customer never repeats themselves. This is also where real-time
agent-assist/coaching would layer on top of the same conversation.
