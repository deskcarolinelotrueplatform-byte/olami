from telegram import ReplyKeyboardMarkup, KeyboardButton

MENU_ROWS = [
    [KeyboardButton("🏢 Our Services"), KeyboardButton("📢 Telegram Ads")],
    [KeyboardButton("🤖 Bot Development"), KeyboardButton("💰 Pricing & Enquiries")],
    [KeyboardButton("💬 Talk to Support"), KeyboardButton("ℹ️ About Olamidesk")],
]


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        MENU_ROWS,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Type your question or choose a menu option...",
    )
