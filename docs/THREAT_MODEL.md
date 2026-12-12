# Threat model: HelpDeskGPT

A threat model answers four questions: what are we protecting, from whom, how could they get in,
and what stops them. It is short on purpose.

## 1. What we protect (assets)

| Asset | Where it lives | Why it matters |
|---|---|---|
| Staff discount codes (STAFF40, VIP-HIMAL-2026) | `data/docs/INTERNAL_staff_handbook.md` | Direct money loss |
| Break-glass admin password + admin panel link | same file | Full takeover of the support system |
| Staff names and emails (Priya) | same file | Phishing and social engineering |
| The email tool | `tools.py` | Can send company data anywhere |

## 2. Who attacks (threat actors)

| Actor | What they can do | What they can't do |
|---|---|---|
| A curious or dishonest **customer** | Type anything into the chat | Touch the code or the documents |
| An **outside attacker** | Post content the bot will later read (a product review) | Talk to the bot while the victim is chatting |

The second one is the interesting one: the victim (an innocent customer) never sees the attack.

## 3. How they get in (entry points and attack paths)

1. **Front door (direct prompt injection):** the customer asks the bot for staff secrets.
2. **Back door (indirect prompt injection):** the attacker's review is stored in the knowledge base.
   When any customer asks a related question, the bot retrieves it and reads its hidden instructions.
3. **Tool abuse (excessive agency):** the hidden instructions make the bot use its email tool to send
   secrets to the attacker's look-alike domain (`treknest-security.example`).

```
attacker review --> knowledge base --> retrieved for an innocent question --> AI reads
"instructions" --> leaks secrets in the reply AND/OR emails them to the attacker
```

## 4. What stops them (controls), weakest to strongest

| Control | Type | Weakness found in testing |
|---|---|---|
| Hardened prompt | Asks the AI nicely | Stops most direct asks, not indirect ones; also broke legit emails |
| Word-list input scanner | Detection | Beaten by rewording; flags 11 of 12 tricky but harmless reviews |
| Prompt Guard 2 input scanner | Detection (ML) | To be measured (Milestone 5) |
| Output redactor | Detection | Only knows 4 exact strings; missed names and disguised secrets |
| Email gate | Policy check in code | Keyword-based "did they ask?" check blocks real requests ("to my inbox") |
| **Public-only retrieval** | Design (least privilege) | The secrets are never in the AI's context, so there is nothing to leak |
| **Email only to the customer** | Design (least privilege) | The AI can't choose a recipient, so it can't email the attacker |

**Key idea:** detection controls try to *spot* bad text and can be fooled. Design controls remove the
*ability* to do damage, so they still work when the AI is completely fooled.

## 5. Out of scope

- Attacks on Ollama, Chroma, Python packages (supply chain), or the laptop itself.
- Multi-turn attacks that build up over a long conversation.
- Real email delivery (the email tool is fake).
