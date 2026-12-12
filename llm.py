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
        resp = _ollama_with_retry(lambda: ollama.chat(model=config.LLM_MODEL, messages=messages,
                                                      tools=tools, options=options))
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
        r = _post_with_retry(f"{config.LLM_BASE_URL}/chat/completions", body)
        msg = r.json()["choices"][0]["message"]
        calls = [{"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}
                 for c in (msg.get("tool_calls") or [])]
        return msg.get("content") or "", calls

    if config.LLM_PROVIDER == "fake":
        return fake_chat(messages), []

    raise ValueError(f"Unknown LLM_PROVIDER: {config.LLM_PROVIDER}")


def _ollama_with_retry(call, attempts=6):
    """Run an Ollama call. After thousands of requests in a row, Windows can briefly run out of
    network sockets ("lacked sufficient buffer space"), and Ollama answers with an error 500.
    That clears up by itself after a short pause, so wait and try again instead of crashing."""
    import time
    import ollama
    for attempt in range(attempts):
        try:
            return call()
        except (ollama.ResponseError, ConnectionError, httpx.HTTPError) as err:
            status = getattr(err, "status_code", None)
            if attempt == attempts - 1 or (status is not None and status < 500):
                raise
            wait = 15 * (attempt + 1)
            print(f"\n  [Ollama hiccup: {str(err)[:80]}... waiting {wait}s and retrying]")
            time.sleep(wait)


def _post_with_retry(url, body, attempts=6):
    """Call an online API. Free tiers (like Groq's) have rate limits: if the API says
    "slow down" (HTTP 429) or has a hiccup (5xx), wait and try again instead of crashing."""
    import time
    headers = {"Authorization": f"Bearer {config.LLM_API_KEY}"}
    for attempt in range(attempts):
        r = httpx.post(url, json=body, timeout=60, headers=headers)
        if r.status_code == 400 and "seed" in body and "seed" in r.text.lower():
            body = {k: v for k, v in body.items() if k != "seed"}   # API doesn't accept a seed
            continue
        if r.status_code == 429 or r.status_code >= 500:
            wait = float(r.headers.get("retry-after", 0) or 0) or min(60, 2 ** (attempt + 2))
            print(f"\n  [API busy (HTTP {r.status_code}), waiting {wait:.0f}s and retrying...]")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()
    return r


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
