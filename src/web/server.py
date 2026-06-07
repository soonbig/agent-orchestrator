"""FastAPI web server exposing the agent as a chat API + demo UI.

Per-conversation state lives in an in-memory session store keyed by a session id
the client generates. Each session owns its own ``ConversationEngine`` (and thus
its own ``SessionContext``), so concurrent demo users don't share context.

Run locally:
    uvicorn src.web.server:app --reload --port 8000
Or:
    python -m src.web.server
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ..config import MOCK_MODE, REALTIME_MODEL, REALTIME_VOICE
from ..db.seed import seed
from ..orchestration.engine import ConversationEngine
from . import voice_tools

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Unified Retail Agent — Demo")

# Session id -> engine. Fine for a demo; production would use a durable store.
_SESSIONS: dict[str, ConversationEngine] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    channel: str = "web"


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    active_agent: str
    handoff_trail: list[str]
    language: str
    channel: str
    mock_mode: bool


@app.on_event("startup")
def _startup() -> None:
    # Ensure the mock retail DB exists before the first request.
    seed()


def _get_engine(session_id: str | None, channel: str) -> tuple[str, ConversationEngine]:
    if session_id and session_id in _SESSIONS:
        return session_id, _SESSIONS[session_id]
    new_id = session_id or uuid.uuid4().hex
    modality = "voice" if channel == "phone" else "text"
    engine = ConversationEngine(channel=channel, modality=modality)
    _SESSIONS[new_id] = engine
    return new_id, engine


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    session_id, engine = _get_engine(req.session_id, req.channel)
    turn = engine.send(req.message)
    return ChatResponse(
        session_id=session_id,
        reply=turn.reply,
        active_agent=turn.active_agent,
        handoff_trail=turn.handoff_trail,
        language=engine.context.language,
        channel=engine.context.channel,
        mock_mode=MOCK_MODE,
    )


@app.post("/api/reset")
def reset(req: ChatRequest) -> dict:
    if req.session_id:
        _SESSIONS.pop(req.session_id, None)
    return {"ok": True}


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mock_mode": MOCK_MODE, "sessions": len(_SESSIONS)}


# ----------------------------------------------------------------------
# Realtime voice (speech-to-speech) endpoints
# ----------------------------------------------------------------------

class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = {}


@app.get("/api/realtime/config")
def realtime_config() -> dict:
    """Tool schemas + instructions the browser uses to configure the session."""
    return {
        "model": REALTIME_MODEL,
        "voice": REALTIME_VOICE,
        "instructions": voice_tools.VOICE_INSTRUCTIONS,
        "tools": voice_tools.TOOL_SCHEMAS,
    }


@app.post("/api/realtime/token")
def realtime_token() -> dict:
    """Mint a short-lived ephemeral token so the browser can connect to the
    OpenAI Realtime API over WebRTC without ever seeing the real API key.

    Uses the GA endpoint POST /v1/realtime/client_secrets."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY not set on the server. Voice mode needs it.",
        )
    payload = json.dumps({
        "session": {
            "type": "realtime",
            "model": REALTIME_MODEL,
            "instructions": voice_tools.VOICE_INSTRUCTIONS,
            "audio": {"output": {"voice": REALTIME_VOICE}},
        }
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/realtime/client_secrets",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise HTTPException(status_code=e.code,
                            detail=f"OpenAI token error: {e.read().decode()}")
    except urllib.error.URLError as e:
        raise HTTPException(status_code=502, detail=f"OpenAI unreachable: {e}")

    # GA returns the ephemeral key as `value`; older shapes nest it.
    value = data.get("value") or data.get("client_secret", {}).get("value")
    return {
        "value": value,
        "expires_at": data.get("expires_at"),
        "model": REALTIME_MODEL,
    }


@app.post("/api/tools/call")
def tools_call(call: ToolCall) -> dict:
    """Execute a tool the voice agent requested, against the mock retail DB."""
    return voice_tools.dispatch(call.name, call.arguments)


@app.get("/voice")
def voice_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "voice.html")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Serve everything else in static/ (css/js/assets) under /static.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def main() -> None:
    import uvicorn

    uvicorn.run("src.web.server:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    main()
