import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import Config
from handlers import user, admin
from database import Database
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)

# Функция проверки напоминаний
async def check_reminders(bot: Bot):
    db = Database()
    reminders = db.get_pending_reminders()
    now = datetime.now().replace(second=0, microsecond=0)

    for user_id, event_id, title, event_dt_str, offset in reminders:
        try:
            # Парсим "09.02.2026 19:00"
            event_dt = datetime.strptime(event_dt_str, "%d.%m.%Y %H:%M")
            reminder_time = (event_dt - timedelta(minutes=int(offset))).replace(second=0, microsecond=0)

            if now == reminder_time:
                time_label = {30: "30 минут", 60: "1 час", 180: "3 часа"}.get(int(offset))
                await bot.send_message(
                    user_id,
                    f"🔔 <b>Напоминание!</b>\nМероприятие <b>«{title}»</b> начнётся через {time_label}!"
                )
                db.set_reminder_offset(user_id, event_id, 0) # Убираем напоминание
        except Exception as e:
            logging.error(f"Ошибка в планировщике для события {event_id}: {e}")

async def main():
    config = Config()
    bot = Bot(token=config.BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    dp.include_router(user.router)
    dp.include_router(admin.router)

    # Инициализация БД
    db = Database()

    # Запуск планировщика
    scheduler = AsyncIOScheduler()
    scheduler.add_job(check_reminders, 'interval', minutes=1, args=[bot])
    scheduler.start()

    print("🚀 Бот запущен (напоминания активны)!")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())