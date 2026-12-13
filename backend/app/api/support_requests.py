from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.api.dependencies import get_support_service
from app.schemas.support_request import (
    ErrorResponse,
    FilterOptions,
    RequestPage,
    SearchQuery,
)
from app.services.support_requests import SupportRequestService

router = APIRouter(
    responses={
        422: {"model": ErrorResponse, "description": "Invalid query parameters"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
        500: {"model": ErrorResponse, "description": "Internal error"},
    }
)
Service = Annotated[SupportRequestService, Depends(get_support_service)]


@router.get("/filter-options")
def filter_options(request: Request, service: Service) -> FilterOptions:
    if request.query_params:
        raise HTTPException(422, "אין לשלוח פרמטרים לקבלת אפשרויות הסינון.")
    return service.options()


@router.get("/support-requests")
def support_requests(
    request: Request, query: Annotated[SearchQuery, Query()], service: Service
) -> RequestPage:
    """Combine active filters with AND. Equal sort values use descending ID."""
    if len(request.query_params.multi_items()) != len(request.query_params):
        raise HTTPException(422, "יש לבחור ערך אחד בלבד לכל פרמטר.")
    return service.search(query)
