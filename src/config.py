"""Central configuration loaded from the environment.

Keeping config in one place makes it easy to show, in a demo, how the same
agent graph can be retargeted at different models, channels, or deployment
modes without touching business logic.
"""

from __future__ import annotations

import os
from pathlib import Path

try:  # optional dependency; the offline/mock path works without it
    from dotenv import load_dotenv

    load_dotenv()
except ModuleNotFoundError:
    pass

# Repo-relative paths so the demo runs from any working directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "src" / "db" / "retail.db"

# Tiered models. The orchestrator does intent understanding + routing, which
# benefits from a stronger reasoning model. The specialists are narrow and
# tool-bound (a few tools each, a clearly scoped job), so a smaller/cheaper/
# faster model is enough — and since most turns are handled by the specialists,
# this is where tiering saves the most cost and latency. Both are overridable
# via env so the same graph can be retargeted without touching code.
DEFAULT_MODEL = os.getenv("APP_DEMO_MODEL", "gpt-4o-mini")
ORCHESTRATOR_MODEL = os.getenv("APP_ORCHESTRATOR_MODEL", DEFAULT_MODEL)
SUBAGENT_MODEL = os.getenv("APP_SUBAGENT_MODEL", "gpt-4.1-nano")

# Realtime (speech-to-speech) voice model used by the WebRTC demo (GA API).
REALTIME_MODEL = os.getenv("APP_REALTIME_MODEL", "gpt-realtime")
REALTIME_VOICE = os.getenv("APP_REALTIME_VOICE", "alloy")

# Mock mode lets the repo run end-to-end with no API key (useful for reviewers
# cloning from GitHub). The orchestration logic is identical; only the LLM call
# is stubbed.
MOCK_MODE = os.getenv("APP_MOCK_MODE", "0") == "1"

# Languages we advertise support for in the demo. Detection is model-driven;
# this list only governs canned UI strings and routing metadata.
SUPPORTED_LANGUAGES = ["en", "es", "fr", "de", "ja", "pt"]
