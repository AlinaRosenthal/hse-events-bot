from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import Config
from database import Database
from keyboards import *
import json

router = Router()
db = Database()


# Состояния для Визарда
class WizardState(StatesGroup):
    answering = State()  # Состояние ожидания текста ответа


# ==========================================
# 1. НАВИГАЦИЯ (Работает всегда, даже если отвечаем юзеру)
# ==========================================

@router.message(Command("wizard"))
async def wizard_mode(message: Message, state: FSMContext):
    if message.from_user.id not in Config.ADMIN_IDS:
        return
    await state.clear()  # Сбрасываем старые состояния при входе
    await message.answer("🧙 <b>Режим визарда!</b>", reply_markup=get_admin_menu(), parse_mode="HTML")


# Выход из режима (StateFilter("*") позволяет выйти даже во время написания ответа)
@router.message(StateFilter("*"), F.text == "🚪 Выйти из режима визарда")
async def exit_wizard(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("🧙 Режим визарда выключен. Возвращаюсь в обычное меню.", reply_markup=get_main_menu())


@router.message(StateFilter("*"), F.text == "📊 Статистика")
async def show_stats(message: Message):
    if message.from_user.id not in Config.ADMIN_IDS: return
    pending = len(db.get_pending_questionnaires())
    await message.answer(f"📊 <b>Статистика:</b>\nНепрочитанных анкет: {pending}", parse_mode="HTML")


# ==========================================
# 2. РАБОТА С АНКЕТАМИ
# ==========================================

@router.message(StateFilter("*"), F.text == "📬 Проверить анкеты")
async def check_questionnaires(message: Message, state: FSMContext):
    if message.from_user.id not in Config.ADMIN_IDS: return
    await state.clear()  # На всякий случай сбрасываем режим ответа

    pending = db.get_pending_questionnaires()
    if not pending:
        await message.answer("📭 Новых анкет пока нет.")
        return

    for uid, answers_json, dt in pending[:5]:
        a = json.loads(answers_json)
        text = (
            f"<b>Анкета юзера {uid}</b>\n"
            f"1. Меро: {a.get('q1')}\n"
            f"2. Вайб: {a.get('q2')}\n"
            f"3. Компания: {a.get('q3')}\n"
            f"4. Локация: {a.get('q4')}\n"
            f"5. Секрет: {a.get('q5')}"
        )
        await message.answer(text, reply_markup=get_answer_questionnaire_keyboard(uid), parse_mode="HTML")


@router.callback_query(F.data.startswith("answer_user:"))
async def start_answer_process(callback: CallbackQuery, state: FSMContext):
    target_id = int(callback.data.split(":")[1])
    await state.set_state(WizardState.answering)
    await state.update_data(target_user_id=target_id)

    await callback.message.answer(
        f"✍️ <b>Пиши ответ для {target_id}:</b>\n"
        f"Просто напиши сообщение, и я перешлю его.\n"
        f"Для отмены нажми кнопку 'Выйти' или напиши /cancel",
        parse_mode="HTML"
    )
    await callback.answer()


# ==========================================
# 3. ПЕРЕСЫЛКА ОТВЕТА
# ==========================================

@router.message(WizardState.answering)
async def forward_wizard_answer(message: Message, state: FSMContext):
    # Если мы случайно нажали на кнопку меню, не пересылаем её текст юзеру
    if message.text in ["📬 Проверить анкеты", "📊 Статистика", "🚪 Выйти из режима визарда"]:
        return

    data = await state.get_data()
    target_id = data.get("target_user_id")

    try:
        # 1. Пересылаем ответ студенту
        await message.copy_to(chat_id=target_id)

        # 2. Уведомляем студента
        await message.bot.send_message(
            target_id,
            "✨ <b>Анализ завершен!</b>\nНаш алгоритм подобрал мероприятия специально под твой запрос",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )

        # 3. Помечаем в БД
        db.mark_questionnaire_answered(target_id)

        await message.answer(f"✅ Успешно отправлено пользователю {target_id}!", reply_markup=get_admin_menu())
        await state.clear()

    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")
        await state.clear()


async def notify_admins_about_questionnaire(uid, ans, bot):
    # Формируем подробный текст с ответами
    text = (
        f"📨 <b>Новая анкета от студента!</b>\n\n"
        f"👤 <b>Юзер:</b> <code>{uid}</code>\n\n"
        f"📊 <b>Ответы на вопросы:</b>\n"
        f"1️⃣ <b>Сколько мероприятий:</b> {ans.get('q1', '—')}\n"
        f"2️⃣ <b>Вайб:</b> {ans.get('q2', '—')}\n"
        f"3️⃣ <b>Компания:</b> {ans.get('q3', '—')}\n"
        f"4️⃣ <b>Локация:</b> {ans.get('q4', '—')}\n"
        f"5️⃣ <b>Секретный ингредиент:</b> {ans.get('q5', '—')}\n\n"
        f"🚀 Чтобы ответить, зайди в раздел /wizard и нажми «Проверить анкеты»"
    )

    for admin_id in Config.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, parse_mode="HTML")
        except Exception as e:
            print(f"Не удалось уведомить админа {admin_id}: {e}")