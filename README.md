<!-- Language: English | [日本語](README.ja.md) -->

# Unified Conversational Retail Agent — Solution Prototype

> A working prototype + solution design for a global retailer that wants modern
> self-service for **high-volume order management and product support** across
> chat and voice, with **consistent, context-aware routing** and **natural
> conversational flows** for a diverse global customer base.

This repository is intentionally structured the way a Solutions Engineer would
run a **proof-of-value (POV)**: a runnable artifact *plus* the architecture,
extensibility story, and business case that surround it.

> **Live demo:** https://re-dc062bcbbe4e41e09b3d0be82ae3c820.ecs.ap-northeast-1.on.aws
> — text chat at `/`, live voice at `/voice` (deployed on AWS ECS Express Mode,
> Tokyo). The demo may be taken down to control costs; if it's unreachable, run
> it locally with the Quickstart below.

---

## 1. The business problem

A global retailer is drowning in repetitive contact volume — "Where's my
order?", "Is this in stock?", "What's the difference between X and Y?" These are
high-frequency, low-complexity contacts that are expensive to staff 24/7 across
languages and channels, yet frustrating for customers when self-service is
clunky.

**Goal:** deflect and resolve these contacts with an AI agent that feels natural,
pulls *real* data, routes intelligently, and degrades gracefully to a human when
needed — on phone and web, in any language.

## 2. What this prototype demonstrates

- A **multi-agent system**: an orchestrator that routes to specialist
  sub-agents (Order Management, Product Support) and a **Human Escalation**
  agent that hands off to a live agent with full context.
- **Backend tools** that call a **mock retail database** for real-time
  inventory and order/tracking status.
- **Context preservation across handoffs** via a shared session object
  (customer identity, language, channel survive every routing decision).
- A **text web chat** UI and a **live voice (speech-to-speech)** UI that share
  the same agent brain and tools.
- **Live voice** via the **OpenAI GA Realtime API over WebRTC**, with tools
  executed server-side against the same mock DB.
- Built-in **seams** for the four extension themes: sub-agents, multilingual,
  multi-channel, and multi-modal (see [`docs/extensions.md`](docs/extensions.md)).

## 3. Architecture at a glance

```mermaid
flowchart TD
    U[Customer] -->|web chat / live voice| CH[Channel Adapter<br/>text · WebRTC speech-to-speech]
    CH --> ORCH{Orchestrator<br/>routing brain}
    ORCH -->|order intent| OM[Order Management Agent]
    ORCH -->|product intent| PS[Product Support Agent]
    ORCH -->|needs a human| HE[Human Escalation Agent]
    OM <-->|handoff, context preserved| PS
    OM --> T1[(get_order_status<br/>list_customer_orders)]
    PS --> T2[(check_stock<br/>find_products<br/>get_product_details)]
    HE --> T3[(create_support_ticket<br/>language-aware queue)]
    T1 --> DB[(Mock Retail DB<br/>orders · inventory · products)]
    T2 --> DB
    SC[[Shared SessionContext<br/>customer · language · channel · tickets]] -.-> ORCH
    SC -.-> OM
    SC -.-> PS
    SC -.-> HE
```

Full detail and design rationale: [`docs/architecture.md`](docs/architecture.md).

### Key components in plain English

- **OpenAI Agents SDK** — the framework that runs the agent brain. You define
  `Agent`s (instructions + tools + model) and connect them with **handoffs**; a
  `Runner` executes the loop and follows handoffs automatically. Here it wires
  one Orchestrator that routes to Order Management, Product Support, and Human
  Escalation (`src/orchestration/agents.py`).
  - **Which model? (tiered on purpose)** The orchestrator and the specialists
    run on **different** models:
    - **Orchestrator** → `gpt-4o-mini` (`APP_ORCHESTRATOR_MODEL`). Routing is the
      one place that reads the full, ambiguous user intent and must pick the
      right specialist; a stronger model here protects routing quality.
    - **Sub-agents** (Order Management, Product Support, Human Escalation) →
      `gpt-4.1-nano` (`APP_SUBAGENT_MODEL`). Each specialist has a **narrow
      scope and a handful of tools**, so a smaller/cheaper/faster model is
      enough to fill arguments and phrase grounded answers.
    - **Why:** most turns are handled by the specialists, so tiering them down
      cuts **cost and latency** on the bulk of traffic while spending the
      stronger model only where a mistake is most expensive (misrouting). The
      SDK lets each `Agent` declare its own `model`, so this is a per-agent
      setting — tune it via env without touching code. The live **voice** path
      is separate and uses the Realtime model `gpt-realtime` (`APP_REALTIME_MODEL`).
- **OpenAI Realtime API** — powers the `/voice` page: real **speech-to-speech**
  over WebRTC (no separate transcribe → think → speak pipeline). The browser
  streams audio **directly to OpenAI** using a short-lived ephemeral key, and
  the voice model can still call the backend tools mid-conversation.
- **FastAPI server** (`src/web/server.py`) — serves the chat + voice web pages
  and the APIs: `/api/chat` (text turn), `/api/realtime/token` (mints the
  ephemeral voice key so your real key never reaches the browser),
  `/api/tools/call` (runs a tool the voice model requested), `/api/health`.
- **Function tools** (`src/tools/agent_tools.py`) — plain Python functions the
  model can call; the SDK generates their schema from type hints/docstrings.
  They read/write the mock DB and return real data, keeping answers grounded.
- **Mock retail DB** — a single **SQLite** file at `src/db/retail.db` (gitignored,
  rebuilt by `python -m src.db.seed`) standing in for the retailer's OMS /
  inventory / CRM. Five tables — **customers, products, inventory (per
  SKU × warehouse), orders, order_items** — seeded with deterministic demo data
  (e.g. orders `ORD-50001..50003`, warehouses `EU-FRANKFURT / US-DALLAS /
  APAC-TOKYO`, some stock at 0 to demo out-of-stock). Tools call this module
  exactly as they would a real backend, so swapping in a live integration is a
  localized change.

## 4. Quickstart

### Option A — Offline mock mode (no API key, instant)
Great for reviewers who just cloned the repo.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pytest                     # only dep needed for mock + tests
python -m src.db.seed                  # build the mock retail DB
APP_MOCK_MODE=1 python -m src.app      # deterministic routing, real DB calls
pytest -q                              # run the test suite
```

### Option B — Live LLM mode (OpenAI Agents SDK)
The full multi-agent experience with real language understanding + handoffs.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                   # add your OPENAI_API_KEY
python -m src.app                      # interactive CLI chat
python -m src.app --channel phone      # simulate a concise voice call
```

### Web UI (text + voice)
Run the FastAPI server, then open the browser UIs:

```bash
uvicorn src.web.server:app --port 8000 --reload
```

- Text chat: `http://localhost:8000/`
- Live voice: `http://localhost:8000/voice`

### Live voice (speech-to-speech) — `/voice`
Real-time spoken conversation via the **OpenAI GA Realtime API over WebRTC**.

- With `OPENAI_API_KEY` set, open `http://localhost:8000/voice`, tap the mic,
  and talk.
- Your API key never reaches the browser: the server mints a short-lived
  **ephemeral token** via `POST /v1/realtime/client_secrets`
  (`/api/realtime/token`), and the browser streams audio **directly to OpenAI**
  (`/v1/realtime/calls`) over WebRTC.
- The voice model calls the **same backend tools** as the text demo — function
  calls are relayed to `/api/tools/call`, which runs against the mock retail DB,
  so spoken answers are grounded in real data (and can raise human-escalation
  tickets by voice).
- Requires HTTPS in the cloud (mic + WebRTC need a secure context); `localhost`
  is treated as secure. Best in Chrome; microphone permission required.

### Things to try
- `Where is my order ORD-50001?` → routes to **Order Management**, returns live status/ETA.
- `I'm looking for noise-cancelling earbuds` → routes to **Product Support**, searches catalogue.
- `Are they in stock?` → stays in context, checks inventory across warehouses.
- `Now where's my order ORD-50002?` → hands back to **Order Management**, context intact.
- `Hola, ¿dónde está mi pedido ORD-50001?` → replies in Spanish (live mode).
- `I want a refund and to speak to a person` → routes to **Human Escalation**,
  creates a ticket with a full summary and a language-aware queue.

After every reply the CLI prints which agent answered and the handoff trail, so
the routing + context preservation is **visible** in a demo.

## 5. Repository layout

```
src/
  config.py            # env-driven config (model, mock mode, languages)
  context.py           # SessionContext: the spine that survives handoffs
  i18n.py              # language detection + routing (multilingual)
  db/seed.py           # mock retail DB schema + deterministic seed data
  tools/
    retail_service.py  # pure data-access (testable, swappable for real APIs)
    agent_tools.py     # function-tool wrappers exposed to the agents
  orchestration/
    agents.py          # orchestrator + sub-agents, dynamic instructions, handoffs
    engine.py          # multi-turn driver + offline mock engine
  channels/base.py     # channel/modality adapters (web, phone; STT/TTS seams)
  web/
    server.py          # FastAPI app: chat, realtime token, tool dispatch, pages
    voice_tools.py     # shared voice tool schemas + server-side dispatch
    static/            # index.html (text chat) + voice.html (WebRTC voice)
  app.py               # interactive CLI
tests/                 # offline unit tests (DB, search, language detection)
deploy/                # AWS deploy + teardown scripts (ECS Express Mode)
docs/                  # architecture, ROI model, extensions, demo script
Dockerfile             # container image (binds to $PORT)
```

## 6. Deploy to AWS (ECS Express Mode)

The app is containerised (`Dockerfile`) and deploys to **Amazon ECS Express
Mode**, which provisions a load balancer and a managed **HTTPS** URL — required
for the voice feature. Helper scripts live in `deploy/`:

```bash
./deploy/ecs-up.sh     # build-from-ECR image -> create service -> print HTTPS URL
./deploy/ecs-down.sh   # delete the service to stop all charges
```

Notes:
- The image is built for `linux/amd64` and pushed to **Amazon ECR**; the key is
  injected as a runtime env var (read from `.env`, never committed).
- Express Mode assigns a **new random HTTPS URL** each time the service is
  created. For a stable address, attach a custom domain via Route 53 + ACM.
- `OPENAI_API_KEY` is passed as a plain env var for the demo; for production,
  move it to **AWS Secrets Manager** with an instance role.
- AWS App Runner was the original target but is **closed to new customers**
  (since 2026-04-30); ECS Express Mode is its successor.

## 7. The deeper docs (the SE story)

- [`docs/architecture.md`](docs/architecture.md) — components, data flow, why multi-agent, guardrails, production gaps.
- [`docs/extensions.md`](docs/extensions.md) — direct answers to the four questions: sub-agents & context, multilingual, multi-channel, multi-modal.
- [`docs/roi-model.md`](docs/roi-model.md) — a worked containment/AHT/CSAT business case with assumptions.
- [`docs/demo-script.md`](docs/demo-script.md) — a 5-minute live demo runbook.

## 8. Honest scope & disclaimers

This is a **prototype to demonstrate solution thinking**, not production code.
The database is mocked, the channel adapters are stubs with clearly marked
integration points, and language detection uses a lightweight heuristic offline.
Each shortcut is called out in the docs alongside what the production version
would use (real OMS/CRM integrations, streaming STT/TTS, a dedicated language-ID
model, eval harness, observability).
