import telebot

bot = telebot.TeleBot("AAExLhjjR0ZLW2ZKVwlRkYyWqAXlzyUuj4s")

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(message.chat.id, "Привет, я работаю!")

bot.polling(none_stop=True)
