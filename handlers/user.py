import datetime
import re
import random
from aiogram import Router, F, types
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards import *
from database import Database
from google_sheets import GoogleSheetsClient
from config import Config
from handlers.admin import notify_admins_about_questionnaire, send_live_log

router = Router()


class SurveyState(StatesGroup):
    q1 = State();
    q2 = State();
    q3 = State();
    q4 = State();
    q5 = State()


class FiltersState(StatesGroup):
    active = State()


# --- ГЛАВНОЕ МЕНЮ ---

@router.message(StateFilter("*"), Command("start"))
async def cmd_start(message: Message, state: FSMContext, db: Database):
    await state.clear()
    db.log_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    db.log_action(message.from_user.id, "START_BOT")
    await send_live_log(message.bot, message.from_user, "ЗАПУСК БОТА")

    await message.answer(
        "Привет! Я бот по подбору внеучебных мероприятий НИУ ВШЭ! 🎓\n\n"
        "Что я умею:\n"
        "🎯 Интеллектуальный подбор — отвечай на вопросы, а я найду идеальные ивенты\n"
        "🔍 Фильтры — выбирай по дате, кампусу, интересам\n"
        "⭐ Избранное — сохраняй понравившиеся мероприятия\n"
        "🔔 Напоминания — не пропусти ничего важного!\n\n"
        "Выбери действие:",
        reply_markup=get_main_menu()
    )


@router.message(StateFilter("*"), F.text == "🎯 Интеллектуальный подбор")
async def survey_init(message: Message, state: FSMContext, db: Database):
    await state.clear()
    await state.set_state(SurveyState.q1)
    db.log_action(message.from_user.id, "CLICK_SURVEY")
    await send_live_log(message.bot, message.from_user, "НАЧАЛ АНКЕТУ")
    await message.answer("Сколько мероприятий ты хочешь посетить в ближайшие 2 недели?", reply_markup=get_survey_q1())


@router.message(StateFilter("*"), F.text == "🔍 Фильтры")
async def filter_init(message: Message, state: FSMContext, db: Database):
    await state.clear()
    await state.set_state(FiltersState.active)
    await state.update_data(interests=[], campus="Любой", date="Любая", format="Любой", access="Любая")
    db.log_action(message.from_user.id, "OPEN_FILTERS")
    await show_filter_menu(message, state)


@router.message(StateFilter("*"), F.text == "⭐ Избранное")
async def show_favorites_cmd(message: Message, db: Database):
    favs = db.get_favorites(message.from_user.id)
    if not favs:
        await message.answer("У тебя пока нет сохраненных мероприятий. Самое время что-нибудь найти! 😉")
        return

    await message.answer(f"⭐ Твой список избранного ({len(favs)}):")

    for row in favs:
        f_id = row[0]
        # f_title = row[1], f_date = row[2]
        f_text = row[3]  # Это HTML текст со ссылками

        # Если текста почему-то нет, пропускаем
        if not f_text: continue

        # МАГИЯ: вытаскиваем ссылки из текста, чтобы кнопки "Подробнее" и "Регистрация" работали
        urls = re.findall(r'href=[\'"]?([^\'" >]+)', f_text)
        reg_url = urls[0] if len(urls) > 0 else None
        info_url = urls[1] if len(urls) > 1 else None

        await message.answer(
            f_text,
            parse_mode="HTML",
            reply_markup=get_event_card_keyboard(f_id, info_url, reg_url, is_fav=True)
        )

@router.message(StateFilter("*"), F.text == "ℹ️ Помощь")
async def cmd_help(message: Message, db: Database):
    db.log_action(message.from_user.id, "CLICK_HELP")
    await message.answer(
        "Я помогаю студентам ВШЭ не потеряться во внеучебке.\n\n"
        "🎯 Если ты выбрал 'Интеллектуальный подбор', просто отвечай на вопросы. "
        "В конце твои ответы увидит интеллектуальная система и пришлет персональную рекомендацию.\n\n"
        "🔍 Если ты выбрал 'Фильтры', бот автоматически найдет мероприятия в Google Таблице.",
        parse_mode="HTML"
    )


# --- АНКЕТА ---

@router.message(SurveyState.q1)
async def s1(m: Message, state: FSMContext):
    await state.update_data(q1=m.text);
    await state.set_state(SurveyState.q2)
    await m.answer("Какой вайб ожидаешь от мероприятия?", reply_markup=get_survey_vibe())


@router.message(SurveyState.q2)
async def s2(m: Message, state: FSMContext):
    await state.update_data(q2=m.text);
    await state.set_state(SurveyState.q3)
    await m.answer("Ты планируешь пойти на мероприятие...", reply_markup=get_survey_comp())


@router.message(SurveyState.q3)
async def s3(m: Message, state: FSMContext):
    await state.update_data(q3=m.text);
    await state.set_state(SurveyState.q4)
    await m.answer("Куда ты готов(а) поехать?", reply_markup=get_survey_loc())


@router.message(SurveyState.q4)
async def s4(m: Message, state: FSMContext):
    await state.update_data(q4=m.text);
    await state.set_state(SurveyState.q5)
    await m.answer(
        "И последнее. Напиши одним словом или эмодзи, что ты любишь (настолки, халява, карьера). Или просто нажми скип 👇",
        reply_markup=get_skip_keyboard())


@router.callback_query(SurveyState.q5, F.data == "survey_skip")
async def s5_skip(c: CallbackQuery, state: FSMContext, db: Database):
    await finish_survey_logic(c.message, state, "Пропущено", c.from_user, db)
    await c.answer()


@router.message(SurveyState.q5)
async def s5_text(m: Message, state: FSMContext, db: Database):
    await finish_survey_logic(m, state, m.text, m.from_user, db)


async def finish_survey_logic(message: Message, state: FSMContext, text: str, user: types.User, db: Database):
    await state.update_data(q5=text)
    data = await state.get_data()
    db.save_questionnaire(user.id, data)
    db.log_action(user.id, "FINISH_SURVEY")
    await send_live_log(message.bot, user, "ЗАКОНЧИЛ АНКЕТУ", f"Секрет: {text}")

    now = datetime.datetime.utcnow() + datetime.timedelta(hours=3)  # МСК
    if now.hour >= 20 or now.hour < 10:
        await message.answer(
            "Принято! ⚙️ <b>Мои нейросети спят</b>, поэтому я подберу тебе ивенты утром с 10:00 до 20:00. "
            "Как только всё будет готово, я пришлю ответ в этот чат! 🌙",
            reply_markup=get_main_menu(), parse_mode="HTML"
        )
    else:
        await message.answer(
            "Принято! ⚙️ <b>Система анализирует твои ответы.</b>\nЭто займет около минуты, ответ придет прямо сюда.",
            reply_markup=get_main_menu(), parse_mode="HTML"
        )

    await notify_admins_about_questionnaire(user.id, data, message.bot)
    await state.clear()


# --- ФИЛЬТРЫ ---

async def show_filter_menu(message: Message, state: FSMContext, edit=False):
    data = await state.get_data()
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


@router.callback_query(FiltersState.active, F.data.startswith("filter:"))
async def handle_filter_categories(callback: CallbackQuery, state: FSMContext, db: Database):
    action = callback.data.split(":")[1]
    if action == "date":
        await callback.message.edit_text("📅 Выбери дату:", reply_markup=get_date_filter_keyboard())
    elif action == "campus":
        await callback.message.edit_text("🏛 Выбери кампус:", reply_markup=get_campus_filter_keyboard())
    elif action == "interests":
        await callback.message.edit_text("🎨 Сферы интересов:", reply_markup=get_interests_filter_keyboard(
            (await state.get_data()).get('interests')))
    elif action == "format":
        await callback.message.edit_text("🎭 Формат:", reply_markup=get_format_filter_keyboard())
    elif action == "access":
        await callback.message.edit_text("♿ Доступность:", reply_markup=get_access_filter_keyboard())
    elif action == "back":
        await show_filter_menu(callback.message, state, edit=True)
    elif action == "reset":
        await state.update_data(interests=[], campus="Любой", date="Любая", format="Любой", access="Любая")
        await show_filter_menu(callback.message, state, edit=True)
    elif action == "apply":
        await apply_filters_logic(callback, state, db)
    await callback.answer()


@router.callback_query(FiltersState.active,
                       F.data.func(lambda d: any(d.startswith(p) for p in ["c:", "d:", "f_t:", "a:"])))
async def proc_simple_f(c: CallbackQuery, state: FSMContext):
    p, v = c.data.split(":");
    m = {"c": "campus", "d": "date", "f_t": "format", "a": "access"}
    await state.update_data({m[p]: v});
    await show_filter_menu(c.message, state, edit=True);
    await c.answer()


@router.callback_query(FiltersState.active, F.data.startswith("i:"))
async def toggle_i(c: CallbackQuery, state: FSMContext):
    val = c.data.split(":")[1];
    d = await state.get_data();
    cur = d.get('interests', [])
    if val in cur:
        cur.remove(val)
    else:
        cur.append(val)
    await state.update_data(interests=cur)
    await c.message.edit_reply_markup(reply_markup=get_interests_filter_keyboard(cur));
    await c.answer()


@router.callback_query(FiltersState.active, F.data == "interests_done")
async def i_done(c: CallbackQuery, state: FSMContext): await show_filter_menu(c.message, state,
                                                                              edit=True); await c.answer()


async def apply_filters_logic(c: CallbackQuery, state: FSMContext, db: Database):
    fltr = await state.get_data()
    db.log_action(c.from_user.id, "APPLY_FILTERS", f"{fltr}")
    await send_live_log(c.bot, c.from_user, "ПРИМЕНИЛ ФИЛЬТРЫ", f"{fltr}")
    await c.message.edit_text("⌛ Поиск в базе данных...")
    sheets = GoogleSheetsClient(Config.GOOGLE_SHEET_URL)
    filtered = sheets.filter_events(sheets.get_events(), fltr)
    if not filtered:
        await c.message.answer("😔 Ничего не нашлось. Попробуй другие фильтры!", reply_markup=get_main_menu())
    else:
        random.shuffle(filtered)
        await c.message.answer(f"✅ Найдено: {len(filtered)}")
        for e in filtered[:5]:
            is_fav = db.is_favorite(c.from_user.id, e.id)
            await c.message.answer(
                e.to_card(),
                parse_mode="HTML",
                reply_markup=get_event_card_keyboard(e.id, e.link, e.reg_link, is_fav)
            )
    await state.clear();
    await c.answer()


# --- ИЗБРАННОЕ И НАПОМИНАНИЯ ---

@router.callback_query(F.data.startswith("f:"))
async def fav_toggle(c: CallbackQuery, db: Database):
    eid = c.data.split(":")[1]
    uid = c.from_user.id

    # Берем HTML текст, чтобы ссылки были кликабельными
    full_text_html = c.message.html_text
    plain_text = c.message.text
    title = plain_text.split('\n')[0]

    # Извлекаем "чистую" дату для планировщика (убираем HTML теги)
    raw_dt = ""
    for line in plain_text.split('\n'):
        if "Когда:" in line:
            # Убираем всё лишнее, оставляя только "17.02.2026 12:00"
            clean_line = line.replace("📅", "").replace("Когда:", "").replace("|", " ").replace("⏰", "").strip()
            raw_dt = " ".join(clean_line.split())
            break

    print(f"--- DEBUG: Извлеченная дата: '{raw_dt}' ---")

    if db.is_favorite(uid, eid):
        db.remove_favorite(uid, eid)
        await c.answer("❌ Удалено из избранного")
    else:
        # Передаем 5 аргументов в базу
        db.add_favorite(uid, eid, title, raw_dt, full_text_html)

        db.log_action(uid, "ADD_FAVORITE", title)
        await send_live_log(c.bot, c.from_user, "ДОБАВИЛ В ИЗБРАННОЕ", title)
        await c.answer("❤️ Сохранено!")

        # ТВОЙ ТЕКСТ СООБЩЕНИЯ
        await c.message.answer(
            f"Я рад, что тебе понравилось мероприятие <b>«{title}»</b>! \n\nХочешь, я напомню тебе о нём незадолго до начала?",
            parse_mode="HTML",
            reply_markup=get_reminder_offer_keyboard(eid)
        )

    # Обновление кнопок на карточке
    reg_url, info_url = None, None
    if c.message.reply_markup:
        for row in c.message.reply_markup.inline_keyboard:
            for btn in row:
                if btn.url:
                    if "Регистрация" in btn.text:
                        reg_url = btn.url
                    else:
                        info_url = btn.url
    await c.message.edit_reply_markup(
        reply_markup=get_event_card_keyboard(eid, info_url, reg_url, db.is_favorite(uid, eid)))

@router.callback_query(F.data.startswith("rem_y:"))
async def rem_yes(c: CallbackQuery):
    await c.message.edit_text("Отлично! За сколько времени до начала мне тебе написать?",
                              reply_markup=get_reminder_time_keyboard(c.data.split(":")[1]))


@router.callback_query(F.data.startswith("time:"))
async def rem_time(c: CallbackQuery, db: Database):
    _, eid, offset = c.data.split(":");
    db.set_reminder_offset(c.from_user.id, eid, int(offset))
    db.log_action(c.from_user.id, "SET_REMINDER", f"{offset} мин")
    await send_live_log(c.bot, c.from_user, "УСТАНОВИЛ НАПОМИНАНИЕ", f"За {offset} мин")
    await c.message.edit_text(
        f"✅ <b>Напоминание установлено!</b>\nЯ напишу тебе за {offset} мин до начала мероприятия.", parse_mode="HTML")


@router.callback_query(F.data.startswith("rem_n:"))
async def rem_no(c: CallbackQuery): await c.message.edit_text("Окей, если передумаешь — ищи ивент в 'Избранном'!")