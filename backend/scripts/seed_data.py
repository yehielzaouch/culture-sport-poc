"""Generate fictional Hebrew requests with stable references and amounts."""

from datetime import date, timedelta
from decimal import Decimal
from random import Random

from app.enums import OrganizationType, RequestStatus, SupportDomain

PLACES = (
    "גבעת שקד",
    "נחל אור",
    "מצפה גלים",
    "שדות טל",
    "עמק תמר",
    "נווה אלון",
    "רמת ארז",
    "גני כרמל",
    "תל אביבים",
    "באר רימון",
    "קריית סביון",
    "מעלה ספיר",
    "חוף הדר",
    "נאות ברוש",
    "שערי אופק",
    "כרמי שחר",
    "פסגת רקפת",
    "גבעת דקל",
    "עין שלהבת",
    "שבילי הגליל",
)

# Each domain lists one name pattern per applicant type.
NAMES = {
    SupportDomain.CULTURE: (
        "עמותת צלילי {}",
        "עיריית {}",
        "אגודת אמני {}",
        "תיאטרון {}",
    ),
    SupportDomain.SPORT: (
        "עמותת ספורט לנוער {}",
        "מועצה מקומית {}",
        "אגודת שחייני {}",
        "מרכז תרבות וספורט {}",
    ),
    SupportDomain.MUSEUMS: (
        "עמותת ידידי מוזיאון {}",
        "מועצה אזורית {}",
        "אגודת מורשת {}",
        "מוזיאון {} לאמנות",
    ),
    SupportDomain.LIBRARIES: (
        "עמותת קוראים יחד {}",
        "עיריית {}",
        "אגודת אוהבי הספר {}",
        "הספרייה המרכזית של {}",
    ),
}


def generate_requests() -> list[dict]:
    rows = []
    for year in (2023, 2024, 2025):
        rng = Random(year)
        for number in range(1, 101):
            kind = rng.choice(list(OrganizationType))
            domain = rng.choice(list(SupportDomain))
            status = rng.choice(list(RequestStatus))
            if year == 2025 and number <= 5:
                kind = OrganizationType.NONPROFIT
                domain = SupportDomain.SPORT
                status = RequestStatus.APPROVED

            place = PLACES[(number - 1) % len(PLACES)]
            name = NAMES[domain][list(OrganizationType).index(kind)].format(place)
            requested = Decimal(rng.randint(40, 1800) * 500)
            approved = None
            if status == RequestStatus.APPROVED:
                approved = requested * rng.randint(40, 100) / 100

            rows.append(
                {
                    "request_number": f"SUP-{year}-{number:03}",
                    "organization_name": name,
                    "organization_type": kind,
                    "support_domain": domain,
                    "status": status,
                    "support_year": year,
                    "requested_amount": requested,
                    "approved_amount": approved,
                    "submitted_at": date(year, 1, 1)
                    + timedelta(days=rng.randint(-60, 300)),
                }
            )
    return rows
