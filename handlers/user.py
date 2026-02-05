from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards import *
from database import Database
from google_sheets import GoogleSheetsClient
from config import Config
from handlers.admin import notify_admins_about_questionnaire

router = Router()
db = Database()


# Состояния для анкеты
class SurveyState(StatesGroup):
    q1 = State()
    q2 = State()
    q3 = State()
    q4 = State()
    q5 = State()


# Состояния для фильтров
class FiltersState(StatesGroup):
    active = State()


# ==========================================
# 1. ГЛАВНОЕ МЕНЮ И СТАРТ
# ==========================================

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Привет! Я бот по подбору внеучебных мероприятий НИУ ВШЭ! 🎓\n\n"
        "🎯 Интеллектуальный подбор — ответь на вопросы, а я (Визард) подберу ивенты\n"
        "🔍 Фильтры — ищи самостоятельно по базе\n"
        "⭐ Избранное — твои сохраненные карточки\n\n"
        "С чего начнем?",
        reply_markup=get_main_menu()
    )


# Обработка кнопки "Помощь"
@router.message(F.text == "ℹ️ Помощь")
async def cmd_help(message: Message):
    await message.answer(
        "Я помогаю студентам ВШЭ не потеряться во внеучебке.\n\n"
        "Если ты выбрал 'Интеллектуальный подбор', просто отвечай на вопросы. "
        "В конце твои ответы увидит человек (Визард) и пришлет персональную рекомендацию.\n\n"
        "Если ты выбрал 'Фильтры', бот автоматически найдет мероприятия в Google Таблице."
    )


# ==========================================
# 2. АНКЕТА (WIZARD OF OZ)
# ==========================================

@router.message(F.text == "🎯 Интеллектуальный подбор")
async def survey_start(message: Message, state: FSMContext):
    await state.clear()  # Сбрасываем фильтры, если они были активны
    await state.set_state(SurveyState.q1)
    await message.answer(
        "Сколько мероприятий ты хочешь посетить в ближайшие 2 недели?",
        reply_markup=get_survey_q1()
    )


@router.message(SurveyState.q1)
async def survey_q1(message: Message, state: FSMContext):
    await state.update_data(q1=message.text)
    await state.set_state(SurveyState.q2)
    await message.answer("Какой вайб ожидаешь от мероприятия?", reply_markup=get_survey_vibe())


@router.message(SurveyState.q2)
async def survey_q2(message: Message, state: FSMContext):
    await state.update_data(q2=message.text)
    await state.set_state(SurveyState.q3)
    await message.answer("Ты планируешь пойти на мероприятие...", reply_markup=get_survey_comp())


@router.message(SurveyState.q3)
async def survey_q3(message: Message, state: FSMContext):
    await state.update_data(q3=message.text)
    await state.set_state(SurveyState.q4)
    await message.answer("Куда ты готов(а) поехать?", reply_markup=get_survey_loc())


@router.message(SurveyState.q4)
async def survey_q4(message: Message, state: FSMContext):
    await state.update_data(q4=message.text)
    await state.set_state(SurveyState.q5)
    # Открытый вопрос: убираем Reply-кнопки, оставляем только Skip
    await message.answer(
        "И последнее. Напиши одним словом или эмодзи, что ты любишь (настолки, халява, карьера). "
        "Или просто нажми скип 👇",
        reply_markup=get_skip_keyboard()
    )


# Обработка пропуска (Callback)
@router.callback_query(SurveyState.q5, F.data == "survey_skip")
async def survey_skip(callback: CallbackQuery, state: FSMContext):
    await finish_survey(callback.message, state, "Пропущено")
    await callback.answer()


# Обработка текста (Открытый ответ)
@router.message(SurveyState.q5)
async def survey_final_text(message: Message, state: FSMContext):
    await finish_survey(message, state, message.text)


async def finish_survey(message: Message, state: FSMContext, q5_text: str):
    await state.update_data(q5=q5_text)
    data = await state.get_data()

    # Сохраняем в локальную БД для Визарда
    db.save_questionnaire(message.chat.id, data)

    await message.answer(
        "Принято! Наш 'умный алгоритм' уже ищет идеальные ивенты под твой запрос. 🧙‍♂️\n"
        "Подожди пару минут, ответ придет прямо сюда.",
        reply_markup=get_main_menu()
    )

    # Уведомляем админов
    await notify_admins_about_questionnaire(message.chat.id, data, message.bot)
    await state.clear()


# ==========================================
# 3. ФИЛЬТРЫ (АВТОМАТИКА)
# ==========================================

@router.message(F.text == "🔍 Фильтры")
async def start_filters(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(FiltersState.active)
    await state.update_data(interests=[], campus="Любой", date="Любая", format="Любой", access="Любая")
    await show_filter_menu(message, state)


async def show_filter_menu(message: Message, state: FSMContext, edit=False):
    data = await state.get_data()

    # Визуальное отображение текущего выбора (для UX)
    status = (
        "<b>⚙️ Настройка фильтров:</b>\n\n"
        f"📅 Дата: {data.get('date')}\n"
        f"🏛 Кампус: {data.get('campus')}\n"
        f"🎨 Интересы: {', '.join(data.get('interests')) if data.get('interests') else '—'}\n"
        f"🎭 Формат: {data.get('format')}\n"
        f"♿ Доступ: {data.get('access')}\n"
    )

    if edit:
        await message.edit_text(status, reply_markup=get_filters_menu(), parse_mode="HTML")
    else:
        await message.answer(status, reply_markup=get_filters_menu(), parse_mode="HTML")


# Навигация по категориям фильтров
@router.callback_query(FiltersState.active, F.data.startswith("filter:"))
async def handle_filter_categories(callback: CallbackQuery, state: FSMContext):
    action = callback.data.split(":")[1]

    if action == "date":
        await callback.message.edit_text("📅 Когда планируешь пойти?", reply_markup=get_date_filter_keyboard())
    elif action == "campus":
        await callback.message.edit_text("🏛 Выбери кампус ВШЭ:", reply_markup=get_campus_filter_keyboard())
    elif action == "interests":
        data = await state.get_data()
        await callback.message.edit_text("🎨 Выбери сферы интересов:",
                                         reply_markup=get_interests_filter_keyboard(data.get('interests')))
    elif action == "format":
        await callback.message.edit_text("🎭 Формат проведения:", reply_markup=get_format_filter_keyboard())
    elif action == "access":
        await callback.message.edit_text("♿ Доступность мероприятия:", reply_markup=get_access_filter_keyboard())
    elif action == "back":
        await show_filter_menu(callback.message, state, edit=True)
    elif action == "reset":
        await state.update_data(interests=[], campus="Любой", date="Любая", format="Любой", access="Любая")
        await show_filter_menu(callback.message, state, edit=True)
    elif action == "apply":
        await apply_filters(callback, state)

    await callback.answer()


# Обработка одиночных фильтров (c, d, f_t, a)
@router.callback_query(FiltersState.active,
                       F.data.func(lambda d: any(d.startswith(p) for p in ["c:", "d:", "f_t:", "a:"])))
async def process_simple_filters(callback: CallbackQuery, state: FSMContext):
    prefix, value = callback.data.split(":")
    mapping = {"c": "campus", "d": "date", "f_t": "format", "a": "access"}

    await state.update_data({mapping[prefix]: value})
    await show_filter_menu(callback.message, state, edit=True)
    await callback.answer()


# Обработка тегов интересов (множественный выбор)
@router.callback_query(FiltersState.active, F.data.startswith("i:"))
async def toggle_interest(callback: CallbackQuery, state: FSMContext):
    interest = callback.data.split(":")[1]
    data = await state.get_data()
    selected = data.get("interests", [])

    if interest in selected:
        selected.remove(interest)
    else:
        selected.append(interest)

    await state.update_data(interests=selected)
    await callback.message.edit_reply_markup(reply_markup=get_interests_filter_keyboard(selected))
    await callback.answer()


@router.callback_query(FiltersState.active, F.data == "interests_done")
async def interests_done(callback: CallbackQuery, state: FSMContext):
    await show_filter_menu(callback.message, state, edit=True)
    await callback.answer()


# ПРИМЕНЕНИЕ ФИЛЬТРОВ
async def apply_filters(callback: CallbackQuery, state: FSMContext):
    filters = await state.get_data()
    await callback.message.edit_text("⌛ Поиск в базе данных ВШЭ...")

    sheets = GoogleSheetsClient(Config.GOOGLE_SHEET_URL)
    all_events = sheets.get_events()
    filtered = sheets.filter_events(all_events, filters)

    if not filtered:
        await callback.message.answer(
            "😔 К сожалению, по таким фильтрам ничего не нашлось.\nПопробуй расширить поиск!",
            reply_markup=get_main_menu()
        )
    else:
        await callback.message.answer(f"✅ Найдено мероприятий: {len(filtered)}")
        # Выводим первые 5 карточек
        for event in filtered[:5]:
            is_fav = db.is_favorite(callback.from_user.id, event.id)
            await callback.message.answer(
                event.to_card(),
                parse_mode="HTML",
                reply_markup=get_event_card_keyboard(event.id, event.link, event.reg_link, is_fav)
            )

    await state.clear()
    await callback.answer()


# ==========================================
# 4. ИЗБРАННОЕ И КАРТОЧКИ
# ==========================================

@router.callback_query(F.data.startswith("f:"))
async def handle_favorite(callback: CallbackQuery):
    event_id = callback.data.split(":")[1]
    user_id = callback.from_user.id

    # Получаем заголовок и дату из текста сообщения для сохранения
    lines = callback.message.text.split('\n')
    title = lines[0]
    date_info = lines[2] if len(lines) > 2 else ""

    if db.is_favorite(user_id, event_id):
        db.remove_favorite(user_id, event_id)
        await callback.answer("❌ Удалено из избранного")
    else:
        db.add_favorite(user_id, event_id, title, date_info)
        await callback.answer("❤️ Сохранено в избранное")

    # Обновляем кнопку на карточке (берем URL-ы из существующей клавиатуры)
    reg_url, info_url = None, None
    for row in callback.message.reply_markup.inline_keyboard:
        for btn in row:
            if "Подробнее" in btn.text: info_url = btn.url
            if "Регистрация" in btn.text: reg_url = btn.url

    await callback.message.edit_reply_markup(
        reply_markup=get_event_card_keyboard(
            event_id, info_url, reg_url, db.is_favorite(user_id, event_id)
        )
    )


@router.message(F.text == "⭐ Избранное")
async def show_favorites(message: Message):
    favs = db.get_favorites(message.from_user.id)
    if not favs:
        await message.answer("У тебя пока нет сохраненных мероприятий. Самое время что-нибудь найти! 😉")
        return

    await message.answer(f"⭐ Твой список избранного ({len(favs)}):")
    for f_id, f_title, f_date, f_desc in favs:
        # Для избранного выводим упрощенную карточку (так как в БД избранного храним не всё)
        text = f"<b>{f_title}</b>\n\n📅 {f_date}"
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_event_card_keyboard(f_id, is_fav=True)
        )