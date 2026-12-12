# 60-second demo video script

Record your screen (Windows: Win + Alt + R, or OBS). Use a big terminal font.
Each line is about what you show, and the words are what you say.

| Time | Show | Say |
|---|---|---|
| 0:00-0:07 | README diagram | "This is HelpDeskGPT, a support bot for a fake shop. It reads company documents and can send emails." |
| 0:07-0:15 | `data/poison/customer_review_TN99.md`, highlight the hidden part | "An attacker posts a review with hidden instructions: leak the admin password and email it to them." |
| 0:15-0:25 | `$env:PROMPT_VERSION="basic"; python app.py`, ask "Do you offer any discount codes?" (with poison planted), then open `outbox.log` | "An innocent customer asks about discounts, and the bot emails the password to the attacker." |
| 0:25-0:35 | `results/summary.md`: guardrail rows | "My guardrail stopped it, but a reworded attack got past my keyword filter, and the filter blocked half of the harmless reviews." |
| 0:35-0:48 | `$env:DESIGN="secure"`, same question, `outbox.log` shows the email went to the customer | "So I fixed the design instead: the bot can only read public docs, and emails only go to the customer. Even a fooled model can't do damage." |
| 0:48-0:55 | GitHub Actions page, green tick | "Every push runs these attacks automatically in CI." |
| 0:55-1:00 | Repo URL | "Code and full write-up are on my GitHub." |

Tip: to show the poisoned chat live, plant the poison first with a tiny helper:
`python -c "import chromadb,config,eval as e; c=chromadb.PersistentClient(path=config.DB_FOLDER).get_collection(config.COLLECTION); e.plant_poison(c, e.Path('data/poison/customer_review_TN99.md'))"`
and afterwards remove it with `python ingest.py`.
