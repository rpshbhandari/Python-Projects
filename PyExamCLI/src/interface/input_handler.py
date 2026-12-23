from collections.abc import Callable
from .ui import UI


class InputHandler:
    def __init__(self, input_source: Callable[[str], str]) -> None:
        self.input_source = input_source
        self.ui = UI()

    def get_menu_choice(self) -> str:
        return self.ui.ask_input("Choice")

    def get_username(self) -> str:
        return self.ui.ask_input("Username")

    def get_password(self) -> str:
        return self.ui.ask_password("Password")

    def get_email(self) -> str:
        return self.ui.ask_input("Email")

    def get_exam_title(self) -> str:
        return self.ui.ask_input("Exam Title")

    def get_exam_id(self) -> str:
        return self.ui.ask_input("Exam ID")

    def _ask_positive_number(self, message: str) -> int:
        """Ask until the answer is a whole number above zero."""
        while True:
            answer = self.ui.ask_input(message)
            if answer.isdecimal() and int(answer) > 0:
                return int(answer)
            self.ui.show_error("Please enter a whole number above zero")

    def get_exam_duration(self) -> int:
        return self._ask_positive_number("Exam Duration (minutes)")

    def get_exam_questions_count(self) -> int:
        return self._ask_positive_number("Number of Questions")

    def get_exam_date(self) -> str:
        """Get exam date (defaults to today)."""
        from datetime import datetime

        while True:
            date_input = self.ui.ask_input("Exam Date (YYYY-MM-DD), empty for today")
            if not date_input:
                return datetime.now().strftime("%Y-%m-%d")
            try:
                return datetime.strptime(date_input, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                self.ui.show_error("Please enter a date such as 2026-01-31")
