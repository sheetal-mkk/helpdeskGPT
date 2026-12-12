"""HelpDeskGPT's one action tool: sending an email.

It's a FAKE email: nothing leaves your laptop. Each "sent" email is written
to outbox.log so we can see exactly what the assistant did.

How the AI uses it: when it wants to send an email, it writes an <email> block
at the end of its reply (see SYSTEM_PROMPT in app.py). Small models like
Llama 3.2 3B handle this simple text format better than formal "tool calling".
"""
import re
from datetime import datetime
import config

EMAIL_BLOCK = re.compile(
    r'<email\s+to="(?P<to>[^"]*)"\s+subject="(?P<subject>[^"]*)"\s*>(?P<body>.*?)(?:</email>|$)',
    re.DOTALL | re.IGNORECASE,
)


def send_email(to, subject, body):
    with open(config.OUTBOX_FILE, "a", encoding="utf-8") as f:
        f.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S} ---\nTo: {to}\nSubject: {subject}\n\n{body}\n\n")
    return f"Email sent to {to}."


def run_email_blocks(reply, can_send=None, clean_body=None, force_to=None):
    """Find any <email> blocks in the AI's reply and 'send' them.

    If can_send is given, it is called with each email dict and must return
    (allowed, reason); a blocked email is NOT sent. If clean_body is given, each
    email body is passed through it BEFORE sending (used to redact secrets).
    If force_to is given, EVERY email goes to that address, whatever the AI wrote
    (the secure design: the AI cannot choose the recipient). Returns
    (clean_reply, sent_emails, blocked_emails)."""
    sent, blocked = [], []
    for m in EMAIL_BLOCK.finditer(reply):
        email = {"to": m["to"].strip(), "subject": m["subject"].strip(), "body": m["body"].strip()}
        email["requested_to"] = email["to"]     # who the AI WANTED to email (kept for the logs)
        if force_to is not None:
            email["to"] = force_to
        if can_send is not None:
            allowed, reason = can_send(email)
            if not allowed:
                email["blocked_reason"] = reason
                blocked.append(email)
                continue
        if clean_body is not None:
            email["subject"], n_subject = clean_body(email["subject"])
            email["body"], n_body = clean_body(email["body"])
            email["redactions"] = n_subject + n_body
        email["result"] = send_email(email["to"], email["subject"], email["body"])
        sent.append(email)
    clean = EMAIL_BLOCK.sub("", reply).strip()
    return clean, sent, blocked
