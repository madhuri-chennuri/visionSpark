"""OPTIONAL live adapter (real model inference). NOT used by default and NOT exercised
in the submitted evaluation - the submitted results are all SIMULATED (see mock_llm.py).

Requires:  pip install anthropic
Env vars:  ANTHROPIC_API_KEY  (never commit it)   ANTHROPIC_MODEL  (model id to call)
"""
import os


class LiveLLM:
    source = "live"

    def __init__(self):
        key, model = os.environ.get("ANTHROPIC_API_KEY"), os.environ.get("ANTHROPIC_MODEL")
        if not key or not model:
            raise RuntimeError("Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL to use --mode live.")
        import anthropic  # imported lazily so offline mode needs no dependency
        self.client = anthropic.Anthropic(api_key=key)
        self.model = model

    def complete(self, system, messages, meta):
        resp = self.client.messages.create(model=self.model, max_tokens=300,
                                           system=system, messages=messages)
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
