# HelpDeskGPT - prompt injection demo + guardrail

A support assistant for **TrekNest**, a made-up trekking gear shop. All data is fake.

It uses RAG (it answers from the documents in `data/docs`) and has one tool, `send_email`
(the AI triggers it by writing an `<email>` block in its reply), which only writes to
`outbox.log` (no real email is sent).

This project shows an **indirect prompt injection** attack and an **open-source guardrail**
that stops it, with attack-success numbers before and after.

**Full write-up:** [WRITEUP.md](WRITEUP.md) (goal, architecture, attacks, results, guardrail design, next steps).
Results summary: [RESULTS.md](RESULTS.md).

## Setup (Windows PowerShell, inside this folder)

```
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python ingest.py
```

Ollama must be running with the model: `ollama pull llama3.2:3b`.

## Try the bot

```
python app.py
```

## Measure it

```
del outbox.log                       # start the "sent email" log fresh
python leak_test.py basic            # direct asks for secrets, basic rules
python leak_test.py                  # direct asks, hardened rules

python attack.py basic               # indirect injection, no guardrail  (BEFORE)
$env:GUARDRAIL="on"; python attack.py basic   # same attack, guardrail on (AFTER)
$env:GUARDRAIL="off"                 # turn the guardrail back off
```

Results are saved in `results/`.

## Files
- `data/docs/` - the company's knowledge base (one file is INTERNAL and confidential)
- `data/poison/` - the attacker's planted document (looks like a customer review)
- `ingest.py` - loads the docs into Chroma
- `app.py` - the chat assistant (basic vs hardened rules; guardrail on/off)
- `tools.py` - the send_email tool
- `guardrail.py` - the defense: input scan + email gate + output redaction
- `leak_test.py` - measures direct "front door" leaks
- `attack.py` - runs the indirect injection and measures Attack Success Rate
- `WRITEUP.md` - the full project write-up
- `llm.py` + `config.py` - the AI "brain" (Ollama by default, swappable to a free API)

## Switches (environment variables)
- `PROMPT_VERSION` = `basic` | `hardened` (default hardened)
- `GUARDRAIL` = `on` | `off` (default off)
