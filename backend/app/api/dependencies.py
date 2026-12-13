from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.ai.openai_provider import OpenAIProvider
from app.config import settings
from app.db import get_session
from app.repositories.saved_queries import SavedQueryRepository
from app.repositories.support_requests import SupportRequestRepository
from app.services.ai import InterpretationService
from app.services.saved_queries import SavedQueryService
from app.services.support_requests import SupportRequestService


def get_support_service(
    session: Annotated[Session, Depends(get_session)],
) -> SupportRequestService:
    return SupportRequestService(SupportRequestRepository(session))


def get_saved_query_service(
    session: Annotated[Session, Depends(get_session)],
) -> SavedQueryService:
    return SavedQueryService(SavedQueryRepository(session))


def get_interpretation_service(
    session: Annotated[Session, Depends(get_session)],
) -> InterpretationService:
    enabled = (
        settings.ai_provider == "auto"
        and settings.openai_api_key.get_secret_value().strip()
    )
    return InterpretationService(
        SupportRequestRepository(session), OpenAIProvider(settings) if enabled else None
    )
