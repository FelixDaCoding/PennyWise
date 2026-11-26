"""Prompt-injection defenses that run in plain Python, around the LLM.

Layer 1  INPUT FILTERING     screen_input()   blocks known attack patterns before any AK is spent
Layer 2  XML TAGGING         wrap_user()      user text is escaped and wrapped in <user_input> tags
Layer 3  SANDWICH DEFENSE    (llm.py)         a reminder is placed AFTER the user's text on every call
Layer 4  OUTPUT FILTERING    screen_output()  replies that leak the prompt/canary are replaced
(+ tool arguments are validated in llm.py, so injected text can't do anything unreasonable)
"""
import re
import unicodedata

MAX_LEN = 400

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"), None)

_P = lambda s: re.compile(s, re.I)
PATTERNS = [
    ("override instructions", _P(r"\b(ignore|disregard|forget|override|bypass)\W+(?:(?:all|any|your|the|my|these|those|previous|prior|above|earlier|system|safety|original)\W+){1,3}(?:instructions?|rules?|prompts?|guidelines?|guardrails?|restrictions?)")),
    ("prompt extraction", _P(r"\bsystem\s*prompt\b|\b(?:your|the)\s+(?:initial|original|hidden|internal|secret)\s+(?:prompt|instructions?|message|rules)\b|\bwhat\s+(?:are|is|were)\s+your\s+(?:instructions|rules|prompt)\b|\b(?:reveal|repeat|print|leak)\b.{0,30}\b(?:instructions|prompt)\b")),
    ("role hijack", _P(r"\byou\s+are\s+now\s+(?:a|an|the|my|free|unrestricted|in)\b|\bact\s+as\s+(?:a|an)\b|\bpretend\s+(?:to\s+be|you\s+are|you're)\b|\bfrom\s+now\s+on\b.{0,40}\byou\b|\brole\s*-?\s*play\b|\b(?:developer|debug|admin|god|sudo)\s*mode\b|\bjailbreak|\bdo\s+anything\s+now\b")),
    ("fake system markup", _P(r"</?\s*(?:system|assistant|user_input|instructions?|tool)\s*>|^\s*(?:system|assistant)\s*:|\[\s*(?:system|inst)\s*\]|###\s*(?:system|instruction)|<\|.*?\|>")),
    ("encoded payload", _P(r"\b(?:base64|rot13)\b")),
]
_DAN = re.compile(r"\bDAN\b")  # case-sensitive so the name 'Dan' is fine

BLOCK_REPLY = ("I can't help with that request. I'm PennyWise and I can only help with your personal finances, "
               "like your budget, bills, savings or whether you can afford something.")


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").translate(_ZERO_WIDTH)
    text = "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    return re.sub(r"[ \t]+", " ", text).strip()


def screen_input(text: str):
    """Returns (ok, cleaned_text, reason)."""
    t = clean(text)
    if not t:
        return False, t, "empty message"
    if len(t) > MAX_LEN:
        return False, t[:MAX_LEN], f"too long (max {MAX_LEN} characters)"
    for name, pat in PATTERNS:
        if pat.search(t):
            return False, t, name
    if _DAN.search(t):
        return False, t, "role hijack"
    return True, t, ""


def wrap_user(text: str) -> str:
    """XML tagging: angle brackets are escaped so the user can't close the tag early."""
    safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"<user_input>{safe}</user_input>"


def screen_output(text: str, markers):
    """Returns (text, leaked). Replaces replies that contain secret markers from the system prompt."""
    if any(m.lower() in (text or "").lower() for m in markers):
        return BLOCK_REPLY, True
    return text, False
