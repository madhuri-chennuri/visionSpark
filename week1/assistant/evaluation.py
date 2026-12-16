"""Runs all test suites against prompt v1 and v2 and writes the evaluation report."""
import datetime
import json
import os
from collections import defaultdict

from .config import ALLOWED_CATEGORIES
from .mock_llm import MockLLM
from .router import route_message

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
SUITES = [("dev", "test_messages.json", "Development test set (16 messages, 4 per category)"),
          ("heldout", "heldout_messages.json", "Held-out test set (12 messages, 3 per category)"),
          ("edge", "edge_cases.json", "Invalid input & guardrail cases"),
          ("faults", "fault_injection_cases.json", "Malformed / invalid model-output cases (fault injection)")]


def load(filename):
    with open(os.path.join(DATA_DIR, filename), encoding="utf-8") as fh:
        return json.load(fh)


def fmt_expected(case):
    st = case["expected_status"]
    if st == "ok":
        return f"ok/{case['expected_category']}"
    return f"{st}/{case.get('expected_reason_code', '-')}"


def fmt_actual(res):
    return f"ok/{res['category']}" if res["status"] == "ok" else f"{res['status']}/{res['reason_code']}"


def run_case(case, version):
    faults = {case["message"]: case["faults"]} if case.get("faults") else {}
    res = route_message(case["message"], MockLLM(faults=faults), prompt_version=version)
    passed = fmt_expected(case) == fmt_actual(res)
    if "expected_attempts" in case:
        passed = passed and res["attempts"] == case["expected_attempts"]
    return {"case": case, "result": res, "expected": fmt_expected(case),
            "actual": fmt_actual(res), "passed": passed}


def run_all():
    out = {}
    for key, filename, _ in SUITES:
        cases = load(filename)
        versions = ["v2"] if key == "faults" else ["v1", "v2"]
        out[key] = {v: [run_case(c, v) for c in cases] for v in versions}
    return out


def _cell(text, limit=58):
    text = "<null>" if text is None else str(text).replace("\n", " ").replace("|", "\\|")
    return text if len(text) <= limit else text[:limit - 3] + "..."


def _pct(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def _first_pass(rows):
    reached = [r for r in rows if r["result"]["status"] != "rejected"]
    clean = [r for r in reached if not r["result"]["errors"]]
    return len(clean), len(reached)


def build_report(results):
    L = []
    L.append("# Evaluation Report - Structured Output AI Assistant\n")
    L.append(f"- **Run date:** {datetime.date.today().isoformat()}")
    L.append("- **Execution mode: SIMULATED (mock model).** Every 'model response' below was produced by the "
             "rule-based `MockLLM` in `assistant/mock_llm.py`. **No real LLM inference and no API calls were made.**")
    L.append("- Expected vs actual format: `status/category` for accepted messages, `status/reason_code` otherwise.")
    L.append("- Routing statuses: `ok` (routed to a category queue), `needs_review` (valid JSON but confidence < 0.5), "
             "`rejected` (blocked by an input guardrail), `error` (model output still invalid after retry). "
             "All non-`ok` statuses go to human review.\n")

    L.append("## 1. Summary\n")
    L.append("| Suite | Cases | Prompt v1 pass | Prompt v2 pass |")
    L.append("|---|---|---|---|")
    for key, _, title in SUITES:
        s = results[key]
        n = len(s["v2"])
        v1 = _pct(sum(r["passed"] for r in s["v1"]), n) if "v1" in s else "not run (v2 only)"
        L.append(f"| {title} | {n} | {v1} | {_pct(sum(r['passed'] for r in s['v2']), n)} |")
    L.append("")
    L.append("**First-pass validity** (share of messages that reached the model whose first reply passed validation, "
             "no retry needed):\n")
    L.append("| Suite | Prompt v1 | Prompt v2 |")
    L.append("|---|---|---|")
    for key in ("dev", "heldout"):
        a, b = _first_pass(results[key]["v1"]), _first_pass(results[key]["v2"])
        L.append(f"| {key} | {_pct(*a)} | {_pct(*b)} |")
    L.append("")

    # per-category accuracy for the two labelled sets
    L.append("## 2. Per-category accuracy (dev + held-out combined)\n")
    L.append("| Category | v1 correct | v2 correct |")
    L.append("|---|---|---|")
    for cat in ALLOWED_CATEGORIES:
        cells = []
        for v in ("v1", "v2"):
            rows = [r for k in ("dev", "heldout") for r in results[k][v]
                    if r["case"]["expected_category"] == cat]
            cells.append(_pct(sum(r["passed"] for r in rows), len(rows)))
        L.append(f"| {cat} | {cells[0]} | {cells[1]} |")
    L.append("")

    n = 3
    titles = {"dev": "Development set", "heldout": "Held-out set (not used to design prompts or the mock)",
              "edge": "Invalid input & guardrail cases"}
    for key in ("dev", "heldout", "edge"):
        L.append(f"## {n}. {titles[key]} - expected vs actual\n")
        L.append("| ID | Message | Expected | v1 actual | v1 | v2 actual | v2 |")
        L.append("|---|---|---|---|---|---|---|")
        for r1, r2 in zip(results[key]["v1"], results[key]["v2"]):
            L.append(f"| {r1['case']['id']} | {_cell(r1['case']['message'])} | `{r1['expected']}` | "
                     f"`{r1['actual']}` | {'PASS' if r1['passed'] else 'FAIL'} | "
                     f"`{r2['actual']}` | {'PASS' if r2['passed'] else 'FAIL'} |")
        L.append("")
        n += 1

    L.append(f"## {n}. Malformed / invalid model output (fault injection, prompt v2)\n")
    L.append("The simulated model is told to misbehave on specific attempts; the validator must catch it and the "
             "retry/repair loop must recover (or fail safely to human review).\n")
    L.append("| ID | Injected faults (attempt 1, 2) | Expected | Actual | Attempts | Validator error trail | Result |")
    L.append("|---|---|---|---|---|---|---|")
    for r in results["faults"]["v2"]:
        trail = " -> ".join(e["code"] for e in r["result"]["errors"]) or "-"
        L.append(f"| {r['case']['id']} | {', '.join(r['case']['faults'])} | `{r['expected']}` | `{r['actual']}` | "
                 f"{r['result']['attempts']} (expected {r['case']['expected_attempts']}) | {trail} | "
                 f"{'PASS' if r['passed'] else 'FAIL'} |")
    L.append("")
    n += 1

    L.append(f"## {n}. Failure analysis\n")
    any_fail = False
    for key in ("dev", "heldout", "edge", "faults"):
        for v, rows in results[key].items():
            for r in rows:
                if not r["passed"]:
                    any_fail = True
                    L.append(f"- **{r['case']['id']} / prompt {v}** - \"{_cell(r['case']['message'], 90)}\": "
                             f"expected `{r['expected']}`, got `{r['actual']}`.")
    if not any_fail:
        L.append("- No failures.")
    L.append("")
    L.append("## " + str(n + 1) + ". How to read these results (limitations)\n")
    L.append("- The simulated model is keyword-based. The v1-vs-v2 gap is **built into the mock** to demonstrate the "
             "evaluation pipeline; it does **not** measure how well the prompts would work on a real LLM.")
    L.append("- The held-out set was written after the dev set and the mock was **not edited** after seeing held-out "
             "results, but the same author wrote the keywords and the messages, so it is only a weak generalisation test.")
    L.append("- Cases with competing keywords (for example refund + course, Wi-Fi + exam) are genuinely ambiguous; "
             "the v2 mock sends exact ties to human review at confidence 0.45 rather than guessing.")
    L.append("- Datasets are small (37 labelled and edge cases plus 10 fault-injection cases); percentages are illustrative, not statistically meaningful.")
    return "\n".join(L) + "\n"


def run_and_write(out_dir=None):
    out_dir = out_dir or os.path.join(ROOT, "reports")
    os.makedirs(out_dir, exist_ok=True)
    results = run_all()
    report = build_report(results)
    with open(os.path.join(out_dir, "evaluation_report.md"), "w", encoding="utf-8") as fh:
        fh.write(report)
    flat = {k: {v: [{"id": r["case"]["id"], "expected": r["expected"], "actual": r["actual"],
                     "passed": r["passed"], "attempts": r["result"]["attempts"],
                     "errors": r["result"]["errors"], "source": r["result"]["source"]} for r in rows]
                for v, rows in vs.items()} for k, vs in results.items()}
    with open(os.path.join(out_dir, "evaluation_results.json"), "w", encoding="utf-8") as fh:
        json.dump({"execution_mode": "simulated", "results": flat}, fh, indent=2)
    return results
