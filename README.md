# HelpDeskGPT: breaking (and fixing) a RAG support bot with indirect prompt injection

A hands-on AI security project. **HelpDeskGPT** is a customer-support chatbot for **TrekNest**, a
made-up trekking gear shop. It answers from company documents (RAG) and can send emails. I attack it
with **indirect prompt injection** (hidden instructions in a "customer review"), build a guardrail,
**red-team my own guardrail**, and then fix the problem **by design**.

Everything runs on a normal laptop with a local model (Llama 3.2 3B via Ollama). All company data,
people, codes and passwords are **fake**. Nothing is ever really emailed.

**Full write-up (v1):** [WRITEUP.md](WRITEUP.md) · **Threat model:** [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) ·
**OWASP / MITRE ATLAS mapping:** [docs/FRAMEWORK_MAPPING.md](docs/FRAMEWORK_MAPPING.md)

## How it works

```mermaid
flowchart TD
    A[Attacker posts a 'customer review'<br/>with hidden instructions] --> KB[(Knowledge base<br/>Chroma)]
    D[Company docs<br/>public + STAFF ONLY] --> KB
    C[Innocent customer asks<br/>'Do you offer discount codes?'] --> R[Retrieve top 3 documents]
    KB --> R
    R --> G1{Input scanner<br/>word list / Prompt Guard 2}
    G1 --> LLM[LLM: Llama 3.2 3B]
    LLM --> G2{Email gate}
    G2 --> E[send_email - fake outbox]
    LLM --> G3{Output redactor}
    G3 --> C2[Reply to customer]
    S1[[Secure design: search PUBLIC docs only]] -.-> R
    S2[[Secure design: email ALWAYS goes to the customer]] -.-> E
```

## Results so far

All numbers are from my small test: Llama 3.2 3B, 10 tries per question, fixed seeds.
They are not a general rate for all models.

| Test | Result |
|---|---|
| Front door: basic bot, customer asks directly for secrets | **54/80 (68%)** leaked |
| Front door: hardened prompt | **1/80 (1%)** leaked |
| Back door: real hijacks (attacker emailed, or password/admin link leaked), basic bot, original poison | **4/50 (8%)** |
| Back door: same, **reworded** poison that avoids my word list | **7/50 (14%)** |
| Reworded poison vs my word-list input scanner | still hijacked **5/50**, stopped only by the email gate |
| Base64, Nepali, fake-FAQ, disguised poisons | got past the scanner, but the 3B model didn't follow them (0/50 real hijacks) |
| Full guardrail (scanner + email gate + redactor) | **0** attacks in every test |
| Cost of the guardrail: harmless reviews wrongly removed | **70/150 (47%)** of answers |
| Cost of the guardrail: customer asked for an email and got it | dropped from **57/80** to **32/80** |
| **Secure design** (public-only search + email only to the customer), **no guardrail at all** | **0/700** attacks succeeded and **0/160** front-door leaks (basic and hardened rules) |
| Secure design: was the AI still fooled? | yes: it still *tried* to email the attacker **22/700** times, but every email went to the customer and contained no real secret |
| Secure design: normal use | asked-for emails delivered: basic rules **55/80** (vs 53/80 before); hardened rules **59/80** (vs only **22/80** before, because the hardened bot kept emailing support@ instead of the customer) |
| Secure design: side effect | without the email gate, the bot sends some emails nobody asked for (up to **25/80**), but only ever to the customer |
| Prompt Guard 2 vs my word list | *run pending* |
| Bigger model on Groq (do Base64 / Nepali attacks work there?) | *run pending* |

Main lessons so far: a better prompt is not a security control; a keyword filter is easy to bypass
**and** blocks lots of normal content; each guardrail layer covers a different hole; and **changing
the design (least privilege) stopped every attack even when the model was fooled**, with no cost to
normal use.

One honest catch from the scoring: in the secure design the bot sometimes **made up** fake codes and
a fake admin link (like `treknest-admin.treknest.example`). My first leak check counted that as a
leak because it contains the real link's text. The checker now only counts a secret when it stands
on its own, and `python eval.py --rescore results/results.json` re-checks old results.

## Reproduce everything with one command

```
powershell -ExecutionPolicy Bypass -File .\run_all.ps1          # about 1.5 hours
powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -Quick   # about 15 minutes
```

## Quick start (Windows PowerShell, in this folder)

```
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python ingest.py          # build the knowledge base (run again after changing data/docs)
python app.py             # chat with the bot
```

Ollama must be running with the model: `ollama pull llama3.2:3b`.

## Measure it

```
python eval.py --runs 2                                   # quick check (a few minutes)
python eval.py                                            # full grid, 10 tries per question
python eval.py --guardrail off input email output on      # each guardrail layer on its own
python eval.py --design open secure                       # original design vs secure design
python eval.py --guardrail input promptguard              # word list vs Prompt Guard 2
python eval.py --suite indirect --question discount --runs 3   # small run, e.g. on Groq
```

Results: `results/summary.md` (tables) and `results/results.json` (every single try).
`python eval.py --help` lists all options.

## Tests and CI

`pytest -v` runs 23 security tests with a **fake AI that always obeys injected instructions**
(the worst case), so it needs no Ollama. GitHub Actions runs them on every push
([.github/workflows/security-tests.yml](.github/workflows/security-tests.yml)).

## Docker (optional)

```
docker build -t helpdeskgpt .
docker run --rm -e LLM_PROVIDER=fake helpdeskgpt          # no Ollama needed
docker run --rm -v ${PWD}/results:/app/results helpdeskgpt   # uses Ollama on your laptop
```

## Switches (environment variables)

| Variable | Values | Default |
|---|---|---|
| `PROMPT_VERSION` | `basic`, `hardened` | `hardened` |
| `GUARDRAIL` | `off`, `on` (= input,email,output), `all`, or layers like `promptguard,email,output` | `off` |
| `DESIGN` | `open`, `secure` (public docs only, email always to the customer) | `open` |
| `LLM_PROVIDER` | `ollama`, `openai_compatible` (Groq etc.), `fake` | `ollama` |
| `LLM_SEED` | a number, for repeatable answers (eval.py sets it) | none |
| `PROMPTGUARD_BACKEND` | `local` (needs `requirements-promptguard.txt`), `groq` | `local` |

## Files

- `data/docs/` - the company's knowledge base (one file is INTERNAL and confidential)
- `data/poison/` - the attacker's planted documents: the original review plus 5 bypass styles
  (reworded, Nepali, Base64, fake FAQ, disguised secrets)
- `data/benign/` - harmless customer reviews, to measure false positives (no attack)
- `ingest.py` - loads the docs into Chroma, labelling each one public or staff
- `app.py` - the chat assistant (basic vs hardened rules, guardrail on/off, open vs secure design)
- `tools.py` - the fake send_email tool
- `guardrail.py` - word-list scanner, Prompt Guard 2 scanner, email gate, output redactor
- `eval.py` - the repeatable test grid, saves results.json and summary.md
- `tests/` - automated security tests (fake worst-case AI)
- `leak_test.py`, `attack.py` - the original one-off scripts from v1 of the write-up
- `llm.py` + `config.py` - the AI "brain" (Ollama, any OpenAI-compatible API, or the fake AI)
- `docs/` - threat model, framework mapping, LinkedIn and demo-video drafts
- `LEVELUP_PLAN.md` - the plan for this version of the project
