import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional


class Database:
    def __init__(self, path="bot.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        # Обычные команды создания (они не трогают старые данные)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER,
                event_id TEXT,
                event_title TEXT,
                event_date TEXT,
                event_description TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, event_id)
            )
        """)
        self.conn.execute("CREATE TABLE IF NOT EXISTS questionnaires (user_id INTEGER PRIMARY KEY, answers TEXT, status TEXT DEFAULT 'pending', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS wizard_sessions (user_id INTEGER PRIMARY KEY, wizard_id INTEGER, started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

        # === ПОЧИНКА БЕЗ УДАЛЕНИЯ ===
        # Пытаемся добавить колонку wants_reminder.
        # Если она уже есть, sqlite выдаст ошибку, которую мы просто проигнорируем.
        try:
            self.conn.execute("ALTER TABLE favorites ADD COLUMN wants_reminder INTEGER DEFAULT 0")
            self.conn.commit()
            print("🔧 База данных успешно обновлена: добавлена колонка для напоминаний.")
        except sqlite3.OperationalError:
            # Если колонка уже есть, ничего не делаем
            pass

    # ============ Избранное ============
    def add_favorite(self, user_id: int, event_id: str, title: str, date_str: str, time_str: str):
        self.conn.execute(
            """INSERT OR REPLACE INTO favorites 
            (user_id, event_id, event_title, event_date, event_description) 
            VALUES (?, ?, ?, ?, ?)""",
            (user_id, event_id, title, f"{date_str} {time_str}", "")
        )
        self.conn.commit()

    def remove_favorite(self, user_id: int, event_id: str):
        self.conn.execute(
            "DELETE FROM favorites WHERE user_id = ? AND event_id = ?",
            (user_id, event_id)
        )
        self.conn.commit()

    def get_favorites(self, user_id: int) -> List[Tuple]:
        return self.conn.execute(
            """SELECT event_id, event_title, event_date, event_description 
            FROM favorites WHERE user_id = ? ORDER BY added_at DESC""",
            (user_id,)
        ).fetchall()

    def is_favorite(self, user_id: int, event_id: str) -> bool:
        result = self.conn.execute(
            "SELECT 1 FROM favorites WHERE user_id = ? AND event_id = ?",
            (user_id, event_id)
        ).fetchone()
        return result is not None

    # ============ Анкеты ============
    def save_questionnaire(self, user_id: int, answers: dict):
        import json
        self.conn.execute(
            """INSERT OR REPLACE INTO questionnaires (user_id, answers, status) 
            VALUES (?, ?, 'pending')""",
            (user_id, json.dumps(answers, ensure_ascii=False))
        )
        self.conn.commit()

    def get_questionnaire(self, user_id: int) -> Optional[dict]:
        import json
        result = self.conn.execute(
            "SELECT answers FROM questionnaires WHERE user_id = ? AND status = 'pending'",
            (user_id,)
        ).fetchone()
        if result:
            return json.loads(result[0])
        return None

    def mark_questionnaire_answered(self, user_id: int):
        self.conn.execute(
            "UPDATE questionnaires SET status = 'answered' WHERE user_id = ?",
            (user_id,)
        )
        self.conn.commit()

    def get_pending_questionnaires(self) -> List[Tuple]:
        return self.conn.execute(
            "SELECT user_id, answers, created_at FROM questionnaires WHERE status = 'pending'"
        ).fetchall()

    # ============ Сессии визардов ============
    def create_wizard_session(self, user_id: int, wizard_id: int):
        self.conn.execute(
            "INSERT OR REPLACE INTO wizard_sessions (user_id, wizard_id) VALUES (?, ?)",
            (user_id, wizard_id)
        )
        self.conn.commit()

    def get_wizard_for_user(self, user_id: int) -> Optional[int]:
        result = self.conn.execute(
            "SELECT wizard_id FROM wizard_sessions WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        return result[0] if result else None

    def remove_wizard_session(self, user_id: int):
        self.conn.execute(
            "DELETE FROM wizard_sessions WHERE user_id = ?",
            (user_id,)
        )
        self.conn.commit()

    def set_reminder_offset(self, user_id: int, event_id: str, offset: int):
        self.conn.execute(
            "UPDATE favorites SET wants_reminder = ? WHERE user_id = ? AND event_id = ?",
            (offset, user_id, event_id)
        )
        self.conn.commit()

    # Метод для поиска тех, кому пора слать напоминание
    def get_pending_reminders(self):
        return self.conn.execute(
            "SELECT user_id, event_id, event_title, event_date, wants_reminder FROM favorites WHERE wants_reminder > 0"
        ).fetchall()