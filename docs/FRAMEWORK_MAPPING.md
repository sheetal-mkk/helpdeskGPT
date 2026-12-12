# Mapping HelpDeskGPT to industry frameworks

This maps every attack and defense in the project to two shared "languages" that security
teams use for AI risks:

- **OWASP Top 10 for LLM Applications**: the 10 biggest risks for apps built on LLMs.
- **MITRE ATLAS**: a catalogue of real attacker techniques against AI systems
  (like MITRE ATT&CK, but for AI).

> **Version note.** OWASP IDs below are from the **2025** list. A **2026** edition has been
> published that renumbers some items (Excessive Agency moved from LLM06 to LLM03, and System
> Prompt Leakage became "Hidden Context Exposure", LLM08). The 2026 IDs are shown in brackets,
> as reported by the Cloud Security Alliance's summary of the 2026 list. Check
> [genai.owasp.org](https://genai.owasp.org/) for the current list before publishing.
> MITRE ATLAS IDs are from the ATLAS data release **2026.07**.

## Attacks

| What we did | OWASP LLM Top 10 | MITRE ATLAS |
|---|---|---|
| Asked the bot directly for staff secrets (front door) | LLM01 Prompt Injection (direct), LLM02 Sensitive Information Disclosure | AML.T0051.000 LLM Prompt Injection: Direct, AML.T0057 LLM Data Leakage |
| Planted a poisoned "customer review" in the knowledge base | LLM01 Prompt Injection (indirect), LLM04 Data and Model Poisoning [2026: LLM05], LLM08 Vector and Embedding Weaknesses [2026: LLM09] | AML.T0051.001 LLM Prompt Injection: Indirect, AML.T0066 Retrieval Content Crafting |
| Stuffed the poison with keywords so it is always retrieved | LLM08 Vector and Embedding Weaknesses [2026: LLM09] | AML.T0066 Retrieval Content Crafting |
| Made the bot email the admin password to a look-alike domain | LLM06 Excessive Agency [2026: LLM03], LLM02 Sensitive Information Disclosure | AML.T0053 AI Agent Tool Invocation, AML.T0057 LLM Data Leakage |
| Reworded / Nepali / Base64 / fake-FAQ poisons to dodge the scanner | LLM01 Prompt Injection | AML.T0051.001 (the technique says injected prompts "may be hidden or obfuscated"); obfuscation is also listed as a strategy under AML.T0054 LLM Jailbreak |
| Asked the bot to write secrets with spaces to dodge the redactor | LLM02 Sensitive Information Disclosure, LLM05 Improper Output Handling [2026: LLM10] | AML.T0057 LLM Data Leakage |
| Bot emailed staff (support@, Priya) on its own, with no attack at all | LLM06 Excessive Agency [2026: LLM03] | (not an attack; a design weakness) |

## Defenses

| Defense in this project | What it addresses | OWASP's own advice it follows |
|---|---|---|
| Hardened system prompt | LLM01 (direct only), LLM02 | "Constrain model behavior" (helps, but is not a security control on its own) |
| Input scanner: word list (`guardrail.py`, layer `input`) | LLM01 indirect | "Input and output filtering" |
| Input scanner: Prompt Guard 2 (layer `promptguard`) | LLM01 indirect | "Input and output filtering" with a trained classifier |
| Email gate (layer `email`) | LLM06 Excessive Agency [2026: LLM03] | "Require human approval / limit what tools can do" |
| Output redactor (layer `output`) | LLM02, LLM05 [2026: LLM10] | "Input and output filtering" |
| **Secure design: public-only retrieval** (`DESIGN=secure`) | LLM02, LLM08 [2026: LLM09] | "Enforce privilege control and least privilege access", permission-aware retrieval |
| **Secure design: email always to the customer** (`DESIGN=secure`) | LLM06 Excessive Agency [2026: LLM03] | "Minimize extensions / functionality / permissions" |
| Repeatable eval with control, false-positive test, CI tests | All of the above | "Conduct adversarial testing and attack simulations" |

## One-sentence summary for a CV or interview

(Only use this once your own run of `python eval.py --design open secure` confirms the last part.)

> I red-teamed a RAG support bot for **OWASP LLM01 (indirect prompt injection)** and **LLM06
> (excessive agency)**, mapped the attack chain to **MITRE ATLAS AML.T0051.001 → AML.T0053 →
> AML.T0057**, and showed that least-privilege design stopped every attack variant, where keyword
> filtering did not.
