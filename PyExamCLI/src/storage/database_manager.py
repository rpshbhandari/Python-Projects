import json
import os
from .sqllite_database import SQLiteDatabase

# Paths are relative to the project folder, so the app can be started from anywhere
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "config", "database.json")


class DatabaseManager:
    def __init__(self):
        self.database_name = self.retrieve_database_settings("db_name")
        self.database_path = os.path.join(ROOT, self.retrieve_database_settings("path"))
        self.db = SQLiteDatabase(self.database_name, self.database_path)

    def __enter__(self):
        self.db.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is None:
            self.db.commit()
        else:
            self.db.rollback()
        self.db.close()

    def execute(self, query: str, params: tuple = ()):
        self.db.execute(query, params)

    def fetchall(self):
        return self.db.fetchall()

    def fetchone(self):
        return self.db.fetchone()

    @staticmethod
    def retrieve_database_settings(key: str, file_path: str = PATH) -> str:
        with open(file_path, "r") as file:
            data = json.load(file)
            data = data["DATABASE"][key]
        return data
