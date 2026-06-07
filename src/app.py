"""Interactive CLI for the unified retail agent.

Usage:
    python -m src.app                 # web channel, text
    python -m src.app --channel phone # simulate a voice call (concise replies)

Type 'quit' to exit. The footer after each reply shows which agent answered and
the handoff trail, so a demo audience can *see* routing + context preservation.
"""

from __future__ import annotations

import argparse

from .config import MOCK_MODE
from .db.seed import seed
from .orchestration.engine import ConversationEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Conversational retail agent demo")
    parser.add_argument("--channel", default="web", choices=["web", "phone"])
    parser.add_argument("--no-reseed", action="store_true",
                        help="Skip reseeding the mock database on startup.")
    args = parser.parse_args()

    if not args.no_reseed:
        seed()

    modality = "voice" if args.channel == "phone" else "text"
    engine = ConversationEngine(channel=args.channel, modality=modality)

    mode = "OFFLINE MOCK" if MOCK_MODE else "LIVE (OpenAI)"
    print(f"=== Unified Retail Agent | channel={args.channel} | {mode} ===")
    print("Try: 'Where is my order ORD-50001?' or 'Do you have running shoes "
          "in stock?'  (type 'quit' to exit)\n")

    while True:
        try:
            message = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if message.lower() in {"quit", "exit"}:
            print("Goodbye.")
            break
        if not message:
            continue

        turn = engine.send(message)
        print(f"\nagent> {turn.reply}")
        print(f"   [handled by: {turn.active_agent} | lang="
              f"{engine.context.language} | route: "
              f"{' -> '.join(turn.handoff_trail)}]\n")


if __name__ == "__main__":
    main()
