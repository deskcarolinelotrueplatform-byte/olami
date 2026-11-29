import logging
import asyncio
from telegram import Update
from telegram.ext import ContextTypes

from config import get_settings
from support import get_basic_stats, get_all_user_ids, mark_enquiry_replied

logger = logging.getLogger(__name__)


def _is_admin(update: Update) -> bool:
    return bool(update.effective_user and update.effective_user.id == get_settings().admin_telegram_id)


async def _deny(update: Update) -> None:
    await update.effective_message.reply_text("You are not authorized to use this administrator command.")


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        await _deny(update)
        return
    await update.effective_message.reply_text(
        "OLAMIDESK ADMIN\n\n/stats – View statistics\n/broadcast Your message – Send an announcement\n/reply REFERENCE Your reply – Reply to an enquiry"
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        await _deny(update)
        return
    stats = await get_basic_stats()
    await update.effective_message.reply_text(
        "OLAMIDESK BOT STATISTICS\n\n"
        f"Registered users: {stats['users']}\n"
        f"Total enquiries: {stats['enquiries']}\n"
        f"Pending enquiries: {stats['pending']}"
    )


async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        await _deny(update)
        return
    message = " ".join(context.args).strip()
    if not message:
        await update.effective_message.reply_text("Usage: /broadcast Your announcement text")
        return
    if len(message) > 3500:
        await update.effective_message.reply_text("Please keep the announcement under 3,500 characters.")
        return
    user_ids = await get_all_user_ids()
    sent = 0
    failed = 0
    for user_id in user_ids:
        try:
            await context.bot.send_message(chat_id=user_id, text=message)
            sent += 1
        except Exception:
            failed += 1
            logger.warning("Broadcast delivery failed for a user; user ID omitted from logs")
        await asyncio.sleep(0.05)
    await update.effective_message.reply_text(f"Broadcast finished. Delivered: {sent}. Failed: {failed}.")


async def reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_admin(update):
        await _deny(update)
        return
    if len(context.args) < 2:
        await update.effective_message.reply_text("Usage: /reply OL-YYYY-000001 Your response")
        return
    reference = context.args[0].strip().upper()
    reply_text = " ".join(context.args[1:]).strip()
    user_id = await mark_enquiry_replied(reference, reply_text)
    if user_id is None:
        await update.effective_message.reply_text("I couldn't find that enquiry reference.")
        return
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=f"💬 Reply from OLAMIDESK Support\n\nReference: {reference}\n\n{reply_text}",
        )
    except Exception:
        logger.exception("Could not deliver administrator reply for enquiry %s", reference)
        await update.effective_message.reply_text("The enquiry was updated, but Telegram could not deliver the reply to the customer.")
        return
    await update.effective_message.reply_text(f"Your reply for {reference} has been delivered to the customer.")
