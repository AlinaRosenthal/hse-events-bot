from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from typing import List

# --- Главное меню ---
def get_main_menu():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🎯 Интеллектуальный подбор"), KeyboardButton(text="🔍 Фильтры")],
        [KeyboardButton(text="⭐ Избранное"), KeyboardButton(text="ℹ️ Помощь")]
    ], resize_keyboard=True)

# --- Клавиатуры Анкеты (Wizard of Oz) ---
def get_survey_q1():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="1-2 раза"), KeyboardButton(text="3-5")],
        [KeyboardButton(text="6-10"), KeyboardButton(text="Больше 10")],
        [KeyboardButton(text="Не хочу")]
    ], resize_keyboard=True, one_time_keyboard=True)

def get_survey_vibe():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🧘 Ресурс на нуле. Хочу отдохнуть/почиллить!")],
        [KeyboardButton(text="💃 Party mode. Хочу движ, тусовки, знакомства")],
        [KeyboardButton(text="🧠 Ботать и расти. Лекции, карьера, навыки, знания")],
        [KeyboardButton(text="🎨 Культурный код. Искусство, театр, кино")]
    ], resize_keyboard=True, one_time_keyboard=True)

def get_survey_comp():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="👤 Соло. Хочу побыть один / найти новых людей там")],
        [KeyboardButton(text="👯 С друзьями. Большой/маленькой компанией")],
        [KeyboardButton(text="❤️ С крашем/второй половинкой. Нужна романтика")]
    ], resize_keyboard=True, one_time_keyboard=True)

def get_survey_loc():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🛰 Готов(а) сорваться куда угодно ради годного ивента")],
        [KeyboardButton(text="📍 Центр (Покра / Мясо / Басмач)")],
        [KeyboardButton(text="🏢 Шаболовка (ВШБ)")],
        [KeyboardButton(text="🚋 Строгино (МИЭМ)")],
        [KeyboardButton(text="🏠 Из общаги не выйду. Ищу онлайн или движ в общаге")]
    ], resize_keyboard=True, one_time_keyboard=True)

def get_skip_keyboard():
    """Кнопка пропуска для открытого вопроса анкеты"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Пропустить (Скип) ⏭", callback_data="survey_skip")]
    ])

# --- Фильтры ---
def get_filters_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Дата", callback_data="filter:date"),
         InlineKeyboardButton(text="🏛 Кампус", callback_data="filter:campus")],
        [InlineKeyboardButton(text="🎨 Интересы", callback_data="filter:interests")],
        [InlineKeyboardButton(text="🎭 Формат", callback_data="filter:format")],
        [InlineKeyboardButton(text="♿ Доступность", callback_data="filter:access")],
        [InlineKeyboardButton(text="✅ Применить фильтры", callback_data="filter:apply")],
        [InlineKeyboardButton(text="❌ Сбросить", callback_data="filter:reset")]
    ])

def get_date_filter_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сегодня", callback_data="d:сегодня"), InlineKeyboardButton(text="Завтра", callback_data="d:завтра")],
        [InlineKeyboardButton(text="Ближайшая неделя", callback_data="d:неделя")],
        [InlineKeyboardButton(text="Любая", callback_data="d:Любая")],
        [InlineKeyboardButton(text="← Назад", callback_data="filter:back")]
    ])

def get_campus_filter_keyboard():
    btns = ["Покровка", "Шаболовка", "Мясницкая", "МИЭМ", "Онлайн"]
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=b, callback_data=f"c:{b}")] for b in btns] + [[InlineKeyboardButton(text="← Назад", callback_data="filter:back")]])

def get_format_filter_keyboard():
    btns = ["Лекция", "Мастер-класс", "Хакатон", "Встреча", "Развлечение"]
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=b, callback_data=f"f_t:{b}")] for b in btns] + [[InlineKeyboardButton(text="← Назад", callback_data="filter:back")]])

def get_access_filter_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Без регистрации", callback_data="a:открытые")],
        [InlineKeyboardButton(text="Бесплатно", callback_data="a:бесплатно")],
        [InlineKeyboardButton(text="← Назад", callback_data="filter:back")]
    ])

def get_interests_filter_keyboard(selected: List[str] = None):
    if not selected: selected = []
    interests = [
        ("Культура и искусство", "🎨", "Культура"), ("Технологии и IT", "💻", "Технологии"),
        ("Бизнес и предпринимательство", "💼", "Бизнес"), ("Медиа и коммуникации", "📱", "Медиа"),
        ("Волонтёрство", "❤️", "Волонтёрство"), ("Спорт и здоровье", "🏃", "Спорт"),
        ("Саморазвитие", "🧠", "Саморазвитие"), ("Развлечения", "🎉", "Развлечения"),
        ("Образование", "🎓", "Образование"), ("Карьера", "💼", "Карьера")
    ]
    kb = []
    for name, emo, tech in interests:
        m = "✅ " if tech in selected else ""
        kb.append([InlineKeyboardButton(text=f"{m}{emo} {name}", callback_data=f"i:{tech}")])
    kb.append([InlineKeyboardButton(text="✅ Готово", callback_data="interests_done")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_reminder_offer_keyboard(event_id: str):
    """Предложение поставить напоминание"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, напомни", callback_data=f"rem_y:{event_id}")],
        [InlineKeyboardButton(text="❌ Нет, спасибо", callback_data=f"rem_n:{event_id}")]
    ])


def get_reminder_time_keyboard(event_id: str):
    """Выбор времени за сколько напомнить"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏳ За 30 минут", callback_data=f"time:{event_id}:30")],
        [InlineKeyboardButton(text="⏳ За 1 час", callback_data=f"time:{event_id}:60")],
        [InlineKeyboardButton(text="⏳ За 3 часа", callback_data=f"time:{event_id}:180")],
        [InlineKeyboardButton(text="← Отмена", callback_data=f"rem_n:{event_id}")]
    ])

# --- Карточка ---
def get_event_card_keyboard(event_id: str, info_url: str = None, reg_url: str = None, is_fav: bool = False):
    star = "❤️ В избранном" if is_fav else "🤍 В избранное"
    kb = [[InlineKeyboardButton(text=star, callback_data=f"f:{event_id}")]]
    if info_url: kb.append([InlineKeyboardButton(text="ℹ️ Подробнее", url=info_url)])
    if reg_url and reg_url != info_url: kb.append([InlineKeyboardButton(text="📝 Регистрация", url=reg_url)])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def get_admin_menu():
    """Главное меню режима Визарда"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📬 Проверить анкеты")],
            [KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="🚪 Выйти из режима визарда")]
        ],
        resize_keyboard=True
    )

def get_answer_questionnaire_keyboard(user_id: int):
    """Кнопки под анкетой в чате админов"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Ответить пользователю", callback_data=f"answer_user:{user_id}")],
        [InlineKeyboardButton(text="⏭ Пропустить", callback_data=f"skip_user:{user_id}")]
    ])