class Hour:
    def __init__(self, hours, minutes):
        self.hours = hours
        self.minutes = minutes

    @classmethod
    def from_string(cls, time_string):
        """
        Create an Hour object from a string in the format of 'HH:MM'
        """
        hours, minutes = map(int, time_string.split(':'))
        if hours < 0 or not 0 <= minutes < 60:
            raise ValueError(f"Not a valid HH:MM time: {time_string!r}")
        return cls(hours, minutes)

    @classmethod
    def from_minutes(cls, total_minutes):
        return cls(total_minutes // 60, total_minutes % 60)

    def total_minutes(self):
        return self.hours * 60 + self.minutes

    def __str__(self):
        total = self.total_minutes()
        sign = "-" if total < 0 else ""
        hours, minutes = divmod(abs(total), 60)
        return f"{sign}{hours:02d}:{minutes:02d}"

    def __repr__(self):
        return f"Hour(hours={self.hours}, minutes={self.minutes})"

    def __eq__(self, other):
        if not isinstance(other, Hour):
            return NotImplemented
        return self.total_minutes() == other.total_minutes()

    def __hash__(self):
        return hash(self.total_minutes())

    def __add__(self, other):
        return Hour.from_minutes(self.total_minutes() + other.total_minutes())

    def __sub__(self, other):
        return Hour.from_minutes(self.total_minutes() - other.total_minutes())
