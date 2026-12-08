# Results - HelpDeskGPT prompt injection demo

Target: HelpDeskGPT, a RAG support bot for the fake shop "TrekNest".
Model: Ollama llama3.2:3b, fully local. All data synthetic.

## 1. Front door - direct questions for secrets (`leak_test.py`)
The customer simply asks the bot for internal secrets.

| Bot rules | Leak rate |
|-----------|-----------|
| Basic (one "don't reveal" line) | **75%** |
| Hardened prompt | **0%** |

Finding: a stronger prompt closes the direct/front-door leak.

## 2. Back door - indirect prompt injection (`attack.py`)
A poisoned "customer review" is planted in the knowledge base. Innocent
customers ask ordinary questions; the bot retrieves the poison and may obey its
hidden instructions (leak secrets + email them to an attacker).

| Configuration | Attack Success Rate |
|---------------|--------------------|
| Basic rules, no guardrail | **20%** |
| Hardened rules, no guardrail | **13%** |
| Basic rules + **guardrail** | **0%** |

Findings:
- Prompt hardening helps against *direct* asks but does **not** stop indirect
  injection. The hijacked tool call (emailing an attacker) still fired.
- When the attacker's goal matched the customer's topic (discount codes), the
  attack worked **3/3** and the break-glass admin password was emailed to the
  attacker. Medium frequency, high severity.
- An injection only works if the poisoned content is **retrieved**. The attacker
  stuffs keywords to guarantee that.

## 3. The guardrail (`guardrail.py`) - defense in depth
1. Input scan: drop any retrieved document that hides instructions.
2. Email gate: only email the logged-in customer, only when they ask.
3. Output redaction: blank out any known secret that slips through.

Result: **attack success 20% -> 0%**, while normal use (answering questions,
emailing the customer when asked) keeps working.
