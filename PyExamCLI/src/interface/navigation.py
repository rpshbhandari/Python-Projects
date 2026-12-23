from typing import NoReturn
from src.auth.auth_manager import AuthManager
from src.interface.input_handler import InputHandler
from src.exams.exam_manager import ExamManager
from src.storage.database_manager import DatabaseManager
from src.user.user_manager import UserManager
from src.utils.logger import Logger
from src.interface.ui_manager import UIManager


class Navigation:
    def __init__(self) -> None:
        self.logger = Logger()
        self.ui_manager = UIManager()
        self.input_handler: InputHandler = InputHandler(input_source=input)
        self.database_manager: DatabaseManager = DatabaseManager()
        self.user_manager: UserManager = UserManager(
            ui_manager=self.ui_manager,
            database=self.database_manager,
            logger=self.logger,
        )
        self.auth_manager: AuthManager = AuthManager(
            ui_manager=self.ui_manager,
            user_manager=self.user_manager,
            logger=self.logger,
        )
        self.exam_manager: ExamManager = ExamManager(
            ui_manager=self.ui_manager,
            input_handler=self.input_handler,
            user_manager=self.user_manager,
            database_manager=self.database_manager,
            logger=self.logger,
            auth_manager=self.auth_manager,
        )
        self.logger.info("Navigation initialized.")

    def start(self) -> None:
        """Main application flow starting point"""
        while True:
            selection = self.ui_manager.show_main_menu()
            result: dict | None = self.ui_manager.handle_main_menu_selection(selection)
            if not result:
                # Invalid choice, or the passwords did not match. The message is already shown.
                self.ui_manager.pause()
                continue
            if result['login']:
                # Handle login
                if self.process_login(result["username"], result["password"]):
                    self.post_login_flow()
                else:
                    self.ui_manager.pause()
            else:
                # Handle registration
                self.process_registration(result["username"], result["password"])
                self.ui_manager.pause()

            # If we reach here, we're back at the main menu or there was an error

    def process_login(self, username: str, password: str) -> bool:
        """Process login credentials and show appropriate feedback"""
        success = self.auth_manager.login(username, password)
        if success:
            self.ui_manager.show_success_notification("Login successful! Welcome back.")
            return True
        else:
            self.ui_manager.show_error_notification(
                "Login failed. Please check your credentials."
            )
            return False

    def process_registration(self, username: str, password: str) -> bool:
        """Process registration information and show appropriate feedback"""
        success = self.user_manager.register(username, password)
        if success:
            self.ui_manager.show_success_notification(
                "Registration successful! You can now log in."
            )
            return True
        else:
            self.ui_manager.show_error_notification(
                "Registration failed. Please try again."
            )
            return False

    def post_login_flow(self) -> None:
        """Handle navigation after successful login"""
        user = self.auth_manager.get_current_user()
        if not user:
            self.logger.error("No user found after login")
            return

        is_admin = user.role == "admin"

        while True:
            selection = self.ui_manager.show_post_login_menu(is_admin)
            if is_admin:
                match selection:
                    case "1":
                        self.user_management_flow()
                    case "2":
                        self.exam_management_flow()
                    case "3":
                        self.auth_manager.logout()
                        return
                    case "4":
                        self.ui_manager.exit_application()
                        return
                    case _:
                        self.ui_manager.show_error_notification(
                            "Invalid selection. Please try again."
                        )
                        self.ui_manager.pause()
            else:
                match selection:
                    case "1":
                        self.start_exam()
                        self.ui_manager.pause()
                    case "2":
                        self.show_profile()
                    case "3":
                        self.auth_manager.logout()
                        return
                    case "4":
                        self.ui_manager.exit_application()
                        return
                    case _:
                        self.ui_manager.show_error_notification(
                            "Invalid selection. Please try again."
                        )
                        self.ui_manager.pause()

    def exit(self) -> NoReturn:
        """Exit the application gracefully"""
        self.ui_manager.exit_application()

    def user_management_flow(self) -> None:
        """Run the user management menu until the admin goes back"""
        self._menu_flow(
            self.ui_manager.show_user_management_menu,
            self.ui_manager.handle_user_management_selection,
            {
                "register_user": self.register_new_user,
                "deregister_user": self.deregister_user,
                "view_users": self.view_all_users,
                "update_user": self.update_user,
                "view_user_profile": self.view_user_profile,
            },
        )

    def exam_management_flow(self) -> None:
        """Run the exam management menu until the admin goes back"""
        self._menu_flow(
            self.ui_manager.show_exam_management_menu,
            self.ui_manager.handle_exam_management_selection,
            {
                "add_exam": self.add_exam,
                "view_exams": self.view_all_exams,
                "update_exam": self.update_exam,
                "delete_exam": self.delete_exam,
                "view_exam_results": self.view_exam_results,
            },
        )

    def _menu_flow(self, show_menu, handle_selection, actions) -> None:
        while True:
            action = handle_selection(show_menu())
            if action == "admin_menu":
                return
            if action:
                actions[action]()
            self.ui_manager.pause()

    def _ask_exam_id(self) -> int | None:
        """Ask for the ID of an existing exam. Empty input cancels."""
        while True:
            answer = self.input_handler.get_exam_id()
            if not answer:
                return None
            if answer.isdecimal() and self.exam_manager.get_exam(int(answer)):
                return int(answer)
            self.ui_manager.show_error_notification(
                f"Exam with ID {answer} not found. Leave empty to cancel."
            )

    # ----- Exam Management Functions -----

    def add_exam(self) -> None:
        """Handle adding a new exam"""
        user = self.auth_manager.get_current_user()

        if not user or user.role != "admin":
            self.ui_manager.show_error_notification(
                "Only administrators can add exams."
            )
            return

        # Call exam manager's add_exam method and show appropriate feedback
        success = self.exam_manager.add_exam()
        if success:
            self.ui_manager.show_success_notification("Exam added successfully!")
        else:
            self.ui_manager.show_error_notification("Failed to add exam.")

    def view_all_exams(self) -> None:
        """Display all available exams"""
        self.exam_manager.list_exams()

    def update_exam(self) -> None:
        """Handle updating an existing exam"""
        self._not_available()

    def delete_exam(self) -> None:
        """Handle deleting an exam"""
        if not self.exam_manager.list_exams():
            return
        exam_id = self._ask_exam_id()
        if exam_id is not None and self.ui_manager.confirm_action(
            "Delete this exam with its questions and answers?"
        ):
            self.exam_manager.remove_exam(exam_id)

    def view_exam_results(self) -> None:
        """View results of completed exams"""
        self._not_available()

    def _not_available(self) -> None:
        self.ui_manager.show_info_notification("This option is not available yet.")

    def start_exam(self) -> None:
        """Start taking an exam"""
        # Check if user is logged in
        if not self.auth_manager.get_current_user():
            self.ui_manager.show_error_notification(
                "You must be logged in to take an exam."
            )
            return

        # Display available exams
        if not self.exam_manager.list_exams():
            return

        # Get exam selection and start the exam
        exam_id = self._ask_exam_id()
        if exam_id is not None:
            self.exam_manager.take_exam(exam_id)

    # ----- User Management Functions -----

    def register_new_user(self) -> None:
        """Register a new user, as a student or as an admin"""
        result = self.ui_manager.show_register_menu()
        if not result:
            return
        role = "admin" if self.ui_manager.confirm_action("Make this user an admin?") else "student"
        if self.user_manager.register(result["username"], result["password"], role=role):
            self.ui_manager.show_success_notification(f"User registered as {role}.")

    def view_all_users(self) -> None:
        """Display all registered users"""
        for user in self.user_manager.get_all_users():
            self.ui_manager.show_info_notification(f"{user.username} ({user.role})")

    def update_user(self) -> None:
        """Update an existing user's information"""
        self._not_available()

    def deregister_user(self) -> None:
        """Remove a user from the system"""
        username = self.input_handler.get_username()
        if username == self.auth_manager.get_current_user().username:
            self.ui_manager.show_error_notification("You cannot remove yourself.")
        elif not self.user_manager.get_user(username):
            self.ui_manager.show_error_notification(f"User '{username}' not found.")
        elif self.ui_manager.confirm_action("Remove this user?"):
            self.user_manager.delete_user(username)
            self.ui_manager.show_success_notification(f"User '{username}' removed.")

    def view_user_profile(self) -> None:
        """View a specific user's profile"""
        username = self.input_handler.get_username()
        user = self.user_manager.get_user(username)
        if user:
            self.ui_manager.ui.show_profile(user)
        else:
            self.ui_manager.show_error_notification(f"User '{username}' not found.")

    def show_profile(self) -> None:
        """Show the current user's profile"""
        user = self.auth_manager.get_current_user()
        self.ui_manager.show_user_profile(user)
