from typing import Protocol

from app.schemas.filters import SearchFilters


class SearchParser(Protocol):
    def parse(self, question: str) -> SearchFilters: ...


class Clarification(Exception):
    """Only locally controlled Hebrew messages may be shown to the user."""

    def __init__(self, message: str = "לא זוהו תנאי חיפוש ברורים. נסו לנסח מחדש."):
        super().__init__(message)


class Unavailable(Exception):
    """A technical outage allows one local attempt."""


class InvalidResponse(Exception):
    """Do not reinterpret malformed or incomplete provider output."""


AMBIGUOUS = "יש לבחור ערך אחד בלבד לכל מסנן וללא חלופות."
UNSUPPORTED = "ניתן לחפש רק לפי סוג גוף, תחום, סטטוס ושנת תמיכה, ללא תנאים נוספים."
