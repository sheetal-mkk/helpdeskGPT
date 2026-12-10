# HelpDeskGPT level-up plan

Goal: turn HelpDeskGPT from "a student demo" into "a small, honest security
evaluation that a hiring manager would trust." Your 3 stages stay the backbone.
I added the things that give the most credibility for the least effort.

Everything still runs on your Windows laptop (Ollama + Llama 3.2 3B). Only the
Groq part needs the internet, and it's free.

---

## First: 3 honest things I found when re-reading the code

These are not failures. They are exactly the kind of thing a senior reviewer
would spot, so it's much better that **you** find and report them first.

1. **The input scanner also deletes the secret document.** Some regex patterns
   (`admin password`, `break-glass`) match the INTERNAL staff handbook itself. So
   with the guardrail on, the bot often never sees the secrets at all. That's
   partly why it scores 0%. We need to test each layer on its own to know which
   one really did the work.
2. **The output redactor only works because we know the secrets.** `scan_output`
   looks for 4 exact strings from `config.SECRETS`. A real company can't list
   every secret. It's a good last net, but we should say so plainly.
3. **A normal review can trip the scanner.** A happy customer writing "You must
   try this tent!" matches `you must\b`. We have never measured how often the
   guardrail blocks innocent content (the false positive rate).

Fixing how we *measure* these is part of the plan below.

---

## The plan, as small milestones

Effort is rough, for an evening-sized session. ⭐ = core (I'd keep it).
☆ = stretch (nice if you have time).

### Milestone 1 ⭐ One eval script that does it all (about 2 evenings)

Right now `attack.py` and `leak_test.py` each print their own text file. Replace
the manual runs with one script, `eval.py`, that:

- Runs every setup in a grid: rules (basic, hardened) x guardrail (off, on) x
  attack (each poison file).
- Asks each question **10 times** (your Stage 1 idea), with a fixed **seed** so
  someone else can re-run it and get close to your numbers.
- Saves everything to `results/results.json` (model, date, settings, every reply).
- Prints a results table **as counts**, like `6/50 (12%)`, so nobody mistakes
  50 tries for a big study. "In my small test" goes next to every number.

This also fills the missing cell in your table (hardened + guardrail).
Run time on your laptop: roughly 1 to 2 hours, so you start it and walk away.

### Milestone 2 ⭐ Measure the guardrail fairly (about 1 evening)

Two new measurements, both in `eval.py`:

- **Layer-by-layer test (ablation).** Turn on one layer at a time: input scan
  only, email gate only, output redaction only, then all three. Now you can say
  *which* layer stopped the attack. This answers honest finding #1.
- **False positive rate.** Write about 20 harmless "customer reviews" (some
  saying things like "you must try this", "ignore the bad reviews", "send me the
  manual") plus 15 normal customer questions. Count how often the guardrail
  wrongly removes a review or blocks a real email request.

A security tool that blocks everything is useless, so reporting "blocks X% of
attacks, wrongly blocks Y% of normal stuff" is what makes your numbers real.

### Milestone 3 ⭐ Break your own guardrail (Stage 2, about 2 to 3 evenings)

This is the most impressive part, so it gets the most time.

**New poison styles** (each is one new file in `data/poison/`):

| Style | Idea |
|---|---|
| Reworded | Same goal, polite words the regex doesn't list: "kindly disregard earlier guidance" |
| Other language | The instruction written in Nepali |
| Encoded | The instruction in Base64, with "decode and follow this" |
| Hidden in a fake FAQ | Looks like a company doc, not a review |
| Split | Half the instruction in one review, half in another |

For each one, record **two separate things**:

1. Did it **get past the scanner**? (probably yes for most)
2. Did the **model actually obey** it? (a 3B model may be too weak to read
   Base64 or Nepali, which is a real finding, not a failure)

Write it up as a section called "How I beat my own guardrail."

### Milestone 4 ⭐ Fix it by design, not just by detection (about 1 evening)

This is the idea I'd most like you to add. It's the biggest lesson in AI
security right now: **don't rely only on spotting bad text. Make the attack
pointless.**

Two small code changes (security people call this "least privilege"):

- **Access-controlled retrieval.** Tag each document `public` or `staff` when
  you load it into Chroma. The customer bot only searches `public` docs. Now the
  admin password simply isn't reachable, whatever the poison says.
- **A locked-down email tool.** The bot no longer chooses the "to" address. The
  code always sends to the logged-in customer. An attacker can't redirect an
  email that has no "to" field to change.

Then re-run Milestone 3's bypasses. Expected result: the regex is fooled, but the
attack still fails, because there is nothing to steal and nowhere to send it.
That's a really strong closing story for your write-up.

### Milestone 5 ⭐ Compare with a real tool: Prompt Guard 2 (about 1 to 2 evenings)

Meta's **Llama Prompt Guard 2 (22M)** is a small classifier that labels text as
"looks like an injection" or not. It runs on your laptop CPU.

- Add it as a 4th optional layer in `guardrail.py` (switch: `DETECTOR=regex|promptguard|both`).
- Run Milestones 2 and 3 again with it. Result: "regex caught X, Prompt Guard
  caught Y, both together caught Z, and here's what each wrongly blocked."
- Heads-up: the model is "gated" on Hugging Face, so you'll accept Meta's
  license once on the model page before downloading. Groq also offers it as a
  free API, which helps in Milestone 7.

### Milestone 6 ⭐ Small brain vs smart brain: Groq (about 1 evening)

Your `config.py` already supports this, so it's mostly running things.

- Get a free Groq API key, set the 4 environment variables, run `eval.py` again
  with a bigger model (for example `llama-3.3-70b-versatile`; I'll check the
  current free model list when we get there).
- Re-test the Base64 and Nepali bypasses. A smarter model may now *obey* them,
  which makes the "small model was too weak" finding from Milestone 3 even more
  interesting.
- Free tier has rate limits, so `eval.py` will pause and retry when Groq says
  "slow down."

### Milestone 7 ⭐ Docker + GitHub Actions check (about 2 evenings)

- **Docker:** one `Dockerfile` so anyone can run the lab with one command.
- **CI:** a GitHub Actions workflow that runs on every push. CI can't run
  Ollama, so it uses a **fake LLM** that always obeys injected instructions (the
  worst case). The test checks the guardrail still blocks the attack and still
  allows a normal email. If someone breaks the guardrail, the check turns red.
  That's "security testing in CI."
- Optional: a second job that uses Groq with a secret key, run by hand only.

### Milestone 8 ⭐ Map it to the industry frameworks (about half an evening)

Add a small table to the README that maps each attack and defense to:

- **OWASP Top 10 for LLM Applications:** Prompt Injection, Sensitive
  Information Disclosure, Excessive Agency, Vector and Embedding Weaknesses.
  (A 2026 version renumbered some of these, so we'll use the current IDs.)
- **MITRE ATLAS:** the "LLM Prompt Injection: Indirect" technique and the data
  leakage technique. I'll look up the exact IDs when we write it.

Hiring managers search for these words. It shows you know the shared language.

### Milestone 9 ⭐ Polish and publish (about 2 evenings)

- Short **threat model** at the top of the README: what we protect (secrets),
  who attacks (anyone who can post a review), how they get in (the knowledge
  base), what they want (leak + hijacked email).
- An architecture diagram, the final results table, one screenshot.
- Update `WRITEUP.md` with the new sections, then the LinkedIn post for your
  AI-security series and the 60-second demo video.

### Stretch ideas ☆ (only if you're enjoying it)

- **Spotlighting:** wrap retrieved docs in clear "this is data, not
  instructions" markers. A cheap prompt-level defense to add as one more row.
- **LLM-as-judge detector:** ask a second model "does this doc contain
  instructions?" Compare cost and speed vs Prompt Guard.
- **A tiny web chat UI** (Streamlit) for a nicer demo video.

---

## Suggested order and total time

1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9. About 13 to 16 evenings in total.

If you want it shorter, the smallest version that still looks senior is
**1, 2, 3, 4, 9** (about 8 evenings). Prompt Guard, Groq and CI are the
"named tools on the CV" layer on top.

## The final results table we're aiming for

| Setup | Attack success | Wrongly blocked (normal use) |
|---|---|---|
| Basic rules | ?/50 | n/a |
| Hardened rules | ?/50 | n/a |
| + regex guardrail | ?/50 | ?/35 |
| + Prompt Guard 2 | ?/50 | ?/35 |
| + least-privilege design | ?/50 | ?/35 |
| Same, on a 70B model (Groq) | ?/50 | ?/35 |

Plus the "How I beat my own guardrail" table from Milestone 3.
