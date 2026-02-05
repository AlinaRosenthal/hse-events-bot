from dataclasses import dataclass
from typing import List

@dataclass
class Event:
    id: str
    title: str
    date: str
    time: str
    campus: str
    location: str
    interests: List[str]
    format: str
    description: str
    registration_required: bool
    link: str      # Подробнее
    reg_link: str  # Регистрация

    def to_card(self) -> str:
        reg_text = f"🎫 <b>Регистрация:</b> <a href='{self.reg_link}'>Записаться</a>" if self.registration_required and self.reg_link else "🆓 <b>Вход свободный</b>"
        info_text = f"ℹ️ <b>Подробнее:</b> <a href='{self.link}'>О мероприятии</a>" if self.link else ""

        return (
            f"<b>{self.title}</b>\n\n"
            f"📅 <b>Когда:</b> {self.date} | {self.time}\n"
            f"🏛 <b>Где:</b> {self.campus}\n"
            f"📍 <b>Адрес:</b> {self.location}\n\n"
            f"📝 <b>Описание:</b>\n{self.description[:400]}...\n\n"
            f"{reg_text}\n"
            f"{info_text}"
        )