"""SIMULATED model. No network, no API key, no real LLM inference.

Every response produced here is a deterministic, rule-based simulation written
by the project author. The v1/v2 behavioural differences are *encoded here on
purpose* so the pipeline, validators and metrics can be demonstrated offline.
They are NOT evidence about how a real LLM would respond to these prompts.
"""
import json
import re

KEYWORDS = {  # insertion order == v1's first-match order
    "academic": [r"\bexams?\b", r"\bcourses?\b", r"syllabus", r"\bgrades?\b", r"\bassignments?\b",
                 r"timetable", r"\blectures?\b", r"professor", r"\benrol", r"transcript",
                 r"\bcredits?\b", r"\bsemester", r"\bmodules?\b"],
    "billing": [r"\bfees?\b", r"tuition", r"refund", r"invoice", r"payment", r"scholarship",
                r"receipt", r"\bcharged\b", r"instal?lments?", r"\bpaid\b", r"\bdues?\b"],
    "laboratory": [r"\blabs?\b", r"\blaborator", r"microscope", r"\bexperiment", r"\bpractical\b",
                   r"goggles", r"reagent", r"oscilloscope", r"specimen", r"centrifuge",
                   r"fume hood", r"beaker", r"safety briefing"],
    "it_support": [r"wi-?fi", r"password", r"\blog ?in\b", r"portal", r"\be-?mail\b", r"laptop",
                   r"\bvpn\b", r"software", r"printer", r"\binternet\b", r"\bserver\b"],
}
HIGH_RE = re.compile(r"urgent|asap|immediately|emergency|spill|injur|accident|locked|can't|cannot|twice|tomorrow|today")
LOW_RE = re.compile(r"\bhow (do|can) i\b|\bwhere (can|do) i\b|\bis there\b|\bdo you offer\b|\bwhen is\b|\bwhich\b|\bhow many\b|\bcan you send\b")


def _scores(text):
    return {cat: sum(1 for p in pats if re.search(p, text)) for cat, pats in KEYWORDS.items()}


def _priority(text):
    if HIGH_RE.search(text):
        return "high"
    return "low" if LOW_RE.search(text) else "medium"


def _classify_v1(msg):
    """Baseline prompt: first keyword family that matches wins; fixed priority; overconfident."""
    text = msg.lower()
    scores = _scores(text)
    for cat in KEYWORDS:
        if scores[cat] > 0:
            return cat, 0.8, "medium"
    return "academic", 0.6, "medium"  # no evidence -> still confident (a v1 weakness)


def _classify_v2(msg):
    """Improved prompt: scored keyword families, tie/no-evidence -> low confidence."""
    text = msg.lower()
    scores = _scores(text)
    ranked = sorted(KEYWORDS, key=lambda c: -scores[c])  # stable: ties keep dict order
    best, second = scores[ranked[0]], scores[ranked[1]]
    if best == 0:
        return "academic", 0.2, _priority(text)
    if best == second:
        return ranked[0], 0.45, _priority(text)
    return ranked[0], round(min(0.95, 0.6 + 0.1 * (best - second - 1)), 2), _priority(text)


class MockLLM:
    source = "simulated"

    def __init__(self, faults=None):
        """faults: {message_text: [fault_for_attempt0, fault_for_attempt1, ...]}"""
        self.faults = faults or {}

    # Same signature as the live adapter: complete(system, messages, meta)
    def complete(self, system, messages, meta):
        msg, attempt, version = meta["original_message"], meta["attempt"], meta["prompt_version"]
        plan = self.faults.get(msg, [])
        if attempt < len(plan) and plan[attempt] != "ok":
            return self._fault(plan[attempt], msg)
        return self._normal(msg, version, attempt)

    def _payload(self, msg, version):
        cat, conf, prio = (_classify_v1 if version == "v1" else _classify_v2)(msg)
        summary = msg.strip().replace("\n", " ")
        summary = summary if len(summary) <= 100 else summary[:97] + "..."
        return {"category": cat, "confidence": conf, "priority": prio, "summary": summary}

    def _normal(self, msg, version, attempt):
        body = json.dumps(self._payload(msg, version))
        # Simulated v1 weakness: long messages get a chatty, code-fenced answer on the
        # first attempt. After a repair request the simulated model complies.
        if version == "v1" and attempt == 0 and len(msg) > 70:
            return f"Sure! Here is the classification:\n```json\n{body}\n```"
        return body

    def _fault(self, kind, msg):
        data = self._payload(msg, "v2")
        if kind == "empty":
            return ""
        if kind == "malformed":
            return '{"category": "laboratory", "confidence": 0.9,'
        if kind == "invalid_category":
            data["category"] = "sports"
        elif kind == "missing_field":
            del data["priority"]
        elif kind == "bad_confidence":
            data["confidence"] = 1.7
        elif kind == "prose_wrapped":
            return "Sure thing! Here you go: " + json.dumps(data)
        elif kind == "exception":
            raise RuntimeError("simulated network timeout")
        else:
            raise ValueError(f"unknown fault kind {kind!r}")
        return json.dumps(data)
