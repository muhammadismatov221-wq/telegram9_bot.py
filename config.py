"""
Config.py
Ин файл барои хондани танзимоти лоиҳа аз файли .env истифода мешавад.
Тамоми маълумоти махфӣ (токени бот, ID-и админҳо) дар ин ҷо марказонида шудаанд.
"""

import os
from dotenv import load_dotenv

# Хондани файли .env
load_dotenv()

# Токени боте, ки аз @BotFather гирифта шудааст
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

if not BOT_TOKEN:
    raise ValueError(
        "BOT_TOKEN дар файли .env ёфт нашуд! Лутфан BOT_TOKEN=... илова кунед."
    )

# Рӯйхати ID-ҳои админҳо (дар .env бо вергул ҷудо карда мешаванд)
# Мисол: ADMIN_IDS=123456789,987654321
_admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS: list[int] = [
    int(admin_id.strip())
    for admin_id in _admin_ids_raw.split(",")
    if admin_id.strip().isdigit()
]

# Роҳи файли базаи маълумот (SQLite)
DB_PATH: str = os.getenv("DB_PATH", "data/sambusa.db")

# Феҳристи логҳо
LOG_DIR: str = os.getenv("LOG_DIR", "logs")
LOG_FILE: str = os.path.join(LOG_DIR, "bot.log")

# Феҳристи файлҳои экспорти Excel
EXPORT_DIR: str = os.getenv("EXPORT_DIR", "data/exports")
