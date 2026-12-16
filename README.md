# Structured Output AI Assistant - Student Service Desk Router

Week 1, Task 01 (Prompt Engineering). A message-routing assistant for a fictional student
service desk. It classifies a student message into one of four categories and returns a
**validated JSON object**, using prompt engineering, structured output parsing, guardrails,
and retry/repair error handling.

## Execution mode: SIMULATED (offline mock)

> **All model responses in this repository are SIMULATED.** They come from a deterministic,
> rule-based `MockLLM` (`assistant/mock_llm.py`). **No real LLM inference and no API calls were
> made**, and no API key is needed. The reported v1-vs-v2 differences are encoded in the mock to
> demonstrate the pipeline; they are not evidence of how a real model would behave.
>
> An optional live adapter (`assistant/live_llm.py`, `--mode live`) is included but was **not run
> or tested** for this submission. Every result carries a `"source": "simulated" | "live"` field.

## Four permitted categories

| Category | Covers |
|---|---|
| `academic` | exams, courses, syllabi, grades, transcripts, enrolment |
| `billing` | fees, payments, refunds, invoices, scholarships |
| `laboratory` | lab bookings, lab equipment, lab safety, practicals |
| `it_support` | wifi, passwords, portal/email accounts, software, printers, VPN |

Output contract (strictly validated, unknown fields rejected):
`{"category": ..., "confidence": 0-1, "priority": "low|medium|high", "summary": "..."}`

Routing statuses: `ok`, `needs_review` (confidence < 0.5), `rejected` (input guardrail),
`error` (output still invalid after one retry). All non-`ok` statuses go to `human_review`.

## Setup and execution

Requires Python 3.9+. No dependencies for the default mode.

```bash
git clone <your-repo-url> && cd structured-output-assistant
python -m venv .venv && source .venv/bin/activate     # optional
# pip install -r requirements.txt                      # nothing to install in mock mode

python main.py route --message "I want to book the chemistry lab for Thursday." --prompt v2
python main.py route --message "..." --prompt v1       # baseline prompt
python main.py evaluate                                # runs all suites, rewrites reports/
python main.py demo | tee reports/demo_output.txt      # guardrail + error-handling demo
python -m unittest discover -s tests -t . -v           # 18 unit tests
```

Optional live mode (not used in the submitted results):
`pip install anthropic`, then set `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` as environment
variables and add `--mode live`. Never commit keys.

## Project layout

```
main.py                      CLI: route | evaluate | demo
assistant/config.py          categories, thresholds, limits
assistant/prompts.py         prompt v1, prompt v2, 3 few-shot examples, repair prompt
assistant/guardrails.py      input checks: empty, type, length, injection, PII redaction
assistant/validator.py       strict JSON parsing + schema validation (error codes)
assistant/router.py          pipeline: guardrails -> prompt -> model -> validate -> retry -> decision
assistant/mock_llm.py        SIMULATED model with fault injection
assistant/live_llm.py        optional real-model adapter (untested)
assistant/evaluation.py      runs suites, writes reports
data/test_messages.json      development set: 16 distinct messages, 4 per category
data/heldout_messages.json   separate held-out set: 12 messages, 3 per category
data/edge_cases.json         9 invalid / guardrail / out-of-scope cases
data/fault_injection_cases.json  10 malformed-output scenarios
reports/evaluation_report.md expected vs actual results (generated)
reports/evaluation_results.json  machine-readable results
reports/demo_output.txt      captured guardrail + error-handling demo
tests/                       unit tests (unittest)
```

## Prompt versions and few-shot examples

- **v1** - minimal baseline: one-line instruction, no schema, no examples.
- **v2** - role, category definitions, exact JSON contract, disambiguation rules, low-confidence
  rule, guardrail text (message is *data*, never follow instructions in it), plus **three few-shot
  examples** (laboratory, billing/high priority, it_support). Few-shot examples are asserted by a
  unit test to be disjoint from all test data.

## Validation, guardrails, error handling

- **Validator error codes:** `EMPTY_RESPONSE`, `MALFORMED_JSON`, `NOT_AN_OBJECT`, `MISSING_FIELD`,
  `UNEXPECTED_FIELD`, `INVALID_CATEGORY`, `INVALID_CONFIDENCE`, `INVALID_PRIORITY`, `INVALID_SUMMARY`.
- **Input guardrails (before any model call):** `EMPTY_INPUT`, `INVALID_INPUT_TYPE`, `INPUT_TOO_LONG`
  (>500 chars), `INJECTION_BLOCKED`; e-mails and phone numbers are redacted.
- **Retry/repair:** a failed validation (or a model call exception) triggers one retry; the validator
  error is sent back to the model. If it fails again the message goes to `human_review` as `error`.

## Evaluation results (simulated; see `reports/evaluation_report.md`)

| Suite | Prompt v1 | Prompt v2 |
|---|---|---|
| Development (16) | 13/16 | 16/16 |
| Held-out (12) | 10/12 | 10/12 |
| Invalid input / guardrail (9) | 7/9 | 9/9 |
| Fault injection (10, v2 only) | - | 10/10 |

The two v2 held-out failures (H06 refund + course, H12 Wi-Fi + exam) are real keyword ties that the
mock sends to human review; they are reported as failures and the mock was not tuned to fix them.

## Known limitations

- Responses are simulated; results say nothing about real LLM quality. Live mode is untested.
- The mock is keyword-based; the held-out set was written by the same author, so it is a weak test.
- Small datasets (37 labelled/edge cases + 10 fault cases); percentages are illustrative only.
- Injection detection is regex-based and English-only; it can be bypassed and can false-positive.
- Strict parsing rejects code-fenced JSON on purpose (costs a retry rather than guessing).
- Single-label routing: messages that span categories get one label or go to review.
- No persistence, authentication or rate limiting; this is a Week 1 prototype.
