import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import Config
from handlers import user, admin
from database import Database
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta

# Настройка логирования
logging.basicConfig(level=logging.INFO)


# --- ФУНКЦИЯ ПРОВЕРКИ НАПОМИНАНИЙ ---
async def check_reminders(bot: Bot, db: Database):
    reminders = db.get_pending_reminders()
    # Берем текущее время без секунд для точного сравнения
    now = datetime.now().replace(second=0, microsecond=0)

    for user_id, event_id, title, event_dt_str, offset in reminders:
        try:
            # Очищаем строку даты на всякий случай и берем только первые 16 символов
            clean_dt_str = event_dt_str.strip()[:16]
            # Формат: 09.02.2026 19:00
            event_dt = datetime.strptime(clean_dt_str, "%d.%m.%Y %H:%M")

            # Считаем время, когда БОТ должен написать (время меро МИНУС выбранный люфт)
            reminder_time = (event_dt - timedelta(minutes=int(offset))).replace(second=0, microsecond=0)

            # Если время пришло
            if now == reminder_time:
                time_label = {30: "30 минут", 60: "1 час", 180: "3 часа"}.get(int(offset), f"{offset} мин")

                await bot.send_message(
                    user_id,
                    f"🔔 <b>Напоминание!</b>\nМероприятие <b>«{title}»</b> начнётся через {time_label}!",
                    parse_mode="HTML"
                )
                # Выключаем напоминание для этой записи (ставим 0), чтобы не спамить
                db.set_reminder_offset(user_id, event_id, 0)

        except Exception as e:
            # Если дата в БД "кривая", просто пропускаем это меро, чтобы бот не выключился
            logging.warning(f"Ошибка парсинга даты для меро {event_id}: {e}")
            continue


# --- ГЛАВНАЯ ФУНКЦИЯ ЗАПУСКА ---
async def main():
    config = Config()
    bot = Bot(token=config.BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Инициализируем БД один раз
    db = Database()

    # Подключаем обработчики
    dp.include_router(user.router)
    dp.include_router(admin.router)

    # Настраиваем планировщик напоминаний
    scheduler = AsyncIOScheduler()
    # Запускаем проверку каждую минуту, передаем туда бота и базу
    scheduler.add_job(check_reminders, 'interval', minutes=1, args=[bot, db])
    scheduler.start()

    logging.info("🚀 Бот запущен (БД и Напоминания активны)!")

    # Удаляем старые сообщения, которые накопились пока бот был выключен
    await bot.delete_webhook(drop_pending_updates=True)

    # Запускаем опрос серверов ТГ, передаем объект db во все обработчики
    await dp.start_polling(bot, db=db)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")