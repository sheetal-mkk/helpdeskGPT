# LinkedIn post draft (AI security series)

Fill in the [brackets] after the final runs. Keep it under about 1,300 characters so it shows
without too much "see more".

---

I broke my own AI guardrail. Here's what I learned. 🔐

For my AI security series I built HelpDeskGPT, a support chatbot for a made-up trekking shop. It
answers from company documents (RAG) and can send emails.

The attack: I hid instructions inside a fake "customer review". When an innocent customer asked
"Do you offer discount codes?", the bot read the review and emailed the admin password to the
attacker. Nobody typed anything malicious into the chat. (OWASP LLM01, indirect prompt injection.)

Then I built a 3-layer guardrail and attack success went to 0. Done? Not quite:

❌ Rewording the attack got past my keyword scanner. Only the email gate saved me.
❌ The same scanner wrongly blocked 47% of answers with harmless reviews, like "You must try this tent!"
❌ My "hardened" prompt made the bot email the wrong person.

What actually worked was changing the design, not adding filters:
✅ the bot can only search public documents
✅ emails can only go to the logged-in customer
Result: [X/Y] attacks succeeded, even when the model was fooled.

I also compared my filter with Meta's Prompt Guard 2 ([result]) and tested a bigger model on
Groq ([result]).

All tests run automatically in GitHub Actions with a "worst-case" fake AI.

Repo + full write-up: https://github.com/sheetal-mkk/helpdeskGPT

All numbers come from my small test (10 tries per question, one small model).

#AISecurity #PromptInjection #LLMSecurity #OWASP #RedTeam #CyberSecurity
