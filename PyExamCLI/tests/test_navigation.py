import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.auth.passwords import hash_password, verify_password
from src.interface.navigation import Navigation
from src.interface.ui import UI
from src.storage.database_manager import DatabaseManager
from src.utils.database_setup import setup_database


class AppTest(unittest.TestCase):
    """Runs the whole app on a temporary database, with typed answers replaced by a list."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = os.path.join(folder.name, "data", "test.db")
        self.shown = []

        def show(ui, message):
            self.shown.append(message)

        settings = {"db_name": "test.db", "path": self.db_path}
        for patcher in (
            patch.object(DatabaseManager, "retrieve_database_settings", side_effect=settings.get),
            patch("src.interface.navigation.Logger"),
            patch.object(UI, "show_error", show),
            patch.object(UI, "show_info", show),
            patch.object(UI, "show_success", show),
            patch("rich.console.Console.print"),
            patch("rich.console.Console.clear"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        setup_database(lambda: "admin-pass")

    def run_app(self, *answers):
        """Answer the prompts in order. "3" at the main menu exits the app."""
        answers = iter(answers)
        with patch("rich.prompt.Prompt.ask", side_effect=lambda *a, **k: next(answers)), \
                self.assertRaises(SystemExit):
            Navigation().start()
        self.assertEqual(list(answers), [])

    def query(self, sql):
        connection = sqlite3.connect(self.db_path)
        try:
            return connection.execute(sql).fetchall()
        finally:
            connection.close()

    # Building blocks. "" is Enter at a "Press Enter to continue" prompt.
    LOGIN_ADMIN = ("1", "admin", "admin-pass")
    REGISTER = ("2", "sita", "secret", "secret", "")
    LOGIN = ("1", "sita", "secret")
    ADD_EXAM = (
        "2", "1", "Maths", "2026-01-31", "30", "2",
        "2+2?", "3", "4", "5", "6", "2",
        "3+3?", "6", "7", "8", "9", "1",
        "", "6",
    )

    def test_setup_asks_for_the_admin_password_once(self):
        setup_database(lambda: self.fail("asked again"))
        self.assertEqual(self.query("SELECT username, role FROM users"), [("admin", "admin")])

    def test_register_login_and_logout(self):
        self.run_app(*self.REGISTER, *self.LOGIN, "3", "3")
        self.assertIn("Login successful! Welcome back.", self.shown)
        self.assertIn("You have logged out.", self.shown)
        self.assertNotIn("secret", str(self.query("SELECT * FROM users")))

    def test_mistakes_return_to_the_menu(self):
        self.run_app(
            "9", "",                                # no such option
            "2", "ram", "one", "two", "",           # passwords differ
            "2", "", "one", "one", "",              # no username
            "2", "admin", "one", "one", "",         # name taken
            "1", "admin", "wrong", "",              # wrong password
            "1", "nobody", "x", "",                 # no such user
            "3",
        )
        self.assertIn("User already exists!", self.shown)
        self.assertEqual(len(self.query("SELECT * FROM users")), 1)

    def test_add_and_take_an_exam(self):
        self.run_app(
            *self.REGISTER,
            *self.LOGIN_ADMIN, *self.ADD_EXAM, "3",
            *self.LOGIN, "1", "7", "1", "2", "4", "", "3",  # exam 7 does not exist; right, then wrong
            "3",
        )
        self.assertIn("Score: 50.0%", self.shown)
        self.assertEqual(
            self.query("SELECT user_id, user_answer, is_correct FROM answers ORDER BY answer_id"),
            [("sita", 1, 1), ("sita", 3, 0)],
        )

    def test_no_exams_yet(self):
        self.run_app(*self.REGISTER, *self.LOGIN, "1", "", "3", "3")
        self.assertIn("No exams available.", self.shown)

    def test_delete_exam(self):
        self.run_app(
            *self.LOGIN_ADMIN, *self.ADD_EXAM,
            "2", "4", "1", "n", "", "6",
            "2", "4", "1", "y", "", "6",
            "3", "3",
        )
        for table in ("exams", "questions", "answers"):
            self.assertEqual(self.query(f"SELECT * FROM {table}"), [])

    def test_admin_manages_users(self):
        self.run_app(
            *self.LOGIN_ADMIN, "1",
            "1", "[/ram]", "pw", "pw", "y", "",     # brackets must not break the screen
            "3", "",
            "5", "[/ram]", "",
            "2", "admin", "",                       # not yourself
            "2", "[/ram]", "y", "",
            "4", "",
            "6", "3", "3",
        )
        self.assertIn("[/ram] (admin)", self.shown)
        self.assertIn("You cannot remove yourself.", self.shown)
        self.assertEqual(self.query("SELECT username FROM users"), [("admin",)])

    def test_old_hash_is_accepted_and_replaced(self):
        old = hashlib.sha256(b"secret").hexdigest()
        connection = sqlite3.connect(self.db_path)
        connection.execute("INSERT INTO users VALUES ('sita', ?, 'student')", (old,))
        connection.commit()
        connection.close()
        self.run_app(*self.LOGIN, "3", *self.LOGIN, "3", "3")
        stored = self.query("SELECT password FROM users WHERE username = 'sita'")[0][0]
        self.assertTrue(stored.startswith("scrypt$"))


class PasswordTest(unittest.TestCase):
    def test_hash(self):
        stored = hash_password("secret")
        self.assertNotEqual(stored, hash_password("secret"))
        self.assertTrue(verify_password("secret", stored))
        self.assertFalse(verify_password("wrong", stored))


if __name__ == "__main__":
    unittest.main()
