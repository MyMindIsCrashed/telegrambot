import telebot, time
from telebot.types import Message, CallbackQuery
from config import BOT_TOKEN, ADMIN_IDS, SUPPORT_IDS, ONE_PER_HOUR
from keyboards import *
from db import *
from utils import human_sec

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
STATE = {}  # простое FSM в памяти {user_id: dict(...)}

init_db()

DISCLAIMER = (
"⚠️ <b>Дисклеймер</b>\n"
"\n"
"— Сообщения пересылаются модераторам/техподдержке.\n"
"— Запрещены оскорбления, спам, персональные данные третьих лиц.\n"
"— 1 обращение в час. Варны/мут/бан за нарушения.\n"
"\n"
"— <b>Дополнительно</b>\n"
"\n"
"— Бот был создан студентами, если хотите добавить новый "
"функционал, спишитесь с нами:\n"
"@mymindiscrashed1, @OtchimSugar_s7s \n"

"Нажмите чтобы продолжить:"
)
RULES = (
"📘 <b>Формат обращения</b>\n"
"2) Укажите категорию, факультет и кого касается (студент/преподаватель).\n"
"3) Допустимы текст, фото, видео, аудио, кружки, GIF, стикеры, файлы.\n"
"4) Личные данные — только при необходимости и без лишнего.\n"
"5) Никаких оскорблений. Могут быть предупреждения/мут/бан."
)

def is_admin(user_id): return user_id in ADMIN_IDS
def is_support(user_id): return user_id in SUPPORT_IDS or is_admin(user_id)

def banned_or_muted(user_id):
    u = get_user(user_id)
    now = int(time.time())
    if u[4] and u[5] and u[5] > now:  # is_banned, ban_until
        return "ban", u[5]-now
    if u[7] and u[7] > now:           # mute_until
        return "mute", u[7]-now
    return None, 0

@bot.message_handler(commands=["start"])
def start(m: Message):
    get_user(m.from_user.id, m.from_user.username)
    STATE[m.from_user.id] = {"stage":"disclaimer"}
    bot.send_message(m.chat.id, DISCLAIMER, reply_markup=kb_start())

@bot.callback_query_handler(func=lambda c: c.data=="accept_disclaimer")
def accept_disclaimer(c: CallbackQuery):
    STATE[c.from_user.id] = {"stage":"category"}
    bot.edit_message_text("Вы приняли дисклеймер.\n" + RULES, c.message.chat.id, c.message.message_id)
    bot.send_message(c.message.chat.id, "Выберите категорию:", reply_markup=kb_categories())

@bot.callback_query_handler(func=lambda c: c.data.startswith("cat:"))
def pick_category(c: CallbackQuery):
    category = c.data.split(":")[1]
    st = STATE.setdefault(c.from_user.id, {})
    st["category"] = category
    st["stage"] = "target"
    bot.send_message(c.message.chat.id, "Кого касается обращение?", reply_markup=kb_targets())

@bot.callback_query_handler(func=lambda c: c.data.startswith("tgt:"))
def pick_target(c: CallbackQuery):
    target = c.data.split(":")[1]
    st = STATE.setdefault(c.from_user.id, {})
    st["target"] = target
    st["stage"] = "faculty"
    bot.send_message(c.message.chat.id, "Выберите факультет:", reply_markup=kb_faculties())

@bot.callback_query_handler(func=lambda c: c.data.startswith("fac:"))
def pick_faculty(c: CallbackQuery):
    faculty = c.data.split(":")[1]
    set_faculty(c.from_user.id, faculty)
    st = STATE.setdefault(c.from_user.id, {})
    st["faculty"] = faculty
    st["stage"] = "text"
    bot.send_message(c.message.chat.id, "Опишите проблему/предложение текстом. Затем можно приложить медиа.")

def ensure_can_submit(user_id):
    block, left = banned_or_muted(user_id)
    if block == "ban":
        return False, f"⛔ Вы в бане ещё {human_sec(left)}."
    if block == "mute":
        # Мут запрещает писать в чат поддержки, но не мешает формировать тикет? — тут запрещаем отправку тикета тоже:
        return False, f"🔇 У вас мут ещё {human_sec(left)}."
    ok, wait = can_submit(user_id, ONE_PER_HOUR)
    if not ok:
        return False, f"⌛ Лимит: 1 обращение/час. Подождите {human_sec(wait)}."
    return True, ""

@bot.message_handler(content_types=['text', 'photo', 'video', 'audio', 'voice', 'video_note', 'document', 'sticker', 'animation'])
def collect(m: Message):
    uid = m.from_user.id
    get_user(uid, m.from_user.username)  # ensure user exists
    st = STATE.setdefault(uid, {})
    # Режим админского/саппорт-чат-моста:
    chat = get_active_chat(uid)
    if chat and chat[2]:  # is_active
        # Сообщение от пользователя -> пересылаем саппорту
        if not is_support(uid):
            support_id = chat[1]
            bot.copy_message(support_id, m.chat.id, m.message_id, caption=m.caption)
            return
        # Сообщение от саппорта -> ждём /reply или /chat_* команд
    # Сбор обращения:
    if st.get("stage") in (None, "disclaimer"):
        return bot.send_message(m.chat.id, "Нажмите кнопку принятия дисклеймера.", reply_markup=kb_start())

    if st["stage"] == "text" and m.content_type == "text":
        st["text"] = m.text.strip()
        st["stage"] = "media"
        bot.send_message(m.chat.id, "Пришлите медиа (если нужно). Затем подтвердите отправку.", reply_markup=kb_confirm())
        return

    if st.get("stage") in ("media", "text"):
        # помечаем, что есть медиа
        if m.content_type != "text":
            st["has_media"] = True
            # ничего не отправляем, ждём подтверждение
            return

    # Команды и панель администратора
    if is_support(uid) and m.text and m.text.startswith("/"):
        return admin_commands(m)

def admin_commands(m: Message):
    bot.send_message(m.chat.id, "Панель админа:", reply_markup=admin_panel_kb())

@bot.callback_query_handler(func=lambda c: c.data in ["send_yes","send_no"])
def confirm_send(c: CallbackQuery):
    uid = c.from_user.id
    st = STATE.get(uid, {})
    if c.data == "send_no":
        bot.send_message(c.message.chat.id, "Ок, отправьте новый текст/медиа.")
        st["stage"] = "text"
        return
    # send_yes
    ok, msg = ensure_can_submit(uid)
    if not ok:
        return bot.send_message(c.message.chat.id, msg)

    category = st.get("category"); target = st.get("target")
    faculty = st.get("faculty"); text = st.get("text", "(без текста)")
    has_media = st.get("has_media", False)
    username = c.from_user.username

    # создаём тикет в БД
    create_ticket(uid, username, category, target, faculty, text, has_media)
    update_submit_ts(uid)

    # Отправка модераторам/админам (видят username/id)
    dsts = (list(SUPPORT_IDS) or []) + (list(ADMIN_IDS) or [])
    for admin_id in set(dsts):
        try:
            msg_head = (
                f"🆕 <b>Обращение</b>\n"
                f"ID: <code>{uid}</code>\n"
                f"Username: @{username}\n"
                f"Категория: {category} | Цель: {target}\n"
                f"Факультет: {faculty}\n"
                f"Текст: {text}"
            )
            bot.send_message(admin_id, msg_head, reply_markup=admin_reply_kb(uid))
            # Пересылаем медиа, если было (копируем последние сообщения пользователя из текущего чата за ~ минуту)
            # Для MVP оставим текст; при желании можно кешировать message_ids в STATE и пересылать их.
        except Exception:
            pass

    bot.send_message(c.message.chat.id, "✅ Обращение успешно отправлено. Всё ли это?", reply_markup=kb_is_all())
    st["stage"] = "end"

@bot.callback_query_handler(func=lambda c: c.data in ["end_yes","end_more"])
def end_flow(c: CallbackQuery):
    uid = c.from_user.id
    if c.data == "end_yes":
        STATE.pop(uid, None)
        bot.send_message(c.message.chat.id, "Диалог завершён. Для нового обращения — /start")
    else:
        # Разрешим дослать медиа к текущему тикету в течение 1 минуты? — упрощённо: просто позволяем дослать и сообщаем саппорту
        bot.send_message(c.message.chat.id, "Пришлите дополнительное медиа/файл. (Админам пойдёт отдельным сообщением.)")
        # После досылки пользователь может снова /start

# —— Админ/Саппорт команды ——

@bot.message_handler(commands=["ban"])
def cmd_ban(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 3: return bot.reply_to(m, "Использование: /ban <user_id> <часы>")
    user_id, hours = int(parts[1]), int(parts[2])
    ban(user_id, hours*3600)
    bot.reply_to(m, f"Пользователь {user_id} забанен на {hours}ч.")

@bot.message_handler(commands=["unban"])
def cmd_unban(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 2: return bot.reply_to(m, "Использование: /unban <user_id>")
    user_id = int(parts[1]); unban(user_id)
    bot.reply_to(m, f"Снял бан с {user_id}")

@bot.message_handler(commands=["warn"])
def cmd_warn(m: Message):
    if not is_support(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 2: return bot.reply_to(m, "Использование: /warn <user_id>")
    user_id = int(parts[1]); add_warn(user_id)
    bot.reply_to(m, f"Предупреждение выдано {user_id}")

@bot.message_handler(commands=["mute"])
def cmd_mute(m: Message):
    if not is_support(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 3: return bot.reply_to(m, "Использование: /mute <user_id> <минуты>")
    user_id, minutes = int(parts[1]), int(parts[2])
    mute(user_id, minutes*60)
    bot.reply_to(m, f"{user_id} получает мут на {minutes} мин.")

@bot.message_handler(commands=["role"])
def cmd_role(m: Message):
    if not is_admin(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 3: return bot.reply_to(m, "Использование: /role <user_id> <USER|SUPPORT|ADMIN>")
    user_id, role = int(parts[1]), parts[2].upper()
    if role not in ("USER","SUPPORT","ADMIN"): return bot.reply_to(m, "Некорректная роль.")
    set_role(user_id, role)
    bot.reply_to(m, f"Роль {user_id} = {role}")

@bot.message_handler(commands=["reply"])
def cmd_reply(m: Message):
    if not is_support(m.from_user.id): return
    parts = m.text.split(maxsplit=2)
    if len(parts) < 3: return bot.reply_to(m, "Использование: /reply <user_id> <текст>")
    user_id = int(parts[1]); text = parts[2]
    bot.send_message(user_id, f"📩 Ответ от поддержки:\n{text}")
    bot.reply_to(m, "Отправлено.")

@bot.callback_query_handler(func=lambda c: c.data.startswith("reply:"))
def cb_reply(c: CallbackQuery):
    if not is_support(c.from_user.id): return
    target_id = int(c.data.split(":")[1])
    bot.send_message(c.message.chat.id, f"Формат: /reply {target_id} <текст>")

@bot.message_handler(commands=["chat_open"])
def chat_open(m: Message):
    if not is_support(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 2: return bot.reply_to(m, "Использование: /chat_open <user_id>")
    user_id = int(parts[1])
    open_chat(user_id, m.from_user.id)
    bot.reply_to(m, f"Открыт чат с {user_id}. Сообщения пользователя будут приходить сюда.")

@bot.message_handler(commands=["chat_close"])
def chat_close_cmd(m: Message):
    if not is_support(m.from_user.id): return
    parts = m.text.split()
    if len(parts) < 2: return bot.reply_to(m, "Использование: /chat_close <user_id>")
    user_id = int(parts[1]); close_chat(user_id)
    bot.reply_to(m, f"Чат с {user_id} закрыт.")

# — Запуск —
if __name__ == "__main__":
    print("Bot is running...")
    bot.infinity_polling(skip_pending=True)
