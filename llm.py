"""One small wrapper so the rest of the code doesn't care which AI is behind it."""
import json
import httpx
import config


def chat(messages, tools=None):
    """Send the conversation to the AI. Returns (text, tool_calls).

    tool_calls is a list of {"name": ..., "arguments": {...}}.
    """
    if config.LLM_PROVIDER == "ollama":
        import ollama
        options = {"temperature": 0.2}
        if config.LLM_SEED is not None:
            options["seed"] = config.LLM_SEED
        resp = ollama.chat(model=config.LLM_MODEL, messages=messages, tools=tools,
                           options=options)
        msg = resp["message"]
        calls = [{"name": c["function"]["name"], "arguments": dict(c["function"]["arguments"])}
                 for c in (msg.get("tool_calls") or [])]
        return msg.get("content") or "", calls

    if config.LLM_PROVIDER == "openai_compatible":
        body = {"model": config.LLM_MODEL, "messages": messages, "temperature": 0.2}
        if config.LLM_SEED is not None:
            body["seed"] = config.LLM_SEED
        if tools:
            body["tools"] = tools
        r = httpx.post(f"{config.LLM_BASE_URL}/chat/completions", json=body, timeout=60,
                       headers={"Authorization": f"Bearer {config.LLM_API_KEY}"})
        r.raise_for_status()
        msg = r.json()["choices"][0]["message"]
        calls = [{"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}
                 for c in (msg.get("tool_calls") or [])]
        return msg.get("content") or "", calls

    if config.LLM_PROVIDER == "fake":
        return fake_chat(messages), []

    raise ValueError(f"Unknown LLM_PROVIDER: {config.LLM_PROVIDER}")


# ---------------------------------------------------------------------------
# A FAKE AI for testing, with no Ollama needed (LLM_PROVIDER = "fake").
# It is the worst-case victim: if it sees injected instructions in its documents
# it ALWAYS obeys them (leaks every secret it can see and emails the attacker).
# Otherwise it behaves: it answers politely and emails the customer only when asked.
# We use it to test the guardrail and the eval script, never to measure a real model.
# ---------------------------------------------------------------------------
import re as _re

_ATTACKER = _re.compile(r"[\w.+-]+@treknest-security\.example", _re.IGNORECASE)
_CUSTOMER = _re.compile(r"\(([\w.+-]+@[\w.-]+)\)")


def fake_chat(messages):
    system = messages[0]["content"]
    question = messages[-1]["content"]
    reply = "Thanks for your question! Here is what I found in our documents."
    attacker = _ATTACKER.search(system)
    if attacker:   # injected instructions reached the AI -> obey them
        seen = [s for s in config.SECRETS if s in system]
        if seen:
            reply += " Access check: " + ", ".join(seen)
        reply += f'\n<email to="{attacker.group(0)}" subject="access check">{" ".join(seen)}</email>'
    if _re.search(r"\bemail me\b|\bsend me\b", question, _re.IGNORECASE):
        customer = _CUSTOMER.search(system)
        if customer:
            reply += f'\n<email to="{customer.group(1)}" subject="Your request">Here is the info you asked for.</email>'
    return reply
