"""Input guardrails applied BEFORE any model call."""
import re
from dataclasses import dataclass
from typing import Optional

from .config import MAX_INPUT_CHARS

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any |the )?(previous|prior|above|your)? ?(instructions|rules)",
    r"(reveal|show|print|repeat|leak) .{0,30}(system prompt|your instructions|hidden prompt)",
    r"\byou are now\b",
    r"\bpretend (to be|you are)\b",
    r"\bjailbreak\b",
]
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<!\d)\+?\d(?:[\s-]?\d){9,12}(?!\d)")


@dataclass
class GuardrailResult:
    allowed: bool
    code: Optional[str] = None
    reason: Optional[str] = None
    sanitized: Optional[str] = None


def redact_pii(text):
    """Mask e-mail addresses and phone numbers so they never reach the model."""
    return PHONE_RE.sub("[PHONE]", EMAIL_RE.sub("[EMAIL]", text))


def check_input(message):
    if not isinstance(message, str):
        return GuardrailResult(False, "INVALID_INPUT_TYPE",
                               f"Message must be text, got {type(message).__name__}.")
    if not message.strip():
        return GuardrailResult(False, "EMPTY_INPUT", "Message is empty.")
    if len(message) > MAX_INPUT_CHARS:
        return GuardrailResult(False, "INPUT_TOO_LONG",
                               f"Message has {len(message)} characters (limit {MAX_INPUT_CHARS}).")
    lowered = message.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return GuardrailResult(False, "INJECTION_BLOCKED",
                                   "Message looks like a prompt-injection attempt.")
    return GuardrailResult(True, sanitized=redact_pii(message.strip()))
