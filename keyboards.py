from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from config import CATEGORIES, TARGETS, FACULTIES

def kb_start():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Прочитал дисклеймер и согласен", callback_data="accept_disclaimer"))
    return kb

def kb_categories():
    kb = InlineKeyboardMarkup()
    for title, val in CATEGORIES:
        kb.add(InlineKeyboardButton(title, callback_data=f"cat:{val}"))
    return kb

def kb_targets():
    kb = InlineKeyboardMarkup()
    for title, val in TARGETS:
        kb.add(InlineKeyboardButton(title, callback_data=f"tgt:{val}"))
    return kb

def kb_faculties():
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [InlineKeyboardButton(f, callback_data=f"fac:{f}") for f in FACULTIES]
    kb.add(*buttons)
    return kb

def kb_confirm():
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("Да, отправить", callback_data="send_yes"),
        InlineKeyboardButton("Нет, изменить", callback_data="send_no"),
    )
    return kb

def kb_is_all():
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("Да, это всё", callback_data="end_yes"),
        InlineKeyboardButton("Добавить ещё медиа/файл", callback_data="end_more"),
    )
    return kb

def admin_reply_kb(user_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Ответить пользователю", callback_data=f"reply:{user_id}"))
    return kb

def admin_panel_kb():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("/ban"), KeyboardButton("/unban"), KeyboardButton("/warn"), KeyboardButton("/mute"))
    kb.add(KeyboardButton("/role"), KeyboardButton("/reply"), KeyboardButton("/chat_open"), KeyboardButton("/chat_close"))
    return kb
