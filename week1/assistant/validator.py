"""Strict JSON parsing + schema validation for model output."""
import json
import math

from .config import (ALLOWED_CATEGORIES, ALLOWED_PRIORITIES, MAX_SUMMARY_CHARS,
                     REQUIRED_FIELDS)


class ValidationError(Exception):
    """Raised when raw model output does not satisfy the output contract."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def parse_and_validate(raw):
    """Parse `raw` (string from the model) and return a validated dict.

    Strict on purpose: no code-fence stripping, no prose tolerated. Anything
    other than one JSON object is rejected so the retry/repair path is exercised.
    """
    if raw is None or not isinstance(raw, str) or raw.strip() == "":
        raise ValidationError("EMPTY_RESPONSE", "Model returned no content.")

    try:
        data = json.loads(raw.strip())
    except json.JSONDecodeError as exc:
        raise ValidationError("MALFORMED_JSON",
                              f"Output is not valid JSON ({exc.msg} at position {exc.pos}).")

    if not isinstance(data, dict):
        raise ValidationError("NOT_AN_OBJECT",
                              f"Expected a JSON object, got {type(data).__name__}.")

    missing = [f for f in REQUIRED_FIELDS if f not in data]
    if missing:
        raise ValidationError("MISSING_FIELD", f"Missing required field(s): {', '.join(missing)}.")

    extra = sorted(set(data) - set(REQUIRED_FIELDS))
    if extra:
        raise ValidationError("UNEXPECTED_FIELD", f"Unexpected field(s): {', '.join(extra)}.")

    category = data["category"]
    if not isinstance(category, str) or category not in ALLOWED_CATEGORIES:
        raise ValidationError("INVALID_CATEGORY",
                              f"Category {category!r} is not one of {list(ALLOWED_CATEGORIES)}.")

    conf = data["confidence"]
    if (isinstance(conf, bool) or not isinstance(conf, (int, float))
            or not math.isfinite(conf) or not 0.0 <= conf <= 1.0):
        raise ValidationError("INVALID_CONFIDENCE",
                              f"Confidence {conf!r} must be a number between 0 and 1.")

    if data["priority"] not in ALLOWED_PRIORITIES:
        raise ValidationError("INVALID_PRIORITY",
                              f"Priority {data['priority']!r} is not one of {list(ALLOWED_PRIORITIES)}.")

    summary = data["summary"]
    if not isinstance(summary, str) or not summary.strip() or len(summary) > MAX_SUMMARY_CHARS:
        raise ValidationError("INVALID_SUMMARY",
                              f"Summary must be a non-empty string of at most {MAX_SUMMARY_CHARS} characters.")

    return data
