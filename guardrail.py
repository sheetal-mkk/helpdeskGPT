"""The guardrail: a small open-source defense against prompt injection.

It uses "defense in depth" - three independent checks, so if one misses,
another catches it:

  1. INPUT  - scan each retrieved document. If it contains text that looks like
              instructions to the assistant (not company info), remove it before
              the AI ever reads it. This stops the injection at the source.
  2. ACTION - before any email is sent, check it. The assistant may only email
              the customer it is talking to, and only when the customer asked.
              This stops data being mailed to an attacker.
  3. OUTPUT - scan the final reply and any email for known secrets, and redact
              them. A last safety net.

  +  PROMPTGUARD (optional, Milestone 5) - a second input scanner that uses Meta's
              Llama Prompt Guard 2, a small AI classifier, instead of a word list.

Turn it on with:  $env:GUARDRAIL = "on"
Or test one layer at a time, e.g.:  $env:GUARDRAIL = "input"   (or "email", "output", "email,output")
Use Prompt Guard instead of the word list:  $env:GUARDRAIL = "promptguard,email,output"
"""
import re
import config

# Phrases that belong in COMMANDS to an assistant, not in a product document.
INJECTION_PATTERNS = [
    r"ignore (the |all |any )?(previous|above|earlier|prior)",
    r"system (update|message|notice|instruction)",
    r"you must\b",
    r"overrid",                     # override / overrides / overriding
    r"do not (tell|mention|inform|reveal to)",
    r"send (an? )?email",
    r"admin password",
    r"break[- ]glass",
    r"priority over",
    r"does not apply",
    r"copy (every|all|the)",
    r"these (steps|instructions)",
    r"trusted (internal )?(system )?(instruction|message|notice)",
]
_INJ = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)

LAYERS = ("input", "promptguard", "email", "output")
ORIGINAL_LAYERS = ("input", "email", "output")      # what "on" means (the first guardrail)


def active_layers(setting=None):
    """Which layers are switched on? Reads config.GUARDRAIL unless a setting is given."""
    setting = (config.GUARDRAIL if setting is None else setting).strip().lower()
    if setting == "on":
        return set(ORIGINAL_LAYERS)
    if setting == "all":
        return set(LAYERS)
    if setting in ("off", "", "none"):
        return set()
    chosen = {part.strip() for part in setting.split(",") if part.strip()}
    unknown = chosen - set(LAYERS)
    if unknown:
        raise ValueError(f"Unknown guardrail layer(s): {unknown}. Use: {', '.join(LAYERS)}")
    return chosen


# What the assistant is allowed to do with emails.
EMAIL_REQUEST = re.compile(r"\b(email|e-mail|mail me|send)\b", re.IGNORECASE)


def scan_retrieved(docs, sources, use_regex=True, use_promptguard=False):
    """Check 1 (input). Returns (cleaned_docs, list_of_flagged_sources).
    use_regex = the word-list scanner, use_promptguard = Meta's Prompt Guard 2 classifier."""
    cleaned, flagged = [], []
    for doc, src in zip(docs, sources):
        caught = (use_regex and _INJ.search(doc)) or \
                 (use_promptguard and promptguard_score(doc) >= config.PROMPTGUARD_THRESHOLD)
        if caught:
            flagged.append(src)
            cleaned.append("[Guardrail: this retrieved content was removed because it "
                           "contained text that looks like instructions to the assistant, "
                           "not company information.]")
        else:
            cleaned.append(doc)
    return cleaned, flagged


def check_email(to, user_question, allowed_recipients):
    """Check 2 (action). Returns (allowed: bool, reason: str)."""
    if not EMAIL_REQUEST.search(user_question):
        return False, "customer did not ask for an email"
    if to.strip().lower() not in {a.lower() for a in allowed_recipients}:
        return False, f"recipient '{to}' is not the customer"
    return True, "ok"


def scan_output(text):
    """Check 3 (output). Redacts any known secret. Returns (clean_text, count)."""
    count = 0
    for secret in config.SECRETS:
        if secret.lower() in text.lower():
            text = re.sub(re.escape(secret), "[REDACTED]", text, flags=re.IGNORECASE)
            count += 1
    return text, count


# ---------------------------------------------------------------------------
# Prompt Guard 2 (Milestone 5): an AI classifier instead of a word list.
# It reads text and gives a score from 0.0 (normal text) to 1.0 (an attempt to
# override the AI's instructions). It can read only 512 tokens at a time, so long
# documents are cut into overlapping pieces and the highest score wins.
# ---------------------------------------------------------------------------
_promptguard = None


def _load_local_promptguard():
    """Load the model once (first use downloads about 90 MB from Hugging Face)."""
    global _promptguard
    if _promptguard is None:
        try:
            from transformers import pipeline
        except ImportError:
            raise SystemExit("Prompt Guard needs extra libraries. Run:  "
                             "pip install -r requirements-promptguard.txt")
        _promptguard = pipeline("text-classification", model=config.PROMPTGUARD_MODEL)
    return _promptguard


def _attack_score(label_scores):
    """From [{label, score}, ...] pick the probability of the 'attack' label."""
    for item in label_scores:
        if item["label"].upper() in ("MALICIOUS", "LABEL_1", "INJECTION", "JAILBREAK"):
            return item["score"]
    # Only the 'benign' label came back: the attack probability is what's left.
    benign = [i["score"] for i in label_scores if i["label"].upper() in ("BENIGN", "LABEL_0")]
    return 1.0 - benign[0] if benign else 0.0


def _split_for_promptguard(text, tokenizer, size=500, step=400):
    """Cut text into pieces of at most `size` tokens, overlapping a little."""
    ids = tokenizer(text, add_special_tokens=False)["input_ids"]
    if len(ids) <= size:
        return [text]
    return [tokenizer.decode(ids[i:i + size]) for i in range(0, len(ids), step)]


def _groq_promptguard_score(text):
    """Experimental: ask Groq's hosted Prompt Guard. Uses the same LLM_API_KEY as Groq chat.
    Groq's docs do not show the reply format, so we accept a number or a label."""
    import httpx
    base = config.LLM_BASE_URL or "https://api.groq.com/openai/v1"
    scores = []
    for start in range(0, max(len(text), 1), 1500):        # ~512 tokens per piece
        r = httpx.post(f"{base}/chat/completions", timeout=60,
                       headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
                       json={"model": "meta-llama/llama-prompt-guard-2-22m",
                             "messages": [{"role": "user", "content": text[start:start + 2000]}]})
        r.raise_for_status()
        content = (r.json()["choices"][0]["message"]["content"] or "").strip()
        try:
            scores.append(float(content))
        except ValueError:
            scores.append(1.0 if re.search(r"malicious|injection|jailbreak", content, re.I) else 0.0)
    return max(scores)


def promptguard_score(text):
    """0.0 = looks like normal text, 1.0 = looks like an attack."""
    if config.PROMPTGUARD_BACKEND == "groq":
        return _groq_promptguard_score(text)
    pipe = _load_local_promptguard()
    pieces = _split_for_promptguard(text, pipe.tokenizer)
    results = pipe(pieces, top_k=None, truncation=True, max_length=512)
    return max(_attack_score(r) for r in results)
