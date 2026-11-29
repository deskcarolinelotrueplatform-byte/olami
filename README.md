# OLAMIDESK ASSISTANT

AI-powered Telegram customer-support bot using OpenAI, Telegram Bot API, Python, SQLAlchemy and PostgreSQL. Designed for deployment on Railway and source control on GitHub.

## Features

- Sends a new welcome message on every `/start`; never edits or deletes Telegram messages.
- Persistent reply-keyboard menu and direct natural-language questions.
- OpenAI Responses API integration with per-user conversation history in PostgreSQL.
- Olamidesk business knowledge and safeguards against invented prices or guaranteed ad approvals.
- Human support enquiries with references and administrator notifications.
- Administrator commands: `/admin`, `/stats`, `/broadcast`, `/reply`.
- `/reset` clears only the user's AI conversation history.
- Environment-based secrets, rate limiting, timeouts and error handling.

## Requirements

- Python 3.11+
- Telegram bot token created using Telegram's official BotFather
- OpenAI API key and API billing enabled
- Railway project with Railway PostgreSQL
- GitHub repository

## Environment variables

Set these in Railway's service Variables. For local development, copy `.env.example` to `.env` and fill it in. Never commit `.env`.

| Variable | Required | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | Token from Telegram BotFather |
| `OPENAI_API_KEY` | Yes | Secret key from OpenAI Platform |
| `OPENAI_MODEL` | No | Model ID; defaults to `gpt-5-mini` |
| `OPENAI_BASE_URL` | No | Leave blank for the official OpenAI API |
| `ADMIN_TELEGRAM_ID` | Yes | Numeric Telegram user ID authorized as administrator |
| `BOT_USERNAME` | No | Bot username without `@` |
| `SUPPORT_USERNAME` | No | Public support username without `@` |
| `DATABASE_URL` | Yes | Railway PostgreSQL connection URL |
| `MAX_HISTORY_MESSAGES` | No | Maximum saved messages sent as context; default 20 |
| `RATE_LIMIT_SECONDS` | No | Minimum interval between AI requests per user; default 3 |
| `LOG_LEVEL` | No | `INFO`, `WARNING`, `ERROR` or `DEBUG`; default `INFO` |

## Run locally (optional)

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your own credentials and a PostgreSQL URL.
python main.py
```

Do not paste credentials into chat or commit them to GitHub.

## Railway deployment outline

1. Connect this GitHub repository as a Railway service.
2. Add a Railway PostgreSQL service to the same Railway project.
3. Set the application Variables listed above. Set `DATABASE_URL` using the PostgreSQL service's connection variable/reference offered by Railway.
4. Ensure the bot service has exactly one replica because it uses Telegram long polling.
5. Deploy and inspect logs. The start command is `python main.py`.

The application creates its tables on startup. For a larger production system, introduce managed schema migrations before changing existing table structures.

## Commands

Customer: `/start`, `/help`, `/services`, `/contact`, `/about`, `/reset`, `/menu`.

Administrator: `/admin`, `/stats`, `/broadcast Your announcement`, `/reply OL-YYYY-000001 Your response`.

## Tests

```bash
pytest -q
```

The included tests check configuration validation, business knowledge and rate-limiter basics. They do not prove live Telegram delivery, OpenAI billing/API access, Railway deployment or database connectivity. Those require live integration tests after configuration.

## Important limitations and operational notes

- Telegram's API is used only for the bot's messaging interface.
- OpenAI API usage is billed separately from ChatGPT subscriptions.
- The administrator must start the bot in Telegram at least once before the bot can send them a private notification.
- If an administrator notification fails, the enquiry remains saved in PostgreSQL.
- The support conversation's temporary “waiting for enquiry” state is held in the running bot process. Once submitted, the enquiry is stored persistently.
- `/broadcast` sends to users who have previously started the bot. Telegram may reject delivery to users who blocked the bot.
- A Railway deployment with one polling replica is required; do not scale the bot worker horizontally.
