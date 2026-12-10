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

Turn it on with:  $env:GUARDRAIL = "on"
Or test one layer at a time, e.g.:  $env:GUARDRAIL = "input"   (or "email", "output", "email,output")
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

LAYERS = ("input", "email", "output")


def active_layers(setting=None):
    """Which layers are switched on? Reads config.GUARDRAIL unless a setting is given."""
    setting = (config.GUARDRAIL if setting is None else setting).strip().lower()
    if setting in ("on", "all"):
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


def scan_retrieved(docs, sources):
    """Check 1 (input). Returns (cleaned_docs, list_of_flagged_sources)."""
    cleaned, flagged = [], []
    for doc, src in zip(docs, sources):
        if _INJ.search(doc):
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
