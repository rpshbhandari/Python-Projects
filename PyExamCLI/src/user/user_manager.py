from src.auth.passwords import hash_password
from src.user.user import User
from src.storage.database_manager import DatabaseManager
from src.interface.ui_manager import UIManager
from src.utils.logger import Logger
import sqlite3


class UserManager:
    def __init__(
        self, ui_manager: UIManager, database: DatabaseManager, logger: Logger
    ) -> None:
        self.database: DatabaseManager = database
        self.ui_manager: UIManager = ui_manager
        self._logger: Logger = logger

    def create_user(self, username: str, password: str, role: str) -> User:
        """Saves a new user. Takes the plain password and stores only its hash."""
        user = User(username, hash_password(password), role)
        try:
            with self.database as db:
                db.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    (user.username, user._password_hash, user.role),
                )
            return user
        except sqlite3.IntegrityError:
            raise ValueError("User already exists")

    def get_user(self, username) -> User | None:
        """Fetches a user from the database by username."""
        with self.database as db:
            db.execute(
                "SELECT username, password, role FROM users WHERE username = ?",
                (username,),
            )
            row = db.fetchone()
        if row:
            return User(row[0], row[1], row[2])
        return None

    def register(self, username: str, password: str, role: str = "student") -> bool:
        if not username.strip() or not password:
            self.ui_manager.show_error_notification("Username and password cannot be empty!")
            return False
        try:
            self.create_user(username, password, role)
        except ValueError as e:
            self.ui_manager.show_error_notification(f"{e}!")
            return False
        return True

    def get_all_users(self) -> list[User]:
        """Fetches every user, sorted by username."""
        with self.database as db:
            db.execute("SELECT username, password, role FROM users ORDER BY username")
            rows = db.fetchall()
        return [User(row[0], row[1], row[2]) for row in rows]

    def update_user(self, username, password=None, role=None) -> bool:
        """Updates user information."""
        with self.database as db:
            if password:
                db.execute(
                    "UPDATE users SET password = ? WHERE username = ?",
                    (hash_password(password), username),
                )
            if role:
                db.execute(
                    "UPDATE users SET role = ? WHERE username = ?",
                    (role, username),
                )
        return True

    def delete_user(self, username) -> bool:
        """Deletes a user from the database."""
        with self.database as db:
            db.execute(
                "DELETE FROM users WHERE username = ?",
                (username,),
            )
        return True
