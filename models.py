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
        # Блок регистрации: показываем только если есть ссылка и нужна регистрация
        if self.registration_required and self.reg_link:
            reg_status = f"🎫 <b>Регистрация:</b> <a href='{self.reg_link}'>Записаться</a>"
        elif self.registration_required:
            reg_status = "🎫 <b>Требуется регистрация</b> (ссылка будет позже)"
        else:
            reg_status = "🆓 <b>Вход свободный</b>"

        # Блок подробностей: только если ссылка настоящая
        more_info = ""
        if self.link:
            more_info = f"\nℹ️ <b>Подробнее:</b> <a href='{self.link}'>О мероприятии</a>"

        return (
            f"<b>{self.title}</b>\n\n"
            f"📅 <b>Когда:</b> {self.date} | {self.time}\n"
            f"🏛 <b>Где:</b> {self.campus}\n"
            f"📍 <b>Адрес:</b> {self.location}\n\n"
            f"📝 <b>Описание:</b>\n{self.description[:400]}...\n\n"
            f"{reg_status}"
            f"{more_info}"
        )