from __future__ import annotations

import logging
import time
from collections import defaultdict

_last_message_at: dict[int, float] = defaultdict(float)


def configure_logging(level: str) -> None:
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def is_rate_limited(user_id: int, interval_seconds: int) -> bool:
    if interval_seconds <= 0:
        return False
    now = time.monotonic()
    previous = _last_message_at[user_id]
    if now - previous < interval_seconds:
        return True
    _last_message_at[user_id] = now
    return False


async def send_long_message(update: Update, text: str, reply_markup=None) -> None:
    if not update.effective_message:
        return
    limit = 4000
    chunks = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at < limit // 2:
            split_at = limit
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip()
    chunks.append(remaining)
    for index, chunk in enumerate(chunks):
        await update.effective_message.reply_text(
            chunk,
            reply_markup=reply_markup if index == len(chunks) - 1 else None,
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logging.getLogger(__name__).exception("Unhandled Telegram update error", exc_info=context.error)
    if hasattr(update, "effective_message") and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "Sorry, something went wrong while processing that message. Please try again or contact human support."
            )
        except Exception:
            logging.getLogger(__name__).warning("Could not send error notice to Telegram user")
