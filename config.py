import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")  # в .env прописано BOT_TOKEN=твой_токен
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS","7413122271").split(",") if x}
SUPPORT_IDS = {int(x) for x in os.getenv("SUPPORT_IDS","7482599524").split(",") if x}

CATEGORIES = [("Жалоба","complaint"), ("Предложение","suggestion")]
TARGETS = [("На студента","student"), ("На преподавателя","teacher")]
FACULTIES = ["ИМФТИТ", "ФИиТ", "Юр", "Филфак", "Мед", "Другой"]
ONE_PER_HOUR = 3600
