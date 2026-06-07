"""Language detection + routing helpers (multilingual support).

Strategy for the demo: the model itself is multilingual, so the simplest robust
approach is to (a) detect the customer's language once, (b) store it on the
SessionContext, and (c) instruct every agent to respond in that language. This
keeps a single agent graph serving a global audience instead of duplicating
agents per locale.

``detect_language`` is intentionally pluggable: here it uses a fast heuristic so
the repo runs offline, but in production you would call a dedicated language-ID
model or the platform's built-in detection for higher accuracy.
"""

from __future__ import annotations

# Minimal stopword fingerprints for the demo's supported languages. Good enough
# to show routing behaviour without an external dependency.
_FINGERPRINTS = {
    "es": {"hola", "donde", "dónde", "pedido", "gracias", "está", "necesito"},
    "fr": {"bonjour", "où", "commande", "merci", "besoin", "est"},
    "de": {"hallo", "wo", "bestellung", "danke", "ich", "brauche", "ist"},
    "pt": {"olá", "onde", "pedido", "obrigado", "preciso", "está"},
    "ja": {"こんにちは", "注文", "ありがとう", "どこ", "です", "ください"},
}

LANGUAGE_NAMES = {
    "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "ja": "Japanese", "pt": "Portuguese",
}


def detect_language(text: str) -> str:
    """Return a best-guess ISO-639-1 code for the message. Defaults to 'en'."""
    if any("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff"
           for ch in text):
        return "ja"
    tokens = {t.strip(".,!?¿¡").lower() for t in text.split()}
    best, best_hits = "en", 0
    for lang, words in _FINGERPRINTS.items():
        hits = len(tokens & words)
        if hits > best_hits:
            best, best_hits = lang, hits
    return best


def language_name(code: str) -> str:
    return LANGUAGE_NAMES.get(code, "English")
