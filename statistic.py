"""Хранение настроек и рекордов игры в SQLite."""

import datetime
import os
import sqlite3


class GameResult:
    """Работа с локальной базой данных результатов."""

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "scores_db.db",
            )

        self.con = sqlite3.connect(db_path)
        self.cur = self.con.cursor()
        self._create_tables()

    def _create_tables(self):
        """Создаёт необходимые таблицы, если их ещё нет."""
        self.cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY,
                hp INTEGER,
                rot_speed INTEGER,
                atk_speed INTEGER,
                spawn_interval REAL,
                difficulty TEXT
            );

            CREATE TABLE IF NOT EXISTS results (
                difficulty TEXT PRIMARY KEY,
                score INTEGER,
                hp INTEGER,
                date TEXT
            );
            """
        )
        self.con.commit()

    # Настройки

    def save_settings(self, hp, rot_speed, atk_speed, spawn_interval, difficulty):
        """Сохраняет единственный набор текущих настроек."""
        self.cur.execute(
            """
            INSERT INTO settings (id, hp, rot_speed, atk_speed, spawn_interval, difficulty)
            VALUES (1, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                hp = excluded.hp,
                rot_speed = excluded.rot_speed,
                atk_speed = excluded.atk_speed,
                spawn_interval = excluded.spawn_interval,
                difficulty = excluded.difficulty
            """,
            (hp, rot_speed, atk_speed, spawn_interval, difficulty),
        )
        self.con.commit()

    def get_settings(self):
        row = self.cur.execute(
            """
            SELECT hp, rot_speed, atk_speed, spawn_interval, difficulty
            FROM settings
            WHERE id = 1
            """
        ).fetchone()

        if row is None:
            return None

        hp, rot_speed, atk_speed, spawn_interval, difficulty = row
        return {
            "hp": hp,
            "rot_speed": rot_speed,
            "atk_speed": atk_speed,
            "spawn_interval": spawn_interval,
            "difficulty": difficulty,
        }

    # Результаты

    def save_result(self, difficulty, score, hp):
        """Обновляет рекорд, только если новый результат лучше."""
        row = self.cur.execute(
            "SELECT score FROM results WHERE difficulty = ?",
            (difficulty,),
        ).fetchone()

        if row is not None and score <= row[0]:
            return

        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        self.cur.execute(
            """
            INSERT INTO results (difficulty, score, hp, date)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(difficulty) DO UPDATE SET
                score = excluded.score,
                hp = excluded.hp,
                date = excluded.date
            """,
            (difficulty, score, hp, now),
        )
        self.con.commit()

    def get_result(self, difficulty):
        """Возвращает запись (difficulty, score, hp, date) или None."""
        return self.cur.execute(
            "SELECT * FROM results WHERE difficulty = ?",
            (difficulty,),
        ).fetchone()

    def get_all_results(self):
        """Возвращает все сохранённые рекорды."""
        return self.cur.execute("SELECT * FROM results").fetchall()

    def disconnect(self):
        """Безопасно закрывает соединение с базой данных."""
        if self.con is not None:
            self.con.close()
            self.con = None
            self.cur = None
