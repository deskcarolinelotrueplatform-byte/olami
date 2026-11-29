import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    openai_api_key: str
    openai_model: str
    openai_base_url: str | None
    admin_telegram_id: int
    bot_username: str
    support_username: str
    database_url: str
    max_history_messages: int
    rate_limit_seconds: int
    log_level: str


def get_settings() -> Settings:
    required = ["TELEGRAM_BOT_TOKEN", "OPENAI_API_KEY", "ADMIN_TELEGRAM_ID", "DATABASE_URL"]
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError("Missing required environment variables: " + ", ".join(missing))

    try:
        admin_id = int(os.environ["ADMIN_TELEGRAM_ID"].strip())
        history_limit = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))
        rate_limit = int(os.getenv("RATE_LIMIT_SECONDS", "3"))
    except ValueError as exc:
        raise RuntimeError("ADMIN_TELEGRAM_ID, MAX_HISTORY_MESSAGES and RATE_LIMIT_SECONDS must be integers") from exc

    if history_limit < 2:
        raise RuntimeError("MAX_HISTORY_MESSAGES must be at least 2")
    if rate_limit < 0:
        raise RuntimeError("RATE_LIMIT_SECONDS cannot be negative")

    return Settings(
        telegram_bot_token=os.environ["TELEGRAM_BOT_TOKEN"].strip(),
        openai_api_key=os.environ["OPENAI_API_KEY"].strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5-mini").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "").strip() or None,
        admin_telegram_id=admin_id,
        bot_username=os.getenv("BOT_USERNAME", "").strip().lstrip("@"),
        support_username=os.getenv("SUPPORT_USERNAME", "").strip().lstrip("@"),
        database_url=os.environ["DATABASE_URL"].strip(),
        max_history_messages=history_limit,
        rate_limit_seconds=rate_limit,
        log_level=os.getenv("LOG_LEVEL", "INFO").upper().strip(),
    )
