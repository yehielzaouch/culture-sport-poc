from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.ai.base import Clarification, InvalidResponse
from app.api.dependencies import get_interpretation_service
from app.schemas.ai import ParseRequest, ParseResponse
from app.schemas.support_request import ErrorResponse
from app.services.ai import InterpretationService

router = APIRouter(
    prefix="/ai", responses={code: {"model": ErrorResponse} for code in (422, 503, 500)}
)


@router.post("/parse", response_model_exclude_none=True)
def parse(
    data: ParseRequest,
    service: Annotated[InterpretationService, Depends(get_interpretation_service)],
) -> ParseResponse:
    """Interpret one question without executing a results search."""
    try:
        return service.parse(data.question)
    except Clarification as exc:
        raise HTTPException(422, str(exc)) from exc
    except InvalidResponse as exc:
        raise HTTPException(
            503, "לא ניתן לפענח את השאלה כרגע. נסו שוב או השתמשו במסננים."
        ) from exc
