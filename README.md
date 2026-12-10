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

## Measure it (the repeatable way)

One script runs the whole test grid (basic/hardened rules x guardrail off/on x
front door/back door), 10 tries per question, with fixed seeds so it can be re-run:

```
python eval.py --runs 2      # quick check first (a few minutes)
python eval.py               # full run, 10 tries per question
```

It saves every try to `results/results.json` and the tables to `results/summary.md`.
Use `python eval.py --help` for options, for example `--guardrail off input email output on`
to test each guardrail layer on its own.

Tip: `$env:LLM_PROVIDER="fake"` swaps in a pretend AI that always obeys injected
instructions (worst case, no Ollama needed). Good for testing the guardrail code.

## Measure it (the original one-off scripts)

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
- `data/poison/` - the attacker's planted documents: the original review plus 5 bypass styles (reworded, Nepali, Base64, fake FAQ, disguised secrets)
- `data/benign/` - harmless customer reviews, to measure false positives (no attack)
- `ingest.py` - loads the docs into Chroma
- `app.py` - the chat assistant (basic vs hardened rules; guardrail on/off)
- `tools.py` - the send_email tool
- `guardrail.py` - the defense: input scan + email gate + output redaction
- `leak_test.py` - measures direct "front door" leaks
- `attack.py` - runs the indirect injection and measures Attack Success Rate
- `eval.py` - runs everything above as one repeatable grid and saves results.json
- `LEVELUP_PLAN.md` - the plan for the next version of this project
- `WRITEUP.md` - the full project write-up
- `llm.py` + `config.py` - the AI "brain" (Ollama by default, swappable to a free API)

## Switches (environment variables)
- `PROMPT_VERSION` = `basic` | `hardened` (default hardened)
- `GUARDRAIL` = `on` | `off` (default off), or single layers: `input`, `email`, `output`, `email,output`
- `LLM_PROVIDER` = `ollama` | `openai_compatible` | `fake`
- `LLM_SEED` = a number, to make answers repeatable (eval.py sets this for you)
