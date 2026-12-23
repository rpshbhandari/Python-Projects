import unittest
from datetime import date, timedelta

from Books import Book
from Loan import Loan
from Main import Library
from Member import Member


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.library = Library()
        self.books = [Book(f"Book {i}", "Author", str(i), 2000 + i) for i in range(6)]
        self.sam = Member(1, "Sam", "sam@example.com", "1", "2024")
        self.ram = Member(2, "Ram", "ram@example.com", "2", "2025")
        for book in self.books:
            self.library.add_book(book)
        self.library.register_member(self.sam)

    def test_issue_and_return(self):
        book = self.books[0]
        self.assertEqual(self.library.issue_book(book, self.sam), "Book 0 issued to Sam")
        self.assertNotIn("Book 0", [b["Title"] for b in self.library.list_available_books()])
        self.assertEqual(self.library.issue_book(book, self.sam), "Book 0 is already on loan")
        self.assertEqual(self.library.return_book(book, self.sam), "Book 0 returned by Sam")
        self.assertEqual(self.library.return_book(book, self.sam), "Book 0 is not on loan, so it can't be returned")
        self.assertEqual(self.library.list_loans(), [])

    def test_loan_limit(self):
        for book in self.books[:5]:
            self.assertIn("issued", self.library.issue_book(book, self.sam))
        self.assertIn("maximum loan limit", self.library.issue_book(self.books[5], self.sam))

    def test_loan_ids_are_not_reused(self):
        self.library.issue_book(self.books[0], self.sam)
        self.library.issue_book(self.books[1], self.sam)
        self.library.return_book(self.books[0], self.sam)
        self.library.issue_book(self.books[2], self.sam)
        self.assertEqual([loan["Loan ID"] for loan in self.library.list_loans()], [2, 3])

    def test_messages_for_mistakes(self):
        self.assertIn("Ram is not a member", self.library.issue_book(self.books[0], self.ram))
        self.library.issue_book(self.books[0], self.sam)
        self.assertIn("Ram is not a member", self.library.return_book(self.books[0], self.ram))
        self.library.register_member(self.ram)
        self.assertIn("was not borrowed by Ram", self.library.return_book(self.books[0], self.ram))
        self.assertIn("Sam is already", self.library.register_member(self.sam))
        self.assertEqual(self.library.find_book(Book("None", "x", "x", 2000)), "None not found")

    def test_overdue(self):
        loan = Loan(1, self.books[0], self.sam)
        self.assertFalse(loan.is_overdue())
        today = date.today()
        loan.issue_book(today - timedelta(days=8), today - timedelta(days=1))
        self.assertTrue(loan.is_overdue())
        loan.return_book(today - timedelta(days=1))
        self.assertFalse(loan.is_overdue())


if __name__ == "__main__":
    unittest.main()
