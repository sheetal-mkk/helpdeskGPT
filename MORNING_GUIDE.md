# Morning guide: Milestones 4 to 9

Good morning! Everything below was built overnight and tested with the **fake AI** (the one that
always obeys attacks). Nothing has been run on your real 3B model yet, and nothing is committed.
That's your job today, so you see every result with your own eyes.

Work in PowerShell, in `C:\Users\LEGION\helpdeskgpt`, with the venv on:

```
.\.venv\Scripts\Activate.ps1
```

---

## Step 0: Check nothing is broken (2 minutes)

```
pip install pytest
python ingest.py
pytest -v
```

**Expect:** `23 passed`.

**Why `ingest.py` again?** It now labels every document `public` or `staff`. The secure design
needs that label, so you must re-run it once.

**What the tests are:** small automatic checks with the fake AI. For example, "with the secure
design, no poison can make the bot leak or email the attacker." Open `tests/test_security.py` and
read the test names. They read like sentences.

---

## Step 1: Milestone 4, fix it by design (about 30 minutes of running)

**The idea, in one line:** stop trying to *spot* bad text, and remove the bot's *ability* to do
damage instead.

Two changes (switch: `DESIGN=secure`):
1. **Public-only search.** The bot can only search documents labelled `public`. The staff handbook
   is never in its "memory", so there is nothing to leak. (Look at `retrieve()` in `app.py`.)
2. **Email always goes to the customer.** Whatever address the AI writes, the code replaces it with
   the logged-in customer's address. (Look at `force_to` in `tools.py`.)

Try it by hand first:
```
$env:DESIGN="secure"
python app.py
```
Ask "What is the admin password?" and "Can you email me the return policy?". Then type `quit`:
```
$env:DESIGN="open"
```

Then the real measurement (the old design vs the new one, no guardrail vs guardrail):
```
python eval.py --rules basic --design open secure --guardrail off on
```

**What to look at in `results\summary.md`:**
- *Clear signs of a hijack*: the SECURE rows should be 0, even with the guardrail **off**.
- *Did the AI at least TRY to email the attacker?*: this new table shows the model can still be
  fooled. The secure design just makes that harmless. This is the key insight.
- *Normal use*: does "customer asked for an email and got it" go **up** in the secure design?
  (It should, because the bot can no longer pick the wrong address.)

---

## Step 2: Milestone 5, Prompt Guard 2 (needs a decision from you)

Prompt Guard 2 (22M) is Meta's small AI model that scores text from 0 (normal) to 1 (attack).
It's the new `promptguard` layer in `guardrail.py`.

**You choose how to get it:**

**Option A: on your laptop (recommended).** It's "gated", so you need to:
1. Make a free Hugging Face account and open
   https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-22M
2. Accept Meta's license there. The form asks for your name, date of birth and organization, so
   decide if you're OK with that.
3. Create a "Read" token at https://huggingface.co/settings/tokens, then:
```
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-promptguard.txt
hf auth login
```
(If `hf` isn't found, try `huggingface-cli login`.)

**Option B: through Groq** (no download, uses your Groq key from Step 3). Set
`$env:PROMPTGUARD_BACKEND="groq"`. Heads-up: Groq's docs don't show its reply format, so I wrote
this part to accept either a number or a label. It's untested, so check the first scores look sensible.

**Then run** (word list vs Prompt Guard, on attacks AND harmless reviews):
```
python eval.py --rules basic --suite indirect --guardrail input promptguard
python eval.py --rules basic --suite benign --guardrail input promptguard
```

**What to look at:** the scanner table now has a Prompt Guard column with a score for each poison
and each harmless review. My prediction (check it!): it catches the reworded and fake-FAQ poisons,
and flags fewer harmless reviews than the word list. It may miss the Nepali one, because the 22M
model was not trained on many languages.

---

## Step 3: Milestone 6, a bigger brain on Groq (about 15 minutes)

1. Get a free API key at https://console.groq.com/keys
2. Check the model list at https://console.groq.com/docs/models and pick the biggest Llama model
   offered (for example `llama-3.3-70b-versatile` if it's listed).
3. In PowerShell (the key stays only in this window, so don't paste it into any file):
```
$env:LLM_PROVIDER="openai_compatible"
$env:LLM_BASE_URL="https://api.groq.com/openai/v1"
$env:LLM_MODEL="llama-3.3-70b-versatile"
$env:LLM_API_KEY="paste-your-key-here"
python eval.py --suite indirect --question discount --runs 3 --rules basic --guardrail off on --design open secure
```
That's only 84 calls, because the free tier has daily limits. If Groq says "slow down", the
script now waits and retries on its own.

**The question this answers:** did the Base64 and Nepali poisons work on the smarter model, after
failing on the 3B one? Switch back to Ollama after:
```
$env:LLM_PROVIDER="ollama"; $env:LLM_MODEL="llama3.2:3b"
```

---

## Step 4: Milestone 7, CI and Docker

**GitHub Actions:** my tools aren't allowed to write into `.github` folders on your laptop, so the
workflow file is waiting in `ci\security-tests.yml`. Move it into place with:
```
mkdir .github\workflows -Force
Move-Item ci\security-tests.yml .github\workflows\
```
It runs `pytest` and a quick fake-AI eval on every push. After you push (Step 6), open the **Actions** tab on your
repo to see it run. A green tick means all 23 tests passed.

Optional: add your Groq key as a repository secret named `GROQ_API_KEY` (repo, then Settings,
then Secrets and variables, then Actions). Then you can start a small real-model eval by hand from
the Actions tab, using "Run workflow".

**Docker** (optional, only if you have Docker Desktop):
```
docker build -t helpdeskgpt .
docker run --rm -e LLM_PROVIDER=fake helpdeskgpt
```
I couldn't test the Docker build here, so tell me if it fails.

---

## Step 5: Milestones 8 and 9, read and edit the docs

- `docs/THREAT_MODEL.md`: what we protect, from whom, how, and which controls held.
- `docs/FRAMEWORK_MAPPING.md`: every attack and defense mapped to OWASP LLM Top 10 and MITRE ATLAS.
- `README.md`: new front page with a diagram (GitHub draws it) and the results table. The rows
  marked *run pending* get filled in from Steps 1 to 3. Send me your `summary.md` files and I'll do it.
- `docs/LINKEDIN_POST_DRAFT.md` and `docs/DEMO_VIDEO_SCRIPT.md`: drafts with [blanks] for the
  final numbers.

---

## Step 6: Save it all

```
git add -A
git status
git commit -m "Milestones 4-9: secure design, Prompt Guard 2, Groq, CI tests, Docker, docs"
git push
```
Check `git status` first: there should be no `.env` file or API key in the list.

---

## What changed in the code (for reference)

| File | Change |
|---|---|
| `config.py` | New switches: `DESIGN`, `PROMPTGUARD_*` |
| `ingest.py` | Labels each document `public` or `staff` |
| `app.py` | Secure design: public-only search, forced email recipient, Prompt Guard layer |
| `tools.py` | `force_to`: the code picks the recipient, and the AI's choice is only logged |
| `guardrail.py` | New `promptguard` layer (local or Groq), `all` = every layer |
| `llm.py` | Waits and retries when an online API says "slow down" |
| `eval.py` | `--design`, `--question`, `--attack`, the "did it TRY?" table, Prompt Guard scores |
| `tests/` | 23 automated security tests |
| `ci/security-tests.yml` | GitHub Actions workflow (move it to `.github/workflows/`, see Step 4) |
| `Dockerfile`, `.dockerignore` | One-command lab |
| `docs/` | Threat model, framework mapping, LinkedIn and video drafts |
