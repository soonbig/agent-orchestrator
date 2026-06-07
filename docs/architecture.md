# Architecture & Design Rationale

## Components

| Layer | Module | Responsibility |
|-------|--------|----------------|
| Channel | `src/channels/base.py` | Normalise inbound payloads (web text, phone audio→STT) to text + metadata; render replies back per channel (TTS/SSML for voice). |
| Orchestration | `src/orchestration/agents.py` | Orchestrator routes intent; specialists own narrow toolsets; handoffs wire them together. |
| Runtime | `src/orchestration/engine.py` | Multi-turn loop, history, last-agent continuity, offline mock engine. |
| Context | `src/context.py` | `SessionContext` carries customer id, language, channel, modality, and a handoff trail across the whole conversation. |
| Tools | `src/tools/agent_tools.py` | Typed function tools the model can call; thin wrappers over the service layer. |
| Data | `src/tools/retail_service.py` + `src/db/seed.py` | Pure data access over a mock OMS/inventory/CRM. |

## Data flow (one turn)

1. Channel adapter normalises input → text + `{channel, modality}`.
2. Engine runs `detect_language()` and writes it to `SessionContext`.
3. The current agent (orchestrator on turn 1, otherwise the last active
   specialist) runs with **dynamic instructions** that inject the language and
   channel style from context.
4. The agent either answers, calls a tool, or **hands off**. Handoffs transfer
   control while the same `SessionContext` instance rides along — nothing is
   lost.
5. The tool calls `retail_service`, which queries the mock DB and returns
   structured JSON the model grounds its answer in.
6. Engine stores updated history and remembers `last_agent` so the next turn
   continues in the right place.

## Why multi-agent (and not one mega-prompt)?

- **Tool hygiene.** A single agent with every tool makes more wrong tool calls.
  Narrow specialists choose tools more reliably.
- **Governance & change isolation.** Returns policy lives in the order agent;
  catalogue logic in the product agent. Teams can own and evolve each
  independently.
- **Scalability of the org, not just the system.** New domains (billing,
  warranty, loyalty) become new sub-agents behind the same orchestrator without
  destabilising existing flows.
- **Cost/latency control.** Specialists can run on smaller/cheaper models;
  only hard reasoning escalates to a larger model — a common large+small
  model approach.

## Context preservation across handoffs

`SessionContext` is created once per conversation and passed to `Runner.run` as
the typed context. Every agent's instruction builder and every tool receives the
**same object**. So when the orchestrator hands a customer to Product Support
and later back to Order Management, the customer's identity, detected language,
and channel never reset. The `handoff_trail` records the path purely so it can be
shown in a demo and logged for analytics.

## Guardrails (present + planned)

- **Present:** narrow tool scopes; instructions forbid inventing
  orders/prices/stock/tracking; explicit "say so when a tool returns nothing";
  confirmation required before irreversible actions (e.g. cancellations).
- **Planned for production:** input/output guardrail agents (PII redaction,
  jailbreak detection), allow-listed actions per customer tier, and a
  confidence threshold that escalates to a human.

## Production gaps (deliberately mocked)

| Prototype | Production |
|-----------|------------|
| SQLite mock DB | Live OMS, inventory service, CRM (e.g. Salesforce) via APIs |
| Pre-transcribed phone input | Streaming STT + barge-in; TTS for output |
| Heuristic language detection | Dedicated language-ID model / platform detection |
| In-memory conversation history | Durable session store keyed by conversation id |
| `print()` observability | Tracing, eval harness, quality scoring, dashboards |
| No auth | Customer authentication before exposing order/PII data |

## Extensibility map

Adding a **new domain** = new `Agent` + its tools + one entry in the
orchestrator's `handoffs`. Adding a **new channel** = new `ChannelAdapter`.
Adding a **new language** = nothing (model is multilingual); optionally add UI
strings. The agent graph itself stays untouched in all three cases — that is the
point of the design.
