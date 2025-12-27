"""
Модуль для работы с базой данных SQLite
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json


class Database:
    """Класс для работы с базой данных"""

    def __init__(self, db_name: str = "travel_finance.db"):
        self.db_name = db_name
        self.init_database()

    def get_connection(self):
        """Создает и возвращает соединение с базой данных"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row  # Для доступа к колонкам по имени
        return conn

    def init_database(self):
        """Инициализирует таблицы базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица путешествий
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                trip_name TEXT,
                from_country TEXT,
                to_country TEXT,
                from_currency TEXT,
                to_currency TEXT,
                exchange_rate REAL,
                manual_rate BOOLEAN DEFAULT 0,
                initial_amount REAL,
                balance_from REAL,
                balance_to REAL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        # Таблица расходов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id INTEGER,
                user_id INTEGER,
                amount_local REAL,
                amount_home REAL,
                description TEXT,
                category TEXT DEFAULT 'other',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (trip_id) REFERENCES trips (id),
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        conn.commit()
        conn.close()

    def add_user(self, user_id: int, username: str = None,
                 first_name: str = None, last_name: str = None) -> bool:
        """Добавляет нового пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name))

            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            print(f"Ошибка добавления пользователя: {e}")
            return False
        finally:
            conn.close()

    def create_trip(self, user_id: int, trip_name: str, from_country: str,
                    to_country: str, from_currency: str, to_currency: str,
                    exchange_rate: float, initial_amount: float,
                    manual_rate: bool = False) -> Optional[int]:
        """Создает новое путешествие"""
        # Простой расчет баланса через курс
        try:
            exchange_rate = float(exchange_rate)
            initial_amount = float(initial_amount)

            # Если курс показывает 1 to_currency = X from_currency,
            # то баланс в to_currency = initial_amount / exchange_rate
            if exchange_rate > 0:
                balance_to = initial_amount / exchange_rate
            else:
                balance_to = initial_amount  # fallback

            manual_rate = 1 if manual_rate else 0

            conn = self.get_connection()
            cursor = conn.cursor()

            try:
                # Деактивируем все предыдущие путешествия пользователя
                cursor.execute('''
                    UPDATE trips SET is_active = 0 WHERE user_id = ?
                ''', (user_id,))

                # Создаем новое путешествие
                cursor.execute('''
                    INSERT INTO trips (
                        user_id, trip_name, from_country, to_country,
                        from_currency, to_currency, exchange_rate, manual_rate,
                        initial_amount, balance_from, balance_to, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                ''', (
                    user_id, trip_name, from_country, to_country,
                    from_currency, to_currency, exchange_rate, manual_rate,
                    initial_amount, initial_amount, balance_to
                ))

                trip_id = cursor.lastrowid
                conn.commit()
                print(f"✅ Путешествие создано с ID: {trip_id}")
                print(f"   Баланс: {initial_amount} {from_currency} = {balance_to:.2f} {to_currency}")
                return trip_id
            except sqlite3.Error as e:
                print(f"❌ Ошибка создания путешествия: {e}")
                return None
            finally:
                conn.close()
        except Exception as e:
            print(f"❌ Ошибка расчета баланса: {e}")
            return None

    def get_active_trip(self, user_id: int) -> Optional[Dict]:
        """Получает активное путешествие пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM trips 
                WHERE user_id = ? AND is_active = 1
                ORDER BY created_at DESC
                LIMIT 1
            ''', (user_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        finally:
            conn.close()

    def get_user_trips(self, user_id: int) -> List[Dict]:
        """Получает все путешествия пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                SELECT * FROM trips 
                WHERE user_id = ? 
                ORDER BY created_at DESC
            ''', (user_id,))

            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def switch_active_trip(self, user_id: int, trip_id: int) -> bool:
        """Активирует указанное путешествие"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Деактивируем все путешествия пользователя
            cursor.execute('''
                UPDATE trips SET is_active = 0 WHERE user_id = ?
            ''', (user_id,))

            # Активируем выбранное
            cursor.execute('''
                UPDATE trips SET is_active = 1 
                WHERE id = ? AND user_id = ?
            ''', (trip_id, user_id))

            success = cursor.rowcount > 0
            conn.commit()
            return success
        except sqlite3.Error as e:
            print(f"Ошибка переключения путешествия: {e}")
            return False
        finally:
            conn.close()

    def add_expense(self, user_id: int, trip_id: int, amount_local: float,
                    description: str = "", category: str = "other") -> bool:
        """Добавляет расход и обновляет баланс"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем информацию о путешествии
            cursor.execute('''
                SELECT from_currency, to_currency, exchange_rate 
                FROM trips WHERE id = ? AND user_id = ?
            ''', (trip_id, user_id))

            trip = cursor.fetchone()
            if not trip:
                return False

            from_currency = trip['from_currency']
            to_currency = trip['to_currency']
            exchange_rate = trip['exchange_rate']

            # ★★★★★ ПРЕОБРАЗУЕМ В FLOAT ★★★★★
            exchange_rate = float(exchange_rate)
            amount_local = float(amount_local)

            # Рассчитываем сумму в домашней валюте
            amount_home = amount_local / exchange_rate if exchange_rate != 0 else 0

            # Добавляем запись о расходе
            cursor.execute('''
                INSERT INTO expenses 
                (trip_id, user_id, amount_local, amount_home, description, category)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (trip_id, user_id, amount_local, amount_home, description, category))

            # Обновляем баланс путешествия
            cursor.execute('''
                UPDATE trips 
                SET balance_from = balance_from - ?,
                    balance_to = balance_to - ?
                WHERE id = ? AND user_id = ?
            ''', (amount_home, amount_local, trip_id, user_id))

            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Ошибка добавления расхода: {e}")
            return False
        finally:
            conn.close()

    def get_expenses(self, user_id: int, trip_id: int = None,
                     limit: int = 10) -> List[Dict]:
        """Получает расходы пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            if trip_id:
                cursor.execute('''
                    SELECT e.*, t.trip_name 
                    FROM expenses e
                    LEFT JOIN trips t ON e.trip_id = t.id
                    WHERE e.user_id = ? AND e.trip_id = ?
                    ORDER BY e.timestamp DESC
                    LIMIT ?
                ''', (user_id, trip_id, limit))
            else:
                cursor.execute('''
                    SELECT e.*, t.trip_name 
                    FROM expenses e
                    LEFT JOIN trips t ON e.trip_id = t.id
                    WHERE e.user_id = ?
                    ORDER BY e.timestamp DESC
                    LIMIT ?
                ''', (user_id, limit))

            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_exchange_rate(self, trip_id: int, user_id: int,
                             new_rate: float) -> bool:
        """Обновляет курс обмена для путешествия"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем текущий баланс
            cursor.execute('''
                SELECT balance_to FROM trips 
                WHERE id = ? AND user_id = ?
            ''', (trip_id, user_id))

            trip = cursor.fetchone()
            if not trip:
                return False

            balance_to = trip['balance_to']

            # Пересчитываем баланс в домашней валюте
            balance_from = balance_to / new_rate if new_rate != 0 else 0

            # Обновляем курс и балансы
            cursor.execute('''
                UPDATE trips 
                SET exchange_rate = ?,
                    balance_from = ?,
                    manual_rate = 1
                WHERE id = ? AND user_id = ?
            ''', (new_rate, balance_from, trip_id, user_id))

            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Ошибка обновления курса: {e}")
            return False
        finally:
            conn.close()

    def delete_trip(self, user_id: int, trip_id: int) -> bool:
        """Удаляет путешествие"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Удаляем связанные расходы
            cursor.execute('''
                DELETE FROM expenses 
                WHERE trip_id = ? AND user_id = ?
            ''', (trip_id, user_id))

            # Удаляем путешествие
            cursor.execute('''
                DELETE FROM trips 
                WHERE id = ? AND user_id = ?
            ''', (trip_id, user_id))

            success = cursor.rowcount > 0
            conn.commit()
            return success
        except sqlite3.Error as e:
            print(f"Ошибка удаления путешествия: {e}")
            return False
        finally:
            conn.close()


# Глобальный экземпляр базы данных
db = Database()

if __name__ == "__main__":
    # Тестирование базы данных
    print("Тестирование базы данных...")

    # Инициализация
    db.init_database()
    print("База данных инициализирована")

    # Добавление тестового пользователя
    db.add_user(12345, "test_user", "Test", "User")
    print("Тестовый пользователь добавлен")

    # Проверка активного путешествия
    trip = db.get_active_trip(12345)
    print(f"Активное путешествие: {trip}")
