"""
Модуль с клавиатурами для Telegram бота
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from typing import List, Dict, Optional


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    keyboard = [
        [InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip")],
        [InlineKeyboardButton("🗺 Мои путешествия", callback_data="my_trips")],
        [InlineKeyboardButton("💰 Баланс", callback_data="balance")],
        [InlineKeyboardButton("📊 История расходов", callback_data="history")],
        [InlineKeyboardButton("🔄 Изменить курс", callback_data="change_rate")],
        [InlineKeyboardButton("ℹ️ Помощь", callback_data="help")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_trips_keyboard(trips: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура для выбора путешествия"""
    keyboard = []

    for trip in trips:
        trip_name = trip.get('trip_name', 'Без названия')
        is_active = "✅ " if trip.get('is_active') else ""
        button_text = f"{is_active}{trip_name}"
        keyboard.append([
            InlineKeyboardButton(
                button_text,
                callback_data=f"select_trip_{trip['id']}"
            )
        ])

    # Кнопки управления
    keyboard.append([
        InlineKeyboardButton("➕ Новое путешествие", callback_data="create_trip"),
        InlineKeyboardButton("🗑 Удалить", callback_data="delete_trip_menu")
    ])
    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data="main_menu")
    ])

    return InlineKeyboardMarkup(keyboard)


def get_confirm_keyboard(action: str, data: str = "") -> InlineKeyboardMarkup:
    """Клавиатура подтверждения действия"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Да", callback_data=f"confirm_{action}_{data}"),
            InlineKeyboardButton("❌ Нет", callback_data=f"cancel_{action}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_expense_categories_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура категорий расходов"""
    categories = [
        ("🍽 Еда", "food"),
        ("🏨 Жилье", "accommodation"),
        ("🚗 Транспорт", "transport"),
        ("🎫 Развлечения", "entertainment"),
        ("🛍 Шоппинг", "shopping"),
        ("💊 Здоровье", "health"),
        ("📞 Связь", "communication"),
        ("🎁 Сувениры", "souvenirs"),
        ("⚡ Другое", "other")
    ]

    keyboard = []
    row = []
    for i, (name, value) in enumerate(categories):
        row.append(InlineKeyboardButton(name, callback_data=f"category_{value}"))
        if (i + 1) % 2 == 0:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data="cancel_expense")
    ])

    return InlineKeyboardMarkup(keyboard)


def get_history_navigation_keyboard(page: int, total_pages: int, trip_id: Optional[int] = None) -> InlineKeyboardMarkup:
    """Клавиатура навигации по истории"""
    trip_param = f"_{trip_id}" if trip_id else ""

    keyboard = []

    # Кнопки навигации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton("⬅️ Назад", callback_data=f"history_page_{page - 1}{trip_param}")
        )

    nav_buttons.append(
        InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="current_page")
    )

    if page < total_pages - 1:
        nav_buttons.append(
            InlineKeyboardButton("Вперед ➡️", callback_data=f"history_page_{page + 1}{trip_param}")
        )

    if nav_buttons:
        keyboard.append(nav_buttons)

    # Управление
    keyboard.append([
        InlineKeyboardButton("🗑 Очистить историю", callback_data=f"clear_history{trip_param}"),
        InlineKeyboardButton("📊 Статистика", callback_data=f"stats{trip_param}")
    ])
    keyboard.append([
        InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
    ])

    return InlineKeyboardMarkup(keyboard)


def get_rate_choice_keyboard() -> InlineKeyboardMarkup:
    """Выбор источника курса"""
    keyboard = [
        [
            InlineKeyboardButton("📊 Автокурс", callback_data="rate_auto"),
            InlineKeyboardButton("✍️ Ввести вручную", callback_data="rate_manual")
        ],
        [InlineKeyboardButton("🔙 Назад", callback_data="cancel_create")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены"""
    keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="cancel")]]
    return InlineKeyboardMarkup(keyboard)


def get_currency_keyboard(currencies: List[str]) -> InlineKeyboardMarkup:
    """Клавиатура для выбора валюты"""
    keyboard = []
    row = []

    for i, currency in enumerate(currencies):
        row.append(InlineKeyboardButton(currency, callback_data=f"currency_{currency}"))
        if (i + 1) % 3 == 0:
            keyboard.append(row)
            row = []

    if row:
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton("🔍 Поиск", callback_data="search_currency"),
        InlineKeyboardButton("🔙 Назад", callback_data="back_to_country")
    ])

    return InlineKeyboardMarkup(keyboard)


def get_delete_trip_keyboard(trips: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура для удаления путешествий"""
    keyboard = []

    for trip in trips:
        trip_name = trip.get('trip_name', 'Без названия')
        keyboard.append([
            InlineKeyboardButton(
                f"🗑 {trip_name}",
                callback_data=f"delete_trip_{trip['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton("🔙 Назад", callback_data="my_trips")
    ])

    return InlineKeyboardMarkup(keyboard)


def get_help_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура помощи"""
    keyboard = [
        [InlineKeyboardButton("📚 Команды", callback_data="help_commands")],
        [InlineKeyboardButton("❓ Как пользоваться", callback_data="help_usage")],
        [InlineKeyboardButton("💱 Курсы валют", callback_data="help_rates")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)
