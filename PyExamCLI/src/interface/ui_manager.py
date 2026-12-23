import sys
from typing import NoReturn
from src.interface.ui import (
    UI,
    ADMIN_MENU_OPTIONS_USER_MANAGEMENT,
    ADMIN_MENU_OPTIONS_EXAM_MANAGEMENT,
)


class UIManager:
    def __init__(self):
        self.ui: UI = UI()

    # ----- Main Flow Management -----
    def start_application(self):
        """Initialize and start the application UI flow"""
        self.ui.show_welcome_banner()
        self.show_main_menu()

    def exit_application(self):
        """Properly exit the application with farewell message"""
        self.ui.show_exit_message()
        sys.exit(0)

    # ----- Menu Display and Navigation -----
    def show_main_menu(self):
        """Display the main application menu"""
        self.ui.show_main_menu()
        return self.ui.ask_input("Select an option")

    def handle_main_menu_selection(self, selection) -> dict | None:
        """Process user selection from the main menu"""
        if selection == "1":
            return self.show_login_menu()
        elif selection == "2":
            return self.show_register_menu()
        elif selection == "3":
            self.exit_application()
        else:
            self.ui.show_error("Invalid selection. Please try again.")
            return None

    def show_post_login_menu(self, is_admin):
        """Display the appropriate menu based on user role"""
        self.ui.show_post_login_menu(is_admin)
        return self.ui.ask_input("Select an option")

    # ----- User Management -----
    def show_user_management_menu(self):
        """Display the user management menu for admins"""
        self.ui.console.clear()
        self.ui.print_title("User Management", color="blue")

        table = self.ui.create_menu_table(ADMIN_MENU_OPTIONS_USER_MANAGEMENT)
        self.ui.console.print(table)
        self.ui.print_divider()

        return self.ui.ask_input("Select an option")

    def handle_user_management_selection(self, selection):
        """Process selections from the user management menu"""
        options = list(ADMIN_MENU_OPTIONS_USER_MANAGEMENT.keys())
        if selection == options[0]:  # Register New User
            return "register_user"
        elif selection == options[1]:  # Deregister User
            return "deregister_user"
        elif selection == options[2]:  # View All Users
            return "view_users"
        elif selection == options[3]:  # Update User
            return "update_user"
        elif selection == options[4]:  # View User Profile
            return "view_user_profile"
        elif selection == options[5]:  # Back to Main Menu
            return "admin_menu"
        elif selection == options[6]:  # Exit
            self.exit_application()
        else:
            self.ui.show_error("Invalid selection. Please try again.")
            return None

    # ----- Exam Management -----
    def show_exam_management_menu(self):
        """Display the exam management menu for admins"""
        self.ui.console.clear()
        self.ui.print_title("Exam Management", color="blue")

        table = self.ui.create_menu_table(ADMIN_MENU_OPTIONS_EXAM_MANAGEMENT)
        self.ui.console.print(table)
        self.ui.print_divider()

        return self.ui.ask_input("Select an option")

    def handle_exam_management_selection(self, selection):
        """Process selections from the exam management menu"""
        options = list(ADMIN_MENU_OPTIONS_EXAM_MANAGEMENT.keys())
        if selection == options[0]:  # Add Exam
            return "add_exam"
        elif selection == options[1]:  # View All Exams
            return "view_exams"
        elif selection == options[2]:  # Update Exam
            return "update_exam"
        elif selection == options[3]:  # Delete Exam
            return "delete_exam"
        elif selection == options[4]:  # View Exam Results
            return "view_exam_results"
        elif selection == options[5]:  # Back to Main Menu
            return "admin_menu"
        elif selection == options[6]:  # Exit
            self.exit_application()
        else:
            self.ui.show_error("Invalid selection. Please try again.")
            return None

    # ----- Authentication Flows -----
    def show_login_menu(self) -> dict[str, str]:
        """Display login form and collect credentials"""
        self.ui.show_login_menu()
        username = self.ui.ask_input("Username")
        password = self.ui.ask_password("Password")
        return {"username": username, "password": password, "login": True}

    def show_register_menu(self) -> None | dict[str, str]:
        """Display registration form and collect user details"""
        self.ui.show_register_menu()
        username = self.ui.ask_input("Username")
        password = self.ui.ask_password("Password")
        confirm_password = self.ui.ask_password("Confirm Password")

        if password != confirm_password:
            self.ui.show_error("Passwords do not match!")
            return None

        return {"username": username, "password": password, "login": False}

    # ----- User Profile -----
    def show_user_profile(self, user):
        """Display user profile information"""
        self.ui.show_profile(user)
        self.ui.ask_input("Press Enter to continue...")

    # ----- Confirmation Dialogs -----
    def confirm_action(self, message):
        """Display a confirmation dialog and return True if confirmed"""
        response = self.ui.ask_input(f"{message} (y/n)")
        return response.lower() in ["y", "yes"]

    def pause(self):
        """Wait, so that a message can be read before the next menu clears the screen"""
        self.ui.ask_input("Press Enter to continue...")

    # ----- Notifications -----
    def show_success_notification(self, message):
        """Display a success notification and wait for acknowledgment"""
        self.ui.show_success(message)

    def show_error_notification(self, message):
        """Display an error notification and wait for acknowledgment"""
        self.ui.show_error(message)

    def show_info_notification(self, message):
        """Display an informational notification and wait for acknowledgment"""
        self.ui.show_info(message)
