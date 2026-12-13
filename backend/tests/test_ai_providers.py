import pytest

from app.ai.base import Clarification
from app.ai.keyword_provider import KeywordProvider


@pytest.mark.parametrize(
    "question,expected",
    [
        ("בקשה שקיבלה אישור", {"status": "approved"}),
        (
            "אגודות שקיבלו אישור",
            {"organization_type": "association", "status": "approved"},
        ),
        (
            "לגופים ללא מטרות רווח בספורט",
            {"organization_type": "nonprofit", "support_domain": "sport"},
        ),
        (
            "בקשות לגוף ללא כוונת רווח לשנת תמיכה 2025",
            {"organization_type": "nonprofit", "support_year": 2025},
        ),
        (
            "בקשות של רשויות מקומיות שעדיין בבדיקה",
            {"organization_type": "local_authority", "status": "under_review"},
        ),
        (
            "אילו בקשות של גופים ללא מטרות רווח אושרו בתחום הספורט לשנת התמיכה 2025?",
            {
                "organization_type": "nonprofit",
                "support_domain": "sport",
                "status": "approved",
                "support_year": 2025,
            },
        ),
        (
            "בקשות שהוגשו על ידי עמותות ואושרו",
            {"organization_type": "nonprofit", "status": "approved"},
        ),
        (
            "בקשות בסטטוס הוגשה לשנת התמיכה 2025",
            {"status": "submitted", "support_year": 2025},
        ),
        (
            "העמותות בתחום המוזאונים",
            {"organization_type": "nonprofit", "support_domain": "museums"},
        ),
        (
            "לעמותות בספורט",
            {"organization_type": "nonprofit", "support_domain": "sport"},
        ),
        (
            "לרשויות המקומיות בבדיקה",
            {"organization_type": "local_authority", "status": "under_review"},
        ),
        ("אגודות שנדחו", {"organization_type": "association", "status": "rejected"}),
        (
            "מוסדות תרבות בתחום הספורט",
            {"organization_type": "cultural_institution", "support_domain": "sport"},
        ),
        ("מוסד תרבות", {"organization_type": "cultural_institution"}),
        ("תחום התמיכה: ספורט", {"support_domain": "sport"}),
        (
            "הצג לי בקשות בתחום התרבות בשנת 2024",
            {"support_domain": "culture", "support_year": 2024},
        ),
        ("ספרייה, ב־2023", {"support_domain": "libraries", "support_year": 2023}),
        ("במוזיאונים ב2025", {"support_domain": "museums", "support_year": 2025}),
        ("הוגשה", {"status": "submitted"}),
        ("בקשות שֶׁאֻשְּׁרוּ בספורט!", {"status": "approved", "support_domain": "sport"}),
        ("בספורט ספורט", {"support_domain": "sport"}),
        (
            "בקשות שנדחו לרשויות מקומיות",
            {"status": "rejected", "organization_type": "local_authority"},
        ),
    ],
)
def test_terms(question, expected):
    assert KeywordProvider().parse(question).model_dump(exclude_none=True) == expected


@pytest.mark.parametrize(
    "question",
    [
        "ספורט או תרבות",
        "עמותות ואגודות",
        "שאושרו ונדחו",
        "ספורט שלא אושרו",
        "בספורט מעל מיליון שקל",
        "ספורט בירושלים",
        "ספורט מתחת ל-2025",
        "בין 2023 ל-2025",
        "2023–2025",
        "בקשות שהוגשו בתאריך 01/01/2025",
        "בקשות מהשנה שעברה",
        "שלום",
        "abcxyz",
        "כל הבקשות",
        "ספורטאי",
        "אגודות שלא קיבלו אישור",
        "עמותות בספורת",
        "ספורט בסטטוס",
        "בקשות שהוגשו על ידי",
        "ספורט 2025.00",
        "ספורט 2,025",
        "ספורט שאינן מאושרות",
        "ספורט; SELECT 1",
        "ספורט 2024 2025",
        "ספורט ללא עמותות",
        "בקשות לא מאושרות",
    ],
)
def test_reject_partial(question):
    with pytest.raises(Clarification):
        KeywordProvider().parse(question)
