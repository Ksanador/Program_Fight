import datetime
import sqlite3
import os


class GameResult:
    def __init__(self, db_path=None):
        # База хранится рядом с проектом, независимо от текущей папки запуска.
        if db_path is None:
            db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scores_db.db")
        self.con = sqlite3.connect(db_path)
        self.cur = self.con.cursor()
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY,
                score INTEGER,
                hp INTEGER,
                date TEXT
            )
        """)
        self.con.commit()

    def save_result(self, score, hp):
        now = datetime.datetime.now()
        time = now.strftime('%d.%m.%Y %H:%M')
        self.cur.execute("DELETE FROM results")
        self.cur.execute(
            "INSERT INTO results VALUES (1, ?, ?, ?)",
            (score, hp, time)
        )
        self.con.commit()

    def get_result(self):
        row = self.cur.execute("SELECT * FROM results").fetchone()
        return row

    def disconnect(self):
        if self.con is not None:
            self.con.close()
            self.con = None