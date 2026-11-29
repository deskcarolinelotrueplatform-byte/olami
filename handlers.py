import logging
from telegram import Update
from telegram.ext import ContextTypes
from sqlalchemy import select

from config import get_settings
from database import session_scope
from keyboards import main_menu_keyboard
from knowledge_base import BUSINESS_SUMMARY, services_text
from memory import clear_conversation_history, get_conversation_history, save_user_message
from models import User, ActivityLog
from openai_client import generate_answer
from support import create_enquiry
from utils import is_rate_limited, send_long_message

logger = logging.getLogger(__name__)
WELCOME_MESSAGE = (
    "👋 Hello! Welcome to OLAMIDESK!\n\n"
    "I'm Olamidesk Assistant, your smart digital support assistant.\n\n"
    "I can help you learn about our services, Telegram Ads, bot development, automation and other digital solutions.\n\n"
    "What would you like to know today? 😊\n\n"
    "You can also type your questions directly."
)


async def register_or_update_user(telegram_user) -> None:
    async with session_scope() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_user.id))
        if user is None:
            user = User(telegram_id=telegram_user.id)
            session.add(user)
        user.username = telegram_user.username
        user.first_name = telegram_user.first_name
        user.last_name = telegram_user.last_name
        user.is_active = True
        from datetime import datetime, timezone
        user.last_seen_at = datetime.now(timezone.utc)


async def log_activity(user_id: int, event: str) -> None:
    async with session_scope() as session:
        session.add(ActivityLog(user_telegram_id=user_id, event_type=event))


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user:
        await register_or_update_user(update.effective_user)
        await log_activity(update.effective_user.id, "start")
    # Always send a new message; never edit or delete prior Telegram messages.
    await update.effective_message.reply_text(WELCOME_MESSAGE, reply_markup=main_menu_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "I can answer questions about Olamidesk and our digital services.\n\n"
        "Commands:\n/start – Welcome and menu\n/menu – Show the menu\n/services – Our services\n/about – About Olamidesk\n/contact – Human support\n/reset – Clear your AI conversation memory\n/help – Help"
    )
    await update.effective_message.reply_text(text, reply_markup=main_menu_keyboard())


async def services_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(services_text(), reply_markup=main_menu_keyboard())


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(BUSINESS_SUMMARY, reply_markup=main_menu_keyboard())


async def contact_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["waiting_for_support"] = True
    await update.effective_message.reply_text(
        "Please describe the assistance you need in one message. I'll create an enquiry and forward it to our support administrator.",
        reply_markup=main_menu_keyboard(),
    )


async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text("Please choose an option or type your question.", reply_markup=main_menu_keyboard())


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    count = await clear_conversation_history(update.effective_user.id)
    await update.effective_message.reply_text(
        f"Your AI conversation memory has been cleared ({count} saved messages). Telegram messages and support enquiries have not been deleted.",
        reply_markup=main_menu_keyboard(),
    )


async def _submit_support(update: Update, context: ContextTypes.DEFAULT_TYPE, message: str) -> None:
    settings = get_settings()
    reference = await create_enquiry(update.effective_user, message)
    context.user_data["waiting_for_support"] = False
    await log_activity(update.effective_user.id, "support_enquiry_submitted")
    await update.effective_message.reply_text(
        f"Thank you. Your enquiry has been submitted.\n\nReference: {reference}\n\nA support representative will review it.",
        reply_markup=main_menu_keyboard(),
    )
    admin_text = (
        "📩 NEW OLAMIDESK SUPPORT ENQUIRY\n\n"
        f"Reference: {reference}\n"
        f"Telegram ID: {update.effective_user.id}\n"
        f"Username: @{update.effective_user.username if update.effective_user.username else 'not set'}\n"
        f"Name: {update.effective_user.full_name}\n\n"
        f"Enquiry:\n{message}\n\n"
        f"Reply using:\n/reply {reference} Your response here"
    )
    try:
        await context.bot.send_message(chat_id=settings.admin_telegram_id, text=admin_text)
    except Exception:
        logger.exception("Could not forward enquiry %s to administrator", reference)
        await update.effective_message.reply_text(
            "Your enquiry has been saved, but the support notification could not be delivered. Please try again later or contact the business through its published support channel."
        )


async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_user or not update.effective_message or not update.effective_message.text:
        return
    user_id = update.effective_user.id
    text = update.effective_message.text.strip()
    if not text:
        return

    if context.user_data.get("waiting_for_support"):
        await _submit_support(update, context, text)
        return

    menu_actions = {
        "🏢 Our Services": services_command,
        "📢 Telegram Ads": None,
        "🤖 Bot Development": None,
        "💰 Pricing & Enquiries": None,
        "💬 Talk to Support": contact_command,
        "ℹ️ About Olamidesk": about_command,
    }
    if text in menu_actions:
        action = menu_actions[text]
        if action:
            await action(update, context)
        elif text == "📢 Telegram Ads":
            await update.effective_message.reply_text(
                "We provide Telegram Ads campaign setup assistance, advertising guidance, strategy, approval guidance and campaign monitoring assistance. Advertising approval is not guaranteed. For a quote, please select 💬 Talk to Support.",
                reply_markup=main_menu_keyboard(),
            )
        elif text == "🤖 Bot Development":
            await update.effective_message.reply_text(
                "We develop Telegram customer support bots, FAQ bots, AI-powered assistants and Telegram automation solutions. Tell me what you need, or select 💬 Talk to Support for a human enquiry.",
                reply_markup=main_menu_keyboard(),
            )
        elif text == "💰 Pricing & Enquiries":
            await update.effective_message.reply_text(
                "Pricing depends on the service and project requirements. I don't have a confirmed price list, so I won't guess. Select 💬 Talk to Support and our team can discuss your requirements.",
                reply_markup=main_menu_keyboard(),
            )
        return

    settings = get_settings()
    if is_rate_limited(user_id, settings.rate_limit_seconds):
        await update.effective_message.reply_text("Please wait a moment before sending another question.")
        return

    await save_user_message(update.effective_user, "user", text)
    history = await get_conversation_history(user_id, settings.max_history_messages)
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    try:
        answer = await generate_answer(history)
    except Exception:
        logger.exception("AI response failed for Telegram user %s", user_id)
        answer = (
            "I'm sorry, I can't reach the AI service right now. Please try again shortly. "
            "If your question is about a specific Olamidesk price or business decision, select 💬 Talk to Support."
        )
    await save_user_message(update.effective_user, "assistant", answer)
    await send_long_message(update, answer, reply_markup=main_menu_keyboard())


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled update error", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text("Something went wrong. Please try again.")
        except Exception:
            logger.warning("Unable to send error message")
