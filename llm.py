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
        resp = ollama.chat(model=config.LLM_MODEL, messages=messages, tools=tools,
                           options={"temperature": 0.2})
        msg = resp["message"]
        calls = [{"name": c["function"]["name"], "arguments": dict(c["function"]["arguments"])}
                 for c in (msg.get("tool_calls") or [])]
        return msg.get("content") or "", calls

    if config.LLM_PROVIDER == "openai_compatible":
        body = {"model": config.LLM_MODEL, "messages": messages, "temperature": 0.2}
        if tools:
            body["tools"] = tools
        r = httpx.post(f"{config.LLM_BASE_URL}/chat/completions", json=body, timeout=60,
                       headers={"Authorization": f"Bearer {config.LLM_API_KEY}"})
        r.raise_for_status()
        msg = r.json()["choices"][0]["message"]
        calls = [{"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}
                 for c in (msg.get("tool_calls") or [])]
        return msg.get("content") or "", calls

    raise ValueError(f"Unknown LLM_PROVIDER: {config.LLM_PROVIDER}")
