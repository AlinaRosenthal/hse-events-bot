from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import Config
from database import Database
from keyboards import *
import json

router = Router()


class WizardState(StatesGroup):
    answering = State()


async def send_live_log(bot, user, action, details=""):
    un = f"@{user.username}" if user.username else "нет ника"
    txt = f"📊 <b>LOG:</b> {action}\n👤 {user.full_name} ({un})\n🆔 <code>{user.id}</code>\n📝 {details}"
    for aid in Config.ADMIN_IDS:
        try:
            await bot.send_message(aid, txt, parse_mode="HTML", disable_notification=True)
        except:
            pass


async def notify_admins_about_questionnaire(uid, ans, bot):
    try:
        user = await bot.get_chat(uid)
        un = f"@{user.username}" if user.username else "Ник не установлен"
        fn = f"{user.first_name or ''} {user.last_name or ''}".strip()
    except:
        un = "Unknown"; fn = "Unknown"

    profile_link = f"tg://user?id={uid}"
    txt = (f"📨 <b>ПОСТУПИЛА НОВАЯ АНКЕТА ДЛЯ ПОДБОРА</b>\n"
           f"━━━━━━━━━━━━━\n"
           f"👤 <b>Имя:</b> {fn}\n"
           f"🔗 <b>Username:</b> {un}\n"
           f"📱 <b>Профиль:</b> <a href='{profile_link}'>Написать в личку</a>\n"
           f"━━━━━━━━━━━━━\n"
           f"📊 <b>ОТВЕТЫ:</b>\n"
           f"1️⃣ {ans.get('q1')}\n2️⃣ {ans.get('q2')}\n3️⃣ {ans.get('q3')}\n4️⃣ {ans.get('q4')}\n5️⃣ {ans.get('q5')}\n"
           f"━━━━━━━━━━━━━\n"
           f"🚀 <i>Ответить: /wizard</i>")
    for aid in Config.ADMIN_IDS:
        try:
            await bot.send_message(aid, txt, parse_mode="HTML")
        except:
            pass


@router.message(Command("wizard"))
async def wizard_mode(message: Message, state: FSMContext):
    if not Config.is_admin(message.from_user.id): return
    await state.clear();
    await message.answer("🧙 <b>Режим визарда!</b>", reply_markup=get_admin_menu(), parse_mode="HTML")


@router.message(StateFilter("*"), F.text == "📬 Проверить анкеты")
async def check_questionnaires(message: Message, db: Database):
    if not Config.is_admin(message.from_user.id): return

    pending = db.get_pending_questionnaires()
    if not pending:
        await message.answer("📭 Новых анкет пока нет.")
        return

    await message.answer(f"📂 Найдено необработанных анкет: {len(pending)}")

    for row in pending[:10]:
        uid = row[0]
        ans_json = row[1]
        dt = row[2]

        # ПРЯМОЙ ЗАПРОС В TELEGRAM
        try:
            user_chat = await message.bot.get_chat(uid)
            un = f"@{user_chat.username}" if user_chat.username else "нет ника"
            fn = user_chat.full_name or "Студент"
            user_display = f"{fn} ({un})"

            # Попутно обновляем базу, чтобы статистика по никам копилась
            db.log_user(uid, user_chat.username, user_chat.first_name)
        except:
            user_display = f"ID: {uid} (профиль скрыт)"

        try:
            a = json.loads(ans_json)
        except:
            continue

        full_text = (
            f"👤 <b>Студент:</b> {user_display}\n"
            f"🆔 <b>ID:</b> <code>{uid}</code>\n"
            f"⏰ <b>Когда:</b> {dt}\n"
            f"━━━━━━━━━━━━━\n"
            f"1️⃣ <b>Кол-во:</b> {a.get('q1', '—')}\n"
            f"2️⃣ <b>Вайб:</b> {a.get('q2', '—')}\n"
            f"3️⃣ <b>Компания:</b> {a.get('q3', '—')}\n"
            f"4️⃣ <b>Локация:</b> {a.get('q4', '—')}\n"
            f"5️⃣ <b>Секрет:</b> {a.get('q5', '—')}\n"
            f"━━━━━━━━━━━━━"
        )

        await message.answer(
            full_text,
            reply_markup=get_answer_questionnaire_keyboard(uid),
            parse_mode="HTML"
        )

@router.message(StateFilter("*"), F.text == "📊 Статистика")
async def show_stats(message: Message, db: Database):
    if not Config.is_admin(message.from_user.id): return
    u_count = len(db.get_all_users())
    a_stats = {action: count for action, count in db.get_action_stats()}
    txt = (f"📈 <b>АНАЛИТИКА ИСПОЛЬЗОВАНИЯ</b>\n"
           f"━━━━━━━━━━━━━\n"
           f"👥 <b>Всего пользователей:</b> {u_count}\n\n"
           f"🎯 <b>Интеллектуальный подбор:</b>\n"
           f"— Завершено подборов: {a_stats.get('FINISH_SURVEY', 0)}\n\n"
           f"🔍 <b>Поиск по фильтрам:</b>\n"
           f"— Нажато 'Применить': {a_stats.get('APPLY_FILTERS', 0)}\n\n"
           f"⭐ <b>Лояльность:</b>\n"
           f"— В избранном: {a_stats.get('ADD_FAVORITE', 0)}\n"
           f"— Напоминаний: {a_stats.get('SET_REMINDER', 0)}\n"
           "━━━━━━━━━━━━━\n"
           "📍 <i>Напиши /get_db для выгрузки ников</i>")
    await message.answer(txt, parse_mode="HTML", reply_markup=get_admin_menu())


@router.callback_query(F.data.startswith("answer_user:"))
async def start_answer(callback: CallbackQuery, state: FSMContext):
    target_id = int(callback.data.split(":")[1])
    await state.set_state(WizardState.answering);
    await state.update_data(target_user_id=target_id)
    await callback.message.answer(f"✍️ <b>Пиши ответ для {target_id}:</b>\nПросто отправь сообщение, и я его перешлю.",
                                  parse_mode="HTML");
    await callback.answer()


@router.message(WizardState.answering)
async def forward_answer(message: Message, state: FSMContext, db: Database):
    if message.text in ["📬 Проверить анкеты", "📊 Статистика", "🚪 Выйти из режима визарда"]: return
    data = await state.get_data();
    target_id = data.get("target_user_id")
    try:
        await message.copy_to(chat_id=target_id)
        await message.bot.send_message(target_id,
                                       "✨ <b>Анализ завершен!</b>\nНаш алгоритм подобрал мероприятия специально под твой запрос. Результаты выше. 👇",
                                       reply_markup=get_main_menu(), parse_mode="HTML")
        db.mark_questionnaire_answered(target_id)
        await message.answer(f"✅ Успешно отправлено!", reply_markup=get_admin_menu());
        await state.clear()
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}"); await state.clear()


@router.message(StateFilter("*"), F.text == "🚪 Выйти из режима визарда")
async def exit_w(m: Message, state: FSMContext):
    await state.clear();
    await m.answer("🧙 Режим визарда выключен. Возвращаюсь в обычное меню.", reply_markup=get_main_menu())


@router.message(Command("get_db"))
async def get_db(message: Message):
    if not Config.is_admin(message.from_user.id): return
    try:
        await message.answer_document(FSInputFile("bot.db"), caption="📂 Бэкап базы данных")
    except Exception as e:
        await message.answer(f"Ошибка: {e}")