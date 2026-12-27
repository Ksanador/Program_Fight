import datetime
import sqlite3
import os


class GameResult:
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scores_db.db")
        self.con = sqlite3.connect(db_path)
        self.cur = self.con.cursor()

        # Таблица настроек (одна строка, id=1)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY,
                hp INTEGER,
                rot_speed INTEGER,
                atk_speed INTEGER,
                spawn_interval REAL,
                difficulty TEXT
            )
        """)

        # Таблица результатов по сложностям
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS results (
                difficulty TEXT PRIMARY KEY,
                score INTEGER,
                hp INTEGER,
                date TEXT
            )
        """)
        self.con.commit()

    # ---------- НАСТРОЙКИ ----------

    def save_settings(self, hp, rot_speed, atk_speed, spawn_interval, difficulty):
        self.cur.execute("DELETE FROM settings")
        self.cur.execute(
            "INSERT INTO settings VALUES (1, ?, ?, ?, ?, ?)",
            (hp, rot_speed, atk_speed, spawn_interval, difficulty)
        )
        self.con.commit()

    def get_settings(self):
        row = self.cur.execute("SELECT * FROM settings WHERE id = 1").fetchone()
        if row is None:
            return None
        _, hp, rot_speed, atk_speed, spawn_interval, difficulty = row
        return {
            "hp": hp,
            "rot_speed": rot_speed,
            "atk_speed": atk_speed,
            "spawn_interval": spawn_interval,
            "difficulty": difficulty,
        }

    # ---------- РЕЗУЛЬТАТЫ ----------

    def save_result(self, difficulty, score, hp):
        """Сохраняет результат, если он лучше предыдущего для этой сложности."""
        now = datetime.datetime.now().strftime('%d.%m.%Y %H:%M')
        row = self.cur.execute(
            "SELECT score FROM results WHERE difficulty = ?",
            (difficulty,)
        ).fetchone()

        if row is None or score > row[0]:
            self.cur.execute(
                "INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?)",
                (difficulty, score, hp, now)
            )
            self.con.commit()

    def get_result(self, difficulty):
        """Возвращает (difficulty, score, hp, date) или None."""
        return self.cur.execute(
            "SELECT * FROM results WHERE difficulty = ?",
            (difficulty,)
        ).fetchone()

    def get_all_results(self):
        return self.cur.execute("SELECT * FROM results").fetchall()

    def disconnect(self):
        if self.con is not None:
            self.con.close()
            self.con = None