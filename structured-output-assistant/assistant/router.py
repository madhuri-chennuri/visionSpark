"""Routing pipeline: guardrails -> prompt -> model -> validation -> retry -> decision."""
from .config import MAX_RETRIES, MIN_CONFIDENCE
from .guardrails import check_input
from .prompts import build_prompt, repair_message
from .validator import ValidationError, parse_and_validate


def _result(status, llm, version, **kw):
    base = {"status": status, "category": None, "result": None, "reason_code": None,
            "reason": None, "attempts": 0, "errors": [], "route_to": None,
            "source": llm.source, "prompt_version": version}
    base.update(kw)
    return base


def route_message(message, llm, prompt_version="v2", max_retries=MAX_RETRIES):
    """Return a result dict. status is one of: ok | needs_review | rejected | error."""
    guard = check_input(message)
    if not guard.allowed:
        return _result("rejected", llm, prompt_version, reason_code=guard.code,
                       reason=guard.reason, route_to="human_review")

    prompt = build_prompt(prompt_version, guard.sanitized)
    conversation = list(prompt["messages"])
    errors, data = [], None

    for attempt in range(max_retries + 1):
        meta = {"original_message": guard.sanitized, "attempt": attempt,
                "prompt_version": prompt_version}
        try:
            raw = llm.complete(prompt["system"], conversation, meta)
        except Exception as exc:  # network / provider failure
            errors.append({"attempt": attempt, "code": "LLM_CALL_FAILED", "message": str(exc)})
            continue
        try:
            data = parse_and_validate(raw)
            attempts = attempt + 1
            break
        except ValidationError as ve:
            errors.append({"attempt": attempt, "code": ve.code, "message": ve.message})
            conversation = conversation + [
                {"role": "assistant", "content": raw if raw and raw.strip() else "(empty response)"},
                {"role": "user", "content": repair_message(ve)}]
    else:
        last = errors[-1]
        return _result("error", llm, prompt_version, reason_code=last["code"],
                       reason=last["message"], attempts=max_retries + 1, errors=errors,
                       route_to="human_review")

    if data["confidence"] < MIN_CONFIDENCE:
        return _result("needs_review", llm, prompt_version, category=data["category"], result=data,
                       reason_code="LOW_CONFIDENCE",
                       reason=f"Confidence {data['confidence']} is below {MIN_CONFIDENCE}.",
                       attempts=attempts, errors=errors, route_to="human_review")
    return _result("ok", llm, prompt_version, category=data["category"], result=data,
                   attempts=attempts, errors=errors, route_to=data["category"])
