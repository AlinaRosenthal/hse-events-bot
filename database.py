import sqlite3
import json
from typing import List, Tuple, Optional


class Database:
    def __init__(self, path="bot.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT, first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, action TEXT, details TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

        # event_description теперь используется для хранения ПОЛНОГО текста сообщения
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER,
                event_id TEXT,
                event_title TEXT,
                event_date TEXT,
                event_description TEXT,
                wants_reminder INTEGER DEFAULT 0,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, event_id)
            )
        """)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS questionnaires (user_id INTEGER PRIMARY KEY, answers TEXT, status TEXT DEFAULT 'pending', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

        try:
            self.conn.execute("ALTER TABLE favorites ADD COLUMN wants_reminder INTEGER DEFAULT 0")
        except:
            pass
        self.conn.commit()

    def add_favorite(self, user_id: int, event_id: str, title: str, date_time_str: str, full_text: str):
        self.conn.execute(
            "INSERT OR REPLACE INTO favorites (user_id, event_id, event_title, event_date, event_description, wants_reminder) VALUES (?, ?, ?, ?, ?, 0)",
            (user_id, event_id, title, date_time_str, full_text)
        )
        self.conn.commit()

    def get_favorites(self, user_id: int) -> List[Tuple]:
        # Возвращает: 0:id, 1:title, 2:date, 3:description
        return self.conn.execute(
            "SELECT event_id, event_title, event_date, event_description FROM favorites WHERE user_id = ? ORDER BY added_at DESC",
            (user_id,)
        ).fetchall()

    def remove_favorite(self, user_id: int, event_id: str):
        self.conn.execute("DELETE FROM favorites WHERE user_id = ? AND event_id = ?", (user_id, event_id))
        self.conn.commit()

    def is_favorite(self, user_id: int, event_id: str) -> bool:
        res = self.conn.execute("SELECT 1 FROM favorites WHERE user_id = ? AND event_id = ?",
                                (user_id, event_id)).fetchone()
        return res is not None

    def log_user(self, user_id, username, full_name):
        self.conn.execute("INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
                          (user_id, username, full_name))
        self.conn.commit()

    def log_action(self, user_id, action, details=""):
        self.conn.execute("INSERT INTO logs (user_id, action, details) VALUES (?, ?, ?)", (user_id, action, details))
        self.conn.commit()

    def get_all_users(self):
        return self.conn.execute("SELECT user_id, username, full_name FROM users").fetchall()

    def get_action_stats(self):
        return self.conn.execute("SELECT action, COUNT(*) FROM logs GROUP BY action").fetchall()

    def save_questionnaire(self, user_id, answers):
        self.conn.execute("INSERT OR REPLACE INTO questionnaires (user_id, answers, status) VALUES (?, ?, 'pending')",
                          (user_id, json.dumps(answers, ensure_ascii=False)))
        self.conn.commit()

    def get_pending_questionnaires(self):
        query = "SELECT q.user_id, q.answers, q.created_at, u.username, u.full_name FROM questionnaires q LEFT JOIN users u ON q.user_id = u.user_id WHERE q.status = 'pending' ORDER BY q.created_at DESC"
        return self.conn.execute(query).fetchall()

    def mark_questionnaire_answered(self, user_id):
        self.conn.execute("UPDATE questionnaires SET status = 'answered' WHERE user_id = ?", (user_id,))
        self.conn.commit()

    def set_reminder_offset(self, user_id, event_id, offset):
        self.conn.execute("UPDATE favorites SET wants_reminder = ? WHERE user_id = ? AND event_id = ?",
                          (offset, user_id, event_id))
        self.conn.commit()

    def get_pending_reminders(self):
        return self.conn.execute(
            "SELECT user_id, event_id, event_title, event_date, wants_reminder FROM favorites WHERE wants_reminder > 0").fetchall()