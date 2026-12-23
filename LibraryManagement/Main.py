from Books import Book
from Loan import Loan
from Member import Member
from datetime import date, timedelta

class Library:
    def __init__(self):
        self.books = []
        self.members = []
        self.loans = []
        self.default_return_date = 7
        self.max_loans = 5
        self.next_loan_id = 1
        
    
    def add_book(self, book) -> str:
        if not isinstance(book, Book):
            return f"Should be instance of class: {Book.__name__}"
        if book in self.books:
            return f"{book.title} is already in the library!"
        self.books.append(book)
        return f"{book.title} is added to the library!"
        
    def remove_book(self, book) -> str:
        if not isinstance(book, Book):
            return f"Should be instance of class: {Book.__name__}"
        if not book in self.books:
            return f"{book.title} is not in the library to remove!"
        self.books.remove(book)
        return f"{book.title} is removed from the library!"

    def find_book(self, book):
        if not isinstance(book, Book):
            return f"Should be instance of class: {Book.__name__}"
        for i in self.books:
            if book.title == i.title:
                return f"{book.title} found"
        return f"{book.title} not found"
        
    def register_member(self, member):
        if not isinstance(member, Member):
            return f"Should be instance of class: {Member.__name__}"
        if member in self.members:
            return f"{member.name} is already in the library!"
        self.members.append(member)
        return f"{member.name} is added to the library!"
    
    def remove_member(self, member) -> str:
        if not isinstance(member, Member):
            return f"Should be instance of class: {Member.__name__}"
        if not member in self.members:
            return f"{member.name} is not in the library to remove!"
        self.members.remove(member)
        return f"{member.name} is removed from the library!"
    
    def issue_book(self, book, member):
        if not isinstance(book, Book):
            return f"Should be instance of class: {Book.__name__}"
        if not book in self.books:
            return f"{book.title} is not in the library!"
        
        if not isinstance(member, Member):
            return f"Should be instance of class: {Member.__name__}"
        if not member in self.members:
            return f"{member.name} is not a member of the library!"
        
        if not book.status:
            return f"{book.title} is already on loan"
        
         # Check if the member has reached the maximum loan limit
        if len([loan for loan in self.loans if loan.member == member]) >= self.max_loans:
            return f"{member.name} has reached the maximum loan limit"
        
        book.set_status(False)
        loan = Loan(self.next_loan_id, book, member)
        self.next_loan_id += 1
        loan.issue_book(issue_date = date.today(),due_date=date.today() + timedelta(days=self.default_return_date))
        self.loans.append(loan)
        return f"{loan.book.title} issued to {loan.member.name}"
    
    
    def return_book(self, book, member):
        if not isinstance(book, Book):
            return f"Should be instance of class: {Book.__name__}"
        if not book in self.books:
            return f"{book.title} is not in the library!"
        
        if not isinstance(member, Member):
            return f"Should be instance of class: {Member.__name__}"
        if not member in self.members:
            return f"{member.name} is not a member of the library!"
        if book.status:
            return f"{book.title} is not on loan, so it can't be returned"
        
        # Find the corresponding loan and return the book
        for loan in self.loans:
            if loan.book == book and loan.member == member:
                book.set_status(True)
                loan.return_book(return_date=date.today())
                self.loans.remove(loan)
                return f"{book.title} returned by {member.name}"
        return f"The book {book.title} was not borrowed by {member.name}"
    
    
    def list_available_books(self):
        return [i.get_details() for i in self.books if i.status]
    
    def list_members(self):
        return [i.get_details() for i in self.members]
    
    def list_loans(self):
        return [
            loan.get_details()
            for loan in self.loans
        ]


if __name__ == "__main__":
    Books1 = Book('Muna Madan', 'Laxmi Prasad Devkota', 'ISBN-1', 1936)
    Books2 = Book('Palpasa Cafe', 'Narayan Wagle', 'ISBN-2', '2005')
    Member1 = Member(1, 'Sam', 'sam@example.com', '9800000001', '2024')
    Member2 = Member(2, 'Ram', 'ram@example.com', '9800000002', '2025')


    Lib = Library()

    Lib.add_book(Books1)
    Lib.add_book(Books2)
    Lib.register_member(Member1)
    Lib.register_member(Member2)
    Lib.issue_book(Books1, Member1)
    Lib.issue_book(Books2, Member2)
    Lib.return_book(Books1, Member1)
    print(Lib.list_available_books())
    print(Lib.list_members())
    print(Lib.list_loans())
