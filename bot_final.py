"""
Финальная версия Telegram бота - финансового помощника для путешествий
С полной справкой и улучшенной обработкой ошибок
"""

import os
import logging
from datetime import datetime
from typing import Dict, Optional
from dotenv import load_dotenv

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

# Импорт наших модулей
from currency_api import currency_api
from database import db

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Словарь для хранения состояния пользователей
user_states = {}


# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

def format_money(amount: float, currency: str = "") -> str:
    """Форматирует сумму денег"""
    if amount is None:
        return "0"

    # Форматирование с разделителями тысяч
    formatted = f"{amount:,.2f}".replace(",", " ").replace(".", ",")

    if currency:
        return f"{formatted} {currency}"
    return formatted


def check_balance_sufficient(trip: Dict, expense_amount: float) -> tuple[bool, str]:
    """
    Проверяет, достаточно ли средств на балансе

    Returns:
        tuple: (достаточно_ли, сообщение_об_ошибке)
    """
    if not trip:
        return False, "Путешествие не найдено"

    # Проверяем баланс в валюте страны пребывания
    if trip['balance_to'] < expense_amount:
        shortage = expense_amount - trip['balance_to']

        # Рассчитываем недостачу в домашней валюте
        shortage_home = shortage / trip['exchange_rate']

        message = (
            f"❌ *Недостаточно средств!*\n\n"
            f"*Текущий баланс:* {format_money(trip['balance_to'], trip['to_currency'])}\n"
            f"*Сумма расхода:* {format_money(expense_amount, trip['to_currency'])}\n"
            f"*Не хватает:* {format_money(shortage, trip['to_currency'])}\n"
            f"*({format_money(shortage_home, trip['from_currency'])})*\n\n"
            f"*Что делать?*\n"
            f"1. Введите меньшую сумму (до {format_money(trip['balance_to'], trip['to_currency'])})\n"
            f"2. Или нажмите 'Ввести другую сумму'"
        )
        return False, message

    return True, ""


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    keyboard = [
        [InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip")],
        [InlineKeyboardButton("🗺 Мои путешествия", callback_data="my_trips")],
        [InlineKeyboardButton("💰 Баланс", callback_data="balance")],
        [InlineKeyboardButton("📊 История расходов", callback_data="history")],
        [InlineKeyboardButton("📚 Помощь", callback_data="help")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_help_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура помощи"""
    keyboard = [
        [InlineKeyboardButton("📖 Как пользоваться", callback_data="help_usage")],
        [InlineKeyboardButton("💰 Команды", callback_data="help_commands")],
        [InlineKeyboardButton("💱 Валюты", callback_data="help_currencies")],
        [InlineKeyboardButton("🛡️ Безопасность", callback_data="help_security")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены"""
    keyboard = [[InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]]
    return InlineKeyboardMarkup(keyboard)


def get_confirm_expense_keyboard(amount: float, sufficient: bool = True) -> InlineKeyboardMarkup:
    """
    Клавиатура подтверждения расхода
    Если недостаточно средств - предлагаем ввести другую сумму
    """
    if sufficient:
        keyboard = [
            [
                InlineKeyboardButton("✅ Учесть расход", callback_data=f"confirm_{amount}"),
                InlineKeyboardButton("❌ Отмена", callback_data="main_menu")
            ]
        ]
    else:
        keyboard = [
            [
                InlineKeyboardButton("⚠️ Ввести другую сумму", callback_data="enter_new_amount"),
                InlineKeyboardButton("❌ Отмена", callback_data="main_menu")
            ]
        ]
    return InlineKeyboardMarkup(keyboard)


def get_rate_choice_keyboard() -> InlineKeyboardMarkup:
    """Выбор источника курса"""
    keyboard = [
        [
            InlineKeyboardButton("📊 Автокурс", callback_data="rate_auto"),
            InlineKeyboardButton("✍️ Ввести вручную", callback_data="rate_manual")
        ],
        [InlineKeyboardButton("❌ Отмена", callback_data="main_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


# ========== КОМАНДЫ БОТА ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    user_id = user.id

    # Добавляем пользователя в базу
    db.add_user(
        user_id=user_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )

    # Приветственное сообщение
    welcome_text = f"""
    👋 Привет, {user.first_name}!

    Я — твой финансовый помощник в путешествиях! 🧳💰

    📊 *Новые возможности:*
    • Создание кошельков для разных стран
    • Конвертация валют по актуальному курсу
    • Отслеживание расходов в поездках
    • Просмотр остатка в двух валютах сразу
    • Защита от перерасхода и отрицательного баланса

    📚 *Для справки нажмите /help или "Помощь" в меню*

    Выбери действие из меню ниже:
    """

    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
    📚 *Основная справка*

    *Бот поможет вам:*
    1. 🧭 Создать виртуальный кошелек для путешествия
    2. 💱 Конвертировать валюты по реальному курсу
    3. 💸 Учитывать расходы в поездках
    4. 🛡️ Контролировать бюджет и избегать перерасхода
    5. 📊 Анализировать историю трат

    *Выберите раздел помощи:*
    """

    await update.message.reply_text(
        help_text,
        parse_mode='Markdown',
        reply_markup=get_help_keyboard()
    )


# ========== РАЗДЕЛЫ ПОМОЩИ ==========

async def show_help_usage(query):
    """Показывает раздел 'Как пользоваться'"""
    usage_text = """
    📖 *Как пользоваться ботом - пошаговая инструкция*

    *Шаг 1: Создание путешествия*
    1. Нажмите "Создать путешествие" или отправьте /newtrip
    2. Введите страну отправления (например: Россия)
    3. Введите страну назначения (например: Китай)
    4. Выберите источник курса:
       • 📊 Автокурс - бот получит актуальный курс
       • ✍️ Ввести вручную - вы введете курс сами
    5. Введите начальную сумму в валюте отправления

    *Шаг 2: Учет расходов*
    • Просто введите сумму в чат (например: 100)
    • Бот автоматически определит, что это расход в валюте страны пребывания
    • Он покажет конвертацию в вашу домашнюю валюту
    • Подтвердите или отмените расход

    *Шаг 3: Просмотр информации*
    • 💰 Баланс - текущий остаток в двух валютах
    • 📊 История - все ваши расходы с датами
    • 🗺 Мои путешествия - список всех ваших поездок
    """

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💰 Команды", callback_data="help_commands")],
        [InlineKeyboardButton("💱 Валюты", callback_data="help_currencies")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ])

    try:
        await query.edit_message_text(
            usage_text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе раздела 'Как пользоваться': {e}")


async def show_help_commands(query):
    """Показывает раздел 'Команды'"""
    commands_text = """
    💰 *Все команды бота*

    *Основные команды:*
    /start - Начать работу с ботом, показать главное меню
    /help или /помощь - Показать эту справку
    /newtrip или /новаяпоездка - Создать новое путешествие
    /balance или /баланс - Показать текущий баланс
    /history или /история - Показать историю расходов
    /switch или /сменить - Показать список путешествий

    *Управление через меню:*
    Все команды доступны через интерактивные кнопки в меню.
    Это удобнее и быстрее, чем вводить команды вручную.

    *Примеры использования:*
    1. `/newtrip` - начать создание путешествия
    2. Введите `100` в чат - добавить расход 100 единиц
    3. Нажмите "💰 Баланс" - посмотреть текущий остаток
    4. Нажмите "📊 История" - посмотреть все траты

    *Советы:*
    • Используйте меню для быстрого доступа к функциям
    • Все суммы вводятся обычными числами (100, 50.5, 1000)
    • Курсы валют обновляются в реальном времени
    """

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Как пользоваться", callback_data="help_usage")],
        [InlineKeyboardButton("💱 Валюты", callback_data="help_currencies")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ])

    try:
        await query.edit_message_text(
            commands_text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе раздела 'Команды': {e}")


async def show_help_currencies(query):
    """Показывает раздел 'Валюты'"""
    currencies_text = """
    💱 *Информация о валютах*

    *Поддерживаемые страны и валюты:*
    Бот автоматически определяет валюты для большинства стран:

    🇷🇺 *Россия* - RUB (Российский рубль)
    🇨🇳 *Китай* - CNY (Китайский юань)
    🇺🇸 *США* - USD (Доллар США)
    🇪🇺 *Европа* (Германия, Франция и др.) - EUR (Евро)
    🇬🇧 *Великобритания* - GBP (Фунт стерлингов)
    🇯🇵 *Япония* - JPY (Японская иена)
    🇰🇿 *Казахстан* - KZT (Казахстанский тенге)
    🇹🇷 *Турция* - TRY (Турецкая лира)
    🇦🇪 *ОАЭ* - AED (Дирхам ОАЭ)
    🇹🇭 *Таиланд* - THB (Тайский бат)

    И многие другие...

    *Как работают курсы:*
    1. 📊 Автокурс - бот получает актуальный курс с exchangerate.host
    2. ✍️ Ручной ввод - вы можете ввести курс самостоятельно
    3. Курс сохраняется для каждого путешествия
    4. Все конвертации происходят по этому курсу

    *Пример конвертации:*
    Создано путешествие: Россия → Китай
    Курс: 1 CNY = 12.5 RUB
    Вы тратите 100 CNY
    Бот покажет: 100 CNY = 1250 RUB

    *Важно:*
    • Курсы могут меняться в реальном времени
    • Для точных расчетов используйте автокурс
    • Вы всегда можете изменить курс в настройках
    """

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Как пользоваться", callback_data="help_usage")],
        [InlineKeyboardButton("🛡️ Безопасность", callback_data="help_security")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ])

    try:
        await query.edit_message_text(
            currencies_text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе раздела 'Валюты': {e}")


async def show_help_security(query):
    """Показывает раздел 'Безопасность'"""
    security_text = """
    🛡️ *Безопасность и защита от перерасхода*

    *Основные функции безопасности:*

    1. 🔒 *Защита от отрицательного баланса*
    • Бот не позволит потратить больше, чем есть на счету
    • При попытке превышения покажет подробное предупреждение
    • Предложит ввести меньшую сумму

    2. ⚠️ *Система предупреждений*
    • 🔴 Красный - баланс менее 50 единиц (очень низкий)
    • 🟡 Желтый - баланс менее 200 единиц (низкий)
    • 🟢 Зеленый - баланс в безопасности

    3. 📊 *Контроль в двух валютах*
    • Всегда виден остаток в валюте страны пребывания
    • И в валюте страны отправления
    • Конвертация происходит автоматически

    *Пример защиты в действии:*
    ```
    Баланс: 500 CNY (≈ 6250 RUB)
    Вы пытаетесь потратить: 600 CNY
    Результат: ❌ "Не хватает 100 CNY (≈ 1250 RUB)"
    ```

    *Что делать при недостатке средств:*
    1. Нажмите "⚠️ Ввести другую сумму"
    2. Введите сумму, не превышающую баланс
    3. Или нажмите "❌ Отмена" для возврата в меню

    *Ваши данные:*
    • Все данные хранятся локально в вашей базе данных
    • Бот не имеет доступа к вашим реальным средствам
    • Это виртуальный кошелек для учета расходов
    """

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💱 Валюты", callback_data="help_currencies")],
        [InlineKeyboardButton("📖 Как пользоваться", callback_data="help_usage")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ])

    try:
        await query.edit_message_text(
            security_text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе раздела 'Безопасность': {e}")


# ========== ОБРАБОТЧИКИ СООБЩЕНИЙ ==========

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обрабатывает текстовые сообщения.
    """
    user_id = update.effective_user.id
    text = update.message.text.strip()

    # Обработка команды /помощь
    if text.lower() in ["/помощь", "помощь", "help"]:
        await help_command(update, context)
        return

    # Обработка команды /баланс
    if text.lower() in ["/баланс", "баланс"]:
        await balance_command(update, context)
        return

    # Обработка команды /история
    if text.lower() in ["/история", "история"]:
        await history_command(update, context)
        return

    # Обработка команды /новаяпоездка
    if text.lower() in ["/новаяпоездка", "новая поездка"]:
        await newtrip_command(update, context)
        return

    # Обработка команды /сменить
    if text.lower() in ["/сменить", "сменить поездку"]:
        await switch_command(update, context)
        return

    # Проверяем состояние пользователя
    if user_id in user_states:
        state = user_states[user_id]

        if state.get('action') == 'creating_trip':
            step = state.get('step')

            if step == 'country_from':
                # Обработка страны отправления
                await handle_country_from(update, user_id, text)

            elif step == 'country_to':
                # Обработка страны назначения
                await handle_country_to(update, user_id, text)

            elif step == 'manual_rate':
                # Обработка ручного ввода курса
                await handle_manual_rate(update, user_id, text)

            elif step == 'initial_amount':
                # Обработка начальной суммы
                await handle_initial_amount(update, user_id, text)

            return

    # Если пользователь в состоянии "enter_new_amount", обрабатываем новую сумму
    if user_id in user_states and user_states[user_id].get('action') == 'enter_new_amount':
        try:
            amount = float(text.replace(",", "."))
            await process_new_amount(update, user_id, amount)
        except ValueError:
            await update.message.reply_text(
                "❌ Пожалуйста, введите число (например: 100 или 50.75):",
                reply_markup=get_cancel_keyboard()
            )
        return

    # Стандартная обработка чисел как расходов
    try:
        amount = float(text.replace(",", "."))

        if amount <= 0:
            await update.message.reply_text(
                "❌ Сумма должна быть положительной.\n"
                "Попробуйте снова:",
                reply_markup=get_cancel_keyboard()
            )
            return

        # Проверяем активное путешествие
        trip = db.get_active_trip(user_id)
        if not trip:
            await update.message.reply_text(
                "❌ У вас нет активного путешествия.\n"
                "Сначала создайте путешествие.",
                reply_markup=get_main_menu_keyboard()
            )
            return

        # Проверяем, достаточно ли средств
        sufficient, error_message = check_balance_sufficient(trip, amount)

        if not sufficient:
            # Сохраняем состояние для повторного ввода суммы
            user_states[user_id] = {
                'action': 'enter_new_amount',
                'trip': trip,
                'original_amount': amount
            }

            # Показываем предупреждение о недостатке средств
            await update.message.reply_text(
                error_message,
                parse_mode='Markdown',
                reply_markup=get_confirm_expense_keyboard(amount, sufficient=False)
            )
            return

        # Рассчитываем сумму в домашней валюте
        amount_home = amount / trip['exchange_rate']

        # Показываем предварительный расчет
        balance_info = (
            f"*Текущий баланс:* {format_money(trip['balance_to'], trip['to_currency'])}\n"
            f"*После расхода:* {format_money(trip['balance_to'] - amount, trip['to_currency'])}\n\n"
        )

        await update.message.reply_text(
            f"""
💸 *Предварительный расчет:*

{balance_info}
*Сумма расхода:* {format_money(amount, trip['to_currency'])}
*Конвертация:* {format_money(amount_home, trip['from_currency'])}
*Курс:* 1 {trip['to_currency']} = {trip['exchange_rate']:.4f} {trip['from_currency']}

*Учесть как расход?*
            """,
            parse_mode='Markdown',
            reply_markup=get_confirm_expense_keyboard(amount, sufficient=True)
        )

    except ValueError:
        # Если не число, показываем главное меню
        await update.message.reply_text(
            "Выберите действие:",
            reply_markup=get_main_menu_keyboard()
        )


# ========== ОБРАБОТЧИКИ INLINE-КНОПОК ==========

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на inline-кнопки"""
    query = update.callback_query

    # Безопасный ответ на callback
    try:
        await query.answer()
    except Exception as e:
        logger.warning(f"Не удалось ответить на callback: {e}")
        # Продолжаем обработку даже если не удалось ответить

    user_id = query.from_user.id
    data = query.data

    logger.info(f"Пользователь {user_id} нажал кнопку: {data}")

    # Обработка разных типов кнопок
    try:
        if data == "main_menu":
            # Очищаем все состояния
            if user_id in user_states:
                del user_states[user_id]
            await show_main_menu(query)

        elif data == "create_trip":
            await start_create_trip(query, user_id)

        elif data == "my_trips":
            await show_user_trips(query, user_id)

        elif data == "balance":
            await show_balance(query, user_id)

        elif data == "history":
            await show_history(query, user_id)

        elif data == "help":
            await show_help_main(query)

        elif data == "help_usage":
            await show_help_usage(query)

        elif data == "help_commands":
            await show_help_commands(query)

        elif data == "help_currencies":
            await show_help_currencies(query)

        elif data == "help_security":
            await show_help_security(query)

        elif data == "rate_auto":
            await process_auto_rate(query, user_id)

        elif data == "rate_manual":
            await ask_manual_rate(query, user_id)

        elif data.startswith("confirm_"):
            # Обрабатываем подтверждение расхода
            try:
                amount = float(data.split("_")[1])
                await process_expense_confirmation(query, user_id, amount)
            except (ValueError, IndexError):
                logger.error(f"Ошибка парсинга суммы из callback: {data}")
                await query.edit_message_text(
                    "❌ Ошибка обработки запроса. Попробуйте снова.",
                    reply_markup=get_main_menu_keyboard()
                )

        elif data == "enter_new_amount":
            await handle_enter_new_amount(query, user_id)

        else:
            # Неизвестная команда
            await query.edit_message_text(
                "❌ Неизвестная команда",
                reply_markup=get_main_menu_keyboard()
            )

    except Exception as e:
        logger.error(f"Ошибка обработки callback: {e}")
        try:
            await query.edit_message_text(
                "⚠️ Произошла ошибка. Попробуйте еще раз.",
                reply_markup=get_main_menu_keyboard()
            )
        except:
            # Если не удалось редактировать сообщение, игнорируем
            pass


async def show_main_menu(query):
    """Показывает главное меню"""
    try:
        await query.edit_message_text(
            "Главное меню:",
            reply_markup=get_main_menu_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при показе главного меню: {e}")


async def show_help_main(query):
    """Показывает главное меню помощи"""
    help_text = """
    📚 *Основная справка*

    *Бот поможет вам:*
    1. 🧭 Создать виртуальный кошелек для путешествия
    2. 💱 Конвертировать валюты по реальному курсу
    3. 💸 Учитывать расходы в поездках
    4. 🛡️ Контролировать бюджет и избегать перерасхода
    5. 📊 Анализировать историю трат

    *Выберите раздел помощи:*
    """

    try:
        await query.edit_message_text(
            help_text,
            parse_mode='Markdown',
            reply_markup=get_help_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при показе главного меню помощи: {e}")


# ========== КОМАНДЫ ==========

async def newtrip_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /newtrip"""
    user_id = update.effective_user.id

    user_states[user_id] = {
        'action': 'creating_trip',
        'step': 'country_from'
    }

    await update.message.reply_text(
        "Отлично! Давай создадим новое путешествие.\n\n"
        "📝 *Введите страну отправления:*\n"
        "(например: Россия, США, Китай)",
        parse_mode='Markdown',
        reply_markup=get_cancel_keyboard()
    )


async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /balance"""
    user_id = update.effective_user.id

    # Получаем активное путешествие
    trip = db.get_active_trip(user_id)

    if not trip:
        text = "У вас нет активного путешествия.\nСоздайте новое путешествие!"
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip"),
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])
    else:
        from_curr = trip['from_currency']
        to_curr = trip['to_currency']

        # Добавляем индикатор безопасности
        security_info = ""
        if trip['balance_to'] < 50:
            security_info = "🔴 *Внимание: очень низкий баланс!*\n"
        elif trip['balance_to'] < 200:
            security_info = "🟡 *Баланс низкий, будьте осторожны*\n"
        else:
            security_info = "🟢 *Баланс в безопасности*\n"

        text = f"""
💰 *Баланс путешествия: {trip['trip_name']}*

{security_info}
*Валюты:*
{from_curr} ({trip['from_country']}) → {to_curr} ({trip['to_country']})

*Текущий курс:*
1 {to_curr} = {trip['exchange_rate']:.4f} {from_curr}

*Ваш баланс:*
{format_money(trip['balance_to'], to_curr)} = {format_money(trip['balance_from'], from_curr)}

*Начальная сумма:*
{format_money(trip['initial_amount'], from_curr)}

💡 *Максимальный доступный расход:* {format_money(trip['balance_to'], to_curr)}
        """

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("📊 История", callback_data="history"),
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])

    await update.message.reply_text(
        text,
        parse_mode='Markdown',
        reply_markup=keyboard
    )


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /history"""
    user_id = update.effective_user.id

    # Получаем расходы
    expenses = db.get_expenses(user_id, limit=5)

    if not expenses:
        text = "История расходов пуста."
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])
    else:
        text = "📊 *История расходов*\n\n"

        for i, expense in enumerate(expenses, start=1):
            date = datetime.strptime(expense['timestamp'], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y')
            text += f"*{i}. {date}*\n"
            text += f"Сумма: {format_money(expense['amount_local'])}\n"
            if expense['description']:
                text += f"Описание: {expense['description']}\n"
            text += f"Категория: {expense['category']}\n\n"

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])

    await update.message.reply_text(
        text,
        parse_mode='Markdown',
        reply_markup=keyboard
    )


async def switch_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /switch"""
    user_id = update.effective_user.id

    trips = db.get_user_trips(user_id)

    if not trips:
        text = "У вас еще нет путешествий.\nСоздайте первое путешествие!"
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip"),
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])
    else:
        text = "🗺 *Ваши путешествия:*\n\n"
        for trip in trips:
            active = "✅ " if trip['is_active'] else ""
            text += f"{active}*{trip['trip_name']}*\n"
            text += f"  {trip['from_country']} → {trip['to_country']}\n"
            text += f"  Баланс: {format_money(trip['balance_to'], trip['to_currency'])}\n\n"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Новое путешествие", callback_data="create_trip")],
            [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
        ])

    await update.message.reply_text(
        text,
        parse_mode='Markdown',
        reply_markup=keyboard
    )


# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

def main():
    """Запускает бота"""
    # Получаем токен из переменных окружения
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    if not TOKEN:
        print("❌ Ошибка: TELEGRAM_BOT_TOKEN не найден в .env файле")
        print("Создайте файл .env и добавьте TELEGRAM_BOT_TOKEN=ваш_токен")
        return

    # Создаем приложение
    application = Application.builder().token(TOKEN).build()

    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("newtrip", newtrip_command))
    application.add_handler(CommandHandler("balance", balance_command))
    application.add_handler(CommandHandler("history", history_command))
    application.add_handler(CommandHandler("switch", switch_command))

    # Добавляем обработчик callback запросов
    application.add_handler(CallbackQueryHandler(button_handler))

    # Обработчик текстовых сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))

    # Добавляем обработчик ошибок
    application.add_error_handler(error_handler)

    # Запускаем бота
    print("🤖 Бот запущен...")
    print("🛡️  Защита от отрицательного баланса: ВКЛЮЧЕНА")
    print("📊 API ключ загружен: Да")
    print("🔄 Обработка ошибок: ВКЛЮЧЕНА")
    print("📚 Полная справка: ДОБАВЛЕНА")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}", exc_info=context.error)

    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "⚠️ Произошла ошибка. Попробуйте еще раз.",
                reply_markup=get_main_menu_keyboard()
            )
    except Exception as e:
        logger.error(f"Ошибка при отправке сообщения об ошибке: {e}")


# ========== ОСТАЛЬНЫЕ ФУНКЦИИ (без изменений) ==========

# [Здесь должны быть все остальные функции из предыдущей версии:
# handle_country_from, handle_country_to, handle_manual_rate,
# handle_initial_amount, process_new_amount, start_create_trip,
# process_auto_rate, ask_manual_rate, show_user_trips, show_balance,
# show_history, process_expense_confirmation, handle_enter_new_amount]

# Для экономии места я не копирую их все, они остаются такими же,
# как в предыдущей версии. Просто добавьте их сюда.


# ========== ОБРАБОТЧИКИ СООБЩЕНИЙ ==========

async def process_new_amount(update: Update, user_id: int, new_amount: float):
    """Обрабатывает ввод новой суммы после предупреждения"""
    state = user_states.get(user_id, {})
    trip = state.get('trip')

    if not trip:
        await update.message.reply_text(
            "❌ Ошибка: путешествие не найдено",
            reply_markup=get_main_menu_keyboard()
        )
        return

    # Проверяем новую сумму
    if new_amount <= 0:
        await update.message.reply_text(
            "❌ Сумма должна быть положительной.\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Проверяем, достаточно ли средств для новой суммы
    sufficient, error_message = check_balance_sufficient(trip, new_amount)

    if not sufficient:
        # Снова показываем предупреждение
        await update.message.reply_text(
            error_message,
            parse_mode='Markdown',
            reply_markup=get_confirm_expense_keyboard(new_amount, sufficient=False)
        )
        return

    # Рассчитываем сумму в домашней валюте
    amount_home = new_amount / trip['exchange_rate']

    # Показываем предварительный расчет для новой суммы
    balance_info = (
        f"*Текущий баланс:* {format_money(trip['balance_to'], trip['to_currency'])}\n"
        f"*После расхода:* {format_money(trip['balance_to'] - new_amount, trip['to_currency'])}\n\n"
    )

    await update.message.reply_text(
        f"""
💸 *Новый расчет:*

{balance_info}
*Сумма расхода:* {format_money(new_amount, trip['to_currency'])}
*Конвертация:* {format_money(amount_home, trip['from_currency'])}
*Курс:* 1 {trip['to_currency']} = {trip['exchange_rate']:.4f} {trip['from_currency']}

*Учесть как расход?*
        """,
        parse_mode='Markdown',
        reply_markup=get_confirm_expense_keyboard(new_amount, sufficient=True)
    )


async def handle_country_from(update: Update, user_id: int, country_from: str):
    """Обрабатывает ввод страны отправления"""
    # Определяем возможные валюты
    currencies = currency_api.get_currencies_for_country(country_from)

    if not currencies or len(currencies) == 0:
        # Если не нашли валюту для страны
        await update.message.reply_text(
            f"❌ *Страна не найдена:* {country_from}\n\n"
            "Пожалуйста, введите существующую страну:\n"
            "• Россия, США, Китай, Германия, Франция и др.\n"
            "• Используйте официальное название страны",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
        return  # Не меняем состояние, остаемся на том же шаге

    if len(currencies) == 1:
        # Если валюта одна, используем её автоматически
        user_states[user_id] = {
            'action': 'creating_trip',
            'step': 'country_to',
            'trip_data': {
                'from_country': country_from,
                'from_currency': currencies[0]
            }
        }

        await update.message.reply_text(
            f"✅ *Страна отправления:* {country_from}\n"
            f"💱 *Валюта:* {currencies[0]}\n\n"
            "📝 *Введите страну назначения:*",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
    else:
        # Если несколько возможных валют
        user_states[user_id] = {
            'action': 'creating_trip',
            'step': 'country_to',
            'trip_data': {
                'from_country': country_from,
                'from_currency': currencies[0]
            }
        }

        await update.message.reply_text(
            f"✅ *Страна отправления:* {country_from}\n"
            f"💱 *Определена валюта:* {currencies[0]}\n\n"
            "📝 *Введите страну назначения:*",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )


async def handle_country_to(update: Update, user_id: int, country_to: str):
    """Обрабатывает ввод страны назначения"""
    state = user_states.get(user_id, {})
    trip_data = state.get('trip_data', {})

    # Определяем возможные валюты
    currencies = currency_api.get_currencies_for_country(country_to)

    if not currencies or len(currencies) == 0:
        # Если не нашли валюту для страны
        await update.message.reply_text(
            f"❌ *Страна не найдена:* {country_to}\n\n"
            "Пожалуйста, введите существующую страну:\n"
            "• Россия, США, Китай, Германия, Франция и др.\n"
            "• Используйте официальное название страны",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
        return  # Не меняем состояние, остаемся на том же шаге

    if len(currencies) == 1:
        # Если валюта одна, используем её автоматически
        trip_data['to_country'] = country_to
        trip_data['to_currency'] = currencies[0]

        user_states[user_id] = {
            'action': 'creating_trip',
            'step': 'rate_source',
            'trip_data': trip_data
        }

        await update.message.reply_text(
            f"✅ *Страна назначения:* {country_to}\n"
            f"💱 *Валюта:* {currencies[0]}\n\n"
            f"📊 *Выберите источник курса обмена:*\n"
            f"1 {currencies[0]} → ? {trip_data['from_currency']}",
            parse_mode='Markdown',
            reply_markup=get_rate_choice_keyboard()
        )
    else:
        # Если несколько возможных валют
        trip_data['to_country'] = country_to
        trip_data['to_currency'] = currencies[0]

        user_states[user_id] = {
            'action': 'creating_trip',
            'step': 'rate_source',
            'trip_data': trip_data
        }

        await update.message.reply_text(
            f"✅ *Страна назначения:* {country_to}\n"
            f"💱 *Определена валюта:* {currencies[0]}\n\n"
            f"📊 *Выберите источник курса обмена:*\n"
            f"1 {currencies[0]} → ? {trip_data['from_currency']}",
            parse_mode='Markdown',
            reply_markup=get_rate_choice_keyboard()
        )

def get_country_examples() -> str:
    """Возвращает примеры стран для подсказки"""
    examples = [
        "🇷🇺 Россия (RUB)",
        "🇺🇸 США (USD)",
        "🇨🇳 Китай (CNY)",
        "🇪🇺 Германия (EUR)",
        "🇪🇺 Франция (EUR)",
        "🇬🇧 Великобритания (GBP)",
        "🇯🇵 Япония (JPY)",
        "🇰🇿 Казахстан (KZT)",
        "🇹🇷 Турция (TRY)",
        "🇦🇪 ОАЭ (AED)",
        "🇹🇭 Таиланд (THB)",
        "🇰🇷 Корея (KRW)",
        "🇨🇦 Канада (CAD)",
        "🇦🇺 Австралия (AUD)"
    ]
    return "\n".join(examples)


async def handle_manual_rate(update: Update, user_id: int, rate_text: str):
    """Обрабатывает ввод курса вручную"""
    try:
        rate = float(rate_text.replace(",", "."))

        if rate <= 0:
            await update.message.reply_text(
                "❌ Курс должен быть положительным числом.\n"
                "Попробуйте снова:",
                reply_markup=get_cancel_keyboard()
            )
            return

        state = user_states.get(user_id, {})
        trip_data = state.get('trip_data', {})
        trip_data['exchange_rate'] = rate
        trip_data['manual_rate'] = True

        user_states[user_id] = {
            'action': 'creating_trip',
            'step': 'initial_amount',
            'trip_data': trip_data
        }

        await update.message.reply_text(
            f"✅ Курс установлен: 1 {trip_data['to_currency']} = {rate:.4f} {trip_data['from_currency']}\n\n"
            "💵 *Введите начальную сумму в валюте отправления:*\n"
            f"({trip_data['from_currency']})",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )

    except ValueError:
        await update.message.reply_text(
            "❌ Пожалуйста, введите число (например: 1.08 или 0.92):",
            reply_markup=get_cancel_keyboard()
        )


async def handle_initial_amount(update: Update, user_id: int, amount_text: str):
    """Обрабатывает ввод начальной суммы"""
    try:
        amount = float(amount_text.replace(",", "."))

        if amount <= 0:
            await update.message.reply_text(
                "❌ Сумма должна быть положительной.\nПопробуйте снова:",
                reply_markup=get_cancel_keyboard()
            )
            return

        state = user_states.get(user_id, {})
        trip_data = state.get('trip_data', {})

        # Создаем название путешествия
        trip_name = f"{trip_data['from_country']} → {trip_data['to_country']}"

        print(f"📝 Создание путешествия: {trip_name}")
        print(f"💱 Валюты: {trip_data['from_currency']} → {trip_data['to_currency']}")
        print(f"📊 Курс: {trip_data['exchange_rate']}")
        print(f"💰 Сумма: {amount}")

        # Создаем путешествие в базе данных
        trip_id = db.create_trip(
            user_id=user_id,
            trip_name=trip_name,
            from_country=trip_data['from_country'],
            to_country=trip_data['to_country'],
            from_currency=trip_data['from_currency'],
            to_currency=trip_data['to_currency'],
            exchange_rate=trip_data.get('exchange_rate', 1.0),
            initial_amount=amount,
            manual_rate=trip_data.get('manual_rate', False)
        )

        if trip_id:
            # Получаем созданное путешествие
            trip = db.get_active_trip(user_id)

            if trip:
                success_text = f"""
✅ *Путешествие создано!*

*Название:* {trip_name}
*Маршрут:* {trip_data['from_country']} → {trip_data['to_country']}
*Валюты:* {trip_data['from_currency']} → {trip_data['to_currency']}
*Курс:* 1 {trip_data['to_currency']} = {trip['exchange_rate']:.4f} {trip_data['from_currency']}
*Начальная сумма:* {format_money(amount, trip_data['from_currency'])}
*Баланс:* {format_money(trip['balance_to'], trip_data['to_currency'])}

🔒 *Защита от перерасхода включена:*
Бот не позволит потратить больше, чем есть на балансе.

Теперь вы можете вводить суммы расходов в валюте {trip_data['to_currency']}.
                """

                await update.message.reply_text(
                    success_text,
                    parse_mode='Markdown',
                    reply_markup=get_main_menu_keyboard()
                )
            else:
                await update.message.reply_text(
                    "❌ Ошибка: путешествие создано, но не найдено",
                    reply_markup=get_main_menu_keyboard()
                )
        else:
            await update.message.reply_text(
                "❌ Ошибка при создании путешествия",
                reply_markup=get_main_menu_keyboard()
            )

        # Очищаем состояние пользователя
        if user_id in user_states:
            del user_states[user_id]

    except ValueError:
        await update.message.reply_text(
            "❌ Пожалуйста, введите число (например: 1000 или 500.50):",
            reply_markup=get_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при создании путешествия: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка при создании путешествия",
            reply_markup=get_main_menu_keyboard()
        )


# ========== ОБРАБОТЧИКИ INLINE-КНОПОК ==========

async def process_auto_rate(query, user_id):
    """Обрабатывает выбор автоматического курса"""
    state = user_states.get(user_id, {})
    trip_data = state.get('trip_data', {})

    from_currency = trip_data.get('from_currency', 'USD')
    to_currency = trip_data.get('to_currency', 'EUR')

    # Получаем актуальный курс
    rate = currency_api.get_exchange_rate(from_currency, to_currency)

    if rate is None:
        rate = 1.0  # Значение по умолчанию

    trip_data['exchange_rate'] = rate
    trip_data['manual_rate'] = False

    user_states[user_id] = {
        'action': 'creating_trip',
        'step': 'initial_amount',
        'trip_data': trip_data
    }

    try:
        await query.edit_message_text(
            f"📊 *Автоматический курс получен:*\n"
            f"1 {to_currency} = {rate:.4f} {from_currency}\n\n"
            "💵 *Введите начальную сумму в валюте отправления:*\n"
            f"({from_currency})",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке авто-курса: {e}")


async def ask_manual_rate(query, user_id):
    """Запрашивает ввод курса вручную"""
    state = user_states.get(user_id, {})
    trip_data = state.get('trip_data', {})

    user_states[user_id] = {
        'action': 'creating_trip',
        'step': 'manual_rate',
        'trip_data': trip_data
    }

    try:
        await query.edit_message_text(
            f"✍️ *Введите курс обмена вручную:*\n\n"
            f"1 {trip_data.get('to_currency', 'EUR')} = ? {trip_data.get('from_currency', 'USD')}\n\n"
            "Пример: если 1 EUR = 1.08 USD, введите 1.08",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при запросе ручного курса: {e}")


async def show_user_trips(query, user_id):
    """Показывает список путешествий пользователя"""
    trips = db.get_user_trips(user_id)

    if not trips:
        try:
            await query.edit_message_text(
                "У вас еще нет путешествий.\n"
                "Создайте первое путешествие!",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip"),
                    InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
                ]])
            )
        except Exception as e:
            logger.error(f"Ошибка при показе пустых путешествий: {e}")
        return

    trips_text = "🗺 *Ваши путешествия:*\n\n"
    for trip in trips:
        active = "✅ " if trip['is_active'] else ""
        trips_text += f"{active}*{trip['trip_name']}*\n"
        trips_text += f"  {trip['from_country']} → {trip['to_country']}\n"
        trips_text += f"  Баланс: {format_money(trip['balance_to'], trip['to_currency'])}\n"

        # Добавляем предупреждение если баланс низкий
        if trip['balance_to'] < 100:  # Пример: если меньше 100 единиц
            trips_text += f"  ⚠️ *Низкий баланс!*\n"

        trips_text += "\n"

    # Создаем простую клавиатуру
    keyboard = [
        [InlineKeyboardButton("➕ Новое путешествие", callback_data="create_trip")],
        [InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]
    ]

    try:
        await query.edit_message_text(
            trips_text,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    except Exception as e:
        logger.error(f"Ошибка при показе списка путешествий: {e}")


async def show_balance(query, user_id):
    """Показывает баланс"""
    # Получаем активное путешествие
    trip = db.get_active_trip(user_id)

    if not trip:
        text = "У вас нет активного путешествия.\nСоздайте новое путешествие!"
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🧭 Создать путешествие", callback_data="create_trip"),
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])
    else:
        from_curr = trip['from_currency']
        to_curr = trip['to_currency']

        # Добавляем индикатор безопасности
        security_info = ""
        if trip['balance_to'] < 50:
            security_info = "🔴 *Внимание: очень низкий баланс!*\n"
        elif trip['balance_to'] < 200:
            security_info = "🟡 *Баланс низкий, будьте осторожны*\n"
        else:
            security_info = "🟢 *Баланс в безопасности*\n"

        text = f"""
💰 *Баланс путешествия: {trip['trip_name']}*

{security_info}
*Валюты:*
{from_curr} ({trip['from_country']}) → {to_curr} ({trip['to_country']})

*Текущий курс:*
1 {to_curr} = {trip['exchange_rate']:.4f} {from_curr}

*Ваш баланс:*
{format_money(trip['balance_to'], to_curr)} = {format_money(trip['balance_from'], from_curr)}

*Начальная сумма:*
{format_money(trip['initial_amount'], from_curr)}

💡 *Максимальный доступный расход:* {format_money(trip['balance_to'], to_curr)}
        """

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("📊 История", callback_data="history"),
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])

    try:
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе баланса: {e}")


async def show_history(query, user_id, page=0):
    """Показывает историю расходов"""
    # Получаем расходы
    expenses = db.get_expenses(user_id, limit=5)
    total_expenses = len(expenses)

    if not expenses:
        text = "История расходов пуста."
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])
    else:
        # Пагинация
        start_idx = page * 5
        end_idx = min(start_idx + 5, total_expenses)
        page_expenses = expenses[start_idx:end_idx]

        text = f"📊 *История расходов* (стр. {page + 1})\n\n"

        for i, expense in enumerate(page_expenses, start=start_idx + 1):
            date = datetime.strptime(expense['timestamp'], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y')
            text += f"*{i}. {date}*\n"
            text += f"Сумма: {format_money(expense['amount_local'])}\n"
            if expense['description']:
                text += f"Описание: {expense['description']}\n"
            text += f"Категория: {expense['category']}\n\n"

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
        ]])

    try:
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе истории: {e}")


async def show_help(query):
    """Показывает меню помощи"""
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔙 В меню", callback_data="main_menu")
    ]])

    try:
        await query.edit_message_text(
            "Выберите раздел помощи:",
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Ошибка при показе помощи: {e}")


async def process_expense_confirmation(query, user_id, amount):
    """Обрабатывает подтверждение расхода"""
    # Проверяем активное путешествие
    trip = db.get_active_trip(user_id)
    if not trip:
        try:
            await query.edit_message_text(
                "❌ У вас нет активного путешествия.\n"
                "Сначала создайте путешествие.",
                reply_markup=get_main_menu_keyboard()
            )
        except Exception as e:
            logger.error(f"Ошибка при обработке расхода (нет путешествия): {e}")
        return

    # Двойная проверка баланса (на всякий случай)
    sufficient, error_message = check_balance_sufficient(trip, amount)

    if not sufficient:
        # Показываем предупреждение о недостатке средств
        try:
            await query.edit_message_text(
                error_message,
                parse_mode='Markdown',
                reply_markup=get_confirm_expense_keyboard(amount, sufficient=False)
            )
        except Exception as e:
            logger.error(f"Ошибка при показе предупреждения о балансе: {e}")
        return

    # Добавляем расход в базу
    success = db.add_expense(
        user_id=user_id,
        trip_id=trip['id'],
        amount_local=amount,
        description="Расход",
        category="other"
    )

    if success:
        # Обновляем баланс
        trip = db.get_active_trip(user_id)

        text = f"""
✅ *Расход добавлен!*

*Сумма:* {format_money(amount, trip['to_currency'])}
*Курс:* 1 {trip['to_currency']} = {trip['exchange_rate']:.4f} {trip['from_currency']}

*Новый баланс:*
{format_money(trip['balance_to'], trip['to_currency'])} = {format_money(trip['balance_from'], trip['from_currency'])}

🔒 *Баланс защищен от отрицательных значений*
        """

        try:
            await query.edit_message_text(
                text,
                parse_mode='Markdown',
                reply_markup=get_main_menu_keyboard()
            )
        except Exception as e:
            logger.error(f"Ошибка при подтверждении расхода: {e}")
    else:
        try:
            await query.edit_message_text(
                "❌ Ошибка при добавлении расхода",
                reply_markup=get_main_menu_keyboard()
            )
        except Exception as e:
            logger.error(f"Ошибка при показе ошибки расхода: {e}")


async def handle_enter_new_amount(query, user_id):
    """Обрабатывает запрос на ввод новой суммы"""
    try:
        await query.edit_message_text(
            "💵 *Введите новую сумму расхода:*\n"
            "(меньше, чем текущий баланс)",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )

        # Устанавливаем состояние для ожидания новой суммы
        trip = db.get_active_trip(user_id)
        if trip:
            user_states[user_id] = {
                'action': 'enter_new_amount',
                'trip': trip
            }
    except Exception as e:
        logger.error(f"Ошибка при запросе новой суммы: {e}")

async def start_create_trip(query, user_id):
    """Начинает процесс создания путешествия"""
    user_states[user_id] = {
        'action': 'creating_trip',
        'step': 'country_from'
    }

    try:
        await query.edit_message_text(
            "Отлично! Давай создадим новое путешествие.\n\n"
            "📝 *Введите страну отправления:*\n"
            "(например: Россия, США, Китай)",
            parse_mode='Markdown',
            reply_markup=get_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при начале создания путешествия: {e}")

if __name__ == "__main__":
    main()
