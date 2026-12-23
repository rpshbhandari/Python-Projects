from getpass import getpass

from src.interface.navigation import Navigation
from src.utils.database_setup import setup_database


def ask_admin_password() -> str:
    """Ask for the first admin's password, so that no install has a well-known one."""
    print("First start: choose a password for the 'admin' user.")
    while True:
        password = getpass("Admin password: ")
        if len(password) < 8:
            print("Use at least 8 characters.")
        elif password != getpass("Repeat the password: "):
            print("Passwords do not match.")
        else:
            return password


def main():
    try:
        # Set up the database if needed
        setup_database(ask_admin_password)

        # Initialize the Navigation class
        navigation = Navigation()
        navigation.start()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
