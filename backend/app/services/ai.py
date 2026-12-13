from app.ai.base import Clarification, InvalidResponse, SearchParser, Unavailable
from app.ai.keyword_provider import KeywordProvider, explicit_filters
from app.repositories.support_requests import SupportRequestRepository
from app.schemas.ai import ParseResponse


class InterpretationService:
    def __init__(
        self, repository: SupportRequestRepository, remote: SearchParser | None
    ):
        self.repository = repository
        self.remote = remote

    def parse(self, question: str) -> ParseResponse:
        warnings = []
        provider = "keyword"
        if self.remote:
            explicit, complete = explicit_filters(question)
            try:
                filters = self.remote.parse(question)
                actual = filters.model_dump(exclude_none=True)
                if (
                    not explicit.items() <= actual.items()
                    or (complete and actual != explicit)
                    or filters.support_year != explicit.get("support_year")
                ):
                    raise Clarification(
                        "המסננים שזוהו אינם תואמים לשאלה. נסו לנסח מחדש."
                    )
                provider = "openai"
            except Unavailable:
                warnings.append(
                    "שירות OpenAI אינו זמין כרגע. החיפוש בוצע באמצעות פענוח מקומי."
                )
        if provider == "keyword":
            try:
                filters = KeywordProvider().parse(question)
            except Clarification as exc:
                if warnings:
                    raise Clarification(
                        f"שירות OpenAI אינו זמין והפענוח המקומי מוגבל. {exc}"
                    ) from exc
                raise
        if not filters.model_dump(exclude_none=True):
            raise InvalidResponse()
        if (
            filters.support_year is not None
            and filters.support_year not in self.repository.years()
        ):
            raise Clarification("שנת התמיכה אינה זמינה. בחרו שנה מרשימת השנים.")
        return ParseResponse(filters=filters, provider=provider, warnings=warnings)
