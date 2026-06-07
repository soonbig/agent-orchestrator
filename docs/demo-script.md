# 5-Minute Live Demo Runbook

A tight script you can follow on a call (or record as a video for the GitHub
README). Goal: prove **real data**, **smart routing**, **context preservation**,
and the **extension story** — fast.

## Setup (before the call)
```bash
source .venv/bin/activate
python -m src.db.seed
python -m src.app          # live mode; or APP_MOCK_MODE=1 for offline
```
Have `docs/architecture.md` (the Mermaid diagram) and `docs/extensions.md` open
in a second tab.

## Beat 1 — Frame it (30s)
"A global retailer wants self-service for order and product questions across
chat and voice, in any language. Here's a working prototype plus the solution
design behind it." Show the architecture diagram.

## Beat 2 — Real backend tool call (45s)
Type: `Where is my order ORD-50001?`
- Point out: routed to **Order Management**, returned live status/ETA/carrier
  from the mock DB — not a hallucination.

## Beat 3 — Routing to a different specialist (45s)
Type: `I'm looking for noise-cancelling earbuds`
- Routed to **Product Support**, catalogue search.
Type: `Are they in stock?`
- Stays in context, checks inventory across warehouses. Note total availability
  aggregated per warehouse.

## Beat 4 — Context preserved across a handoff (45s)
Type: `Actually, where's my order ORD-50002?`
- Hands back to **Order Management**; show the printed `route:` trail proving
  context survived the switch. "The customer never re-identified themselves."

## Beat 5 — Multilingual (30s)
Type: `Hola, ¿dónde está mi pedido ORD-50001?`
- Replies in Spanish. "One agent graph, any language — language is just session
  context."

## Beat 6 — Voice channel (30s)
Restart with `python -m src.app --channel phone`, ask the same order question.
- Note the reply is concise, no markdown, reads the id slowly — same logic,
  voice-appropriate delivery.

## Beat 7 — The extension story (60s)
Pull up `docs/extensions.md`. Speak to: sub-agents & context (shown live),
multilingual (shown), multi-channel (shown), multi-modal (image/file seam +
STT/TTS integration points). Then `docs/roi-model.md`: "here's how this becomes
a containment + AHT business case."

## Close (15s)
"Prototype proves the shape; production swaps mocks for real OMS/CRM/telephony,
adds guardrails, eval, and observability. Happy to go deeper on any layer."

---
### Q&A cheat-sheet
- **"How do you stop hallucinated order data?"** Narrow tools + grounding +
  instructions forbidding invented data; production adds output guardrails.
- **"How does this scale to 20 intents?"** New sub-agent + tools + one handoff
  entry; orchestrator unchanged.
- **"Cost?"** Small models for specialists, large model only for hard reasoning;
  route by difficulty.
- **"Human handoff?"** Low-confidence/irreversible/explicit-request → escalate
  with full context + summary; this is where real-time agent-assist layers on.
