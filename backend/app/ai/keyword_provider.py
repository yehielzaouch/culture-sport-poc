import re
import unicodedata

from app.ai.base import AMBIGUOUS, UNSUPPORTED, Clarification
from app.enums import OrganizationType as Org
from app.enums import RequestStatus as Status
from app.enums import SupportDomain as Domain
from app.schemas.filters import SearchFilters

# Match whole tokens only. Prefixes are attached to known forms, never stripped blindly.
ALIASES = {
    Org.NONPROFIT: ("עמותה", "עמותות"),
    Org.ASSOCIATION: ("אגודה", "אגודות"),
    Org.LOCAL_AUTHORITY: (
        "רשות מקומית",
        "רשויות מקומיות",
        "רשות המקומית",
        "רשויות המקומיות",
    ),
    Org.CULTURAL_INSTITUTION: (
        "מוסד תרבות",
        "מוסדות תרבות",
        "מוסד התרבות",
        "מוסדות התרבות",
    ),
    Domain.SPORT: ("ספורט",),
    Domain.CULTURE: ("תרבות",),
    Domain.MUSEUMS: ("מוזיאון", "מוזיאונים", "מוזאון", "מוזאונים"),
    Domain.LIBRARIES: ("ספרייה", "ספריה", "ספריות"),
    Status.APPROVED: (
        "אושרה",
        "אושרו",
        "מאושרת",
        "מאושרות",
        "קיבלו אישור",
        "קיבלה אישור",
    ),
    Status.REJECTED: ("נדחתה", "נדחו", "דחויה", "דחויות"),
    Status.SUBMITTED: ("הוגשה", "הוגשו"),
    Status.UNDER_REVIEW: (
        "בבדיקה",
        "בתהליך בדיקה",
        "נמצאות בבדיקה",
        "נמצאת בבדיקה",
        "עדיין בבדיקה",
    ),
}
FIELDS = {Org: "organization_type", Domain: "support_domain", Status: "status"}
TERMS = {
    prefix + alias: value
    for value, aliases in ALIASES.items()
    for alias in aliases
    for prefix in (
        ("", "ש", "ה", "ו", "וש")
        if isinstance(value, Status)
        else ("", "ב", "ל", "ה", "ו", "וה", "וב", "ול")
    )
}
NEUTRAL = {
    "אילו",
    "איזה",
    "הצג",
    "הציגו",
    "תראה",
    "תראי",
    "הראה",
    "חפש",
    "מצא",
    "לי",
    "את",
    "כל",
    "בקשות",
    "הבקשות",
    "בקשה",
    "הבקשה",
    "תמיכה",
    "התמיכה",
    "לתמיכה",
    "של",
    "עבור",
    "בבקשה",
    "עם",
    "ו",
    "בלבד",
}
FIELD_HINTS = {
    "בתחום": Domain,
    "תחום": Domain,
    "בתחומי": Domain,
    "בסטטוס": Status,
    "סטטוס": Status,
    "מטעם": Org,
}
NEGATIONS = {"לא", "שלא", "ולא", "ללא", "מלבד", "חוץ", "בלי"}
NEGATIVE_FORMS = {"שאינן", "שאינם", "אינן", "אינם", "אינה", "שאינה"}
SUBMISSION_DATES = {"בתאריך", "מתאריך", "תאריך", "הגשה", "ההגשה"}
UNSUPPORTED_TERMS = {"בעיר", "בין", "התעלם", "ignore", "לפני", "אחרי", "מאז"}


def tokenize(question: str) -> list[str]:
    text = "".join(
        c
        for c in unicodedata.normalize("NFC", question).replace("אֻש", "אוש")
        if not ("\u0591" <= c <= "\u05c7" and unicodedata.category(c) == "Mn")
    )
    text = re.sub(r"[\u200e\u200f\u202a-\u202e]", "", text)
    text = " ".join(text.casefold().split())
    if re.search(r"\d[.,/־–—-]\d|[<>₪]|\bש[״\"]ח\b", text):
        raise Clarification(UNSUPPORTED)
    if (
        re.search(r"\bש?הוגש[וה]\b", text)
        and re.search(r"\d{4}", text)
        and not re.search(r"\b[לב]?שנת ה?תמיכה \d{4}\b", text)
    ):
        raise Clarification("ניתן לסנן לפי שנת התמיכה בלבד, ללא תאריך ההגשה.")
    if re.search(r"\b[בלמ]?(?:ירושלים|חיפה|תל אביב|באר שבע)\b", text):
        raise Clarification("לא ניתן לסנן לפי עיר. הסירו את שם העיר ונסו שוב.")
    text = re.sub(r"(?<!\w)(?:ב|ל)\s*[-־–—]?\s*(?=[0-9]{4}\b)", "", text)
    text = re.sub(r"\b[לב]?שנת(?: ה?תמיכה)? (?=[0-9]{4}\b)", "", text)
    text = re.sub(r"\b(ב?תחום) התמיכה\b", r"\1", text)
    text = re.sub(r"\bש?הוגש[וה] על ידי\b", "מטעם", text)
    # Here "without" is part of the applicant type, not a filter exclusion.
    text = re.sub(r"\b[בלה]?(?:גוף|גופים) ללא (?:מטרות|כוונת) רווח\b", "עמותות", text)
    return re.sub(r'[?!.,:״"׳()]', " ", text).split()


def check_constraints(words: list[str]) -> None:
    """Reject explicit unsupported operators even if a model omits them."""
    terms = set(words)
    if "או" in terms or (words and words[-1] in {*FIELD_HINTS, "ו", "עם"}):
        raise Clarification(AMBIGUOUS)
    if terms & {"מעל", "מתחת", "סכום", "בסכום", "שקל", "שקלים"}:
        raise Clarification("לא ניתן לסנן לפי סכום. הסירו את תנאי הסכום ונסו שוב.")
    if terms & (NEGATIONS | NEGATIVE_FORMS):
        raise Clarification("לא ניתן לסנן לפי שלילה. בחרו ערך אחד רצוי.")
    if terms & (SUBMISSION_DATES | UNSUPPORTED_TERMS):
        raise Clarification(UNSUPPORTED)


def explicit_filters(question: str) -> tuple[dict, bool]:
    """Extract unambiguous terms and report whether the entire input is covered."""
    words = tokenize(question)
    check_constraints(words)
    filters = {}
    complete = True
    i = 0
    while i < len(words):
        word = words[i]
        expected = FIELD_HINTS.get(words[i - 1]) if i else None
        pair = " ".join(words[i : i + 2])
        i += 1
        if pair in TERMS and pair != word:
            value = TERMS[pair]
            i += 1
        elif word in TERMS:
            value = TERMS[word]
        elif re.fullmatch(r"[1-9][0-9]{3}", word):
            value = int(word)
        elif any(c.isdigit() for c in word):
            raise Clarification(UNSUPPORTED)
        else:
            if expected or (word not in NEUTRAL and word not in FIELD_HINTS):
                complete = False
            continue
        if expected and not isinstance(value, expected):
            raise Clarification("יש לבדוק שהערך מתאים למסנן המבוקש.")
        field = "support_year" if isinstance(value, int) else FIELDS[type(value)]
        if field in filters and filters[field] != value:
            raise Clarification(AMBIGUOUS)
        filters[field] = value
    return filters, complete


class KeywordProvider:
    def parse(self, question: str) -> SearchFilters:
        filters, complete = explicit_filters(question)
        if not complete:
            raise Clarification(UNSUPPORTED)
        if not filters:
            raise Clarification()
        return SearchFilters.model_validate(filters)
