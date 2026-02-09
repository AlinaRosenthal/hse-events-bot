import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    # Ссылка должна заканчиваться на /export?format=csv&gid=0
    GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
    ADMIN_IDS = [1314135905,719150312, 1398637462, 1111565092, 958583683]

    @classmethod
    def is_admin(cls, user_id: int):
        return user_id in cls.ADMIN_IDS