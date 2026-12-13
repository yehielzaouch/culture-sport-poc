from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from app.api.dependencies import get_saved_query_service
from app.schemas.saved_query import SavedQueryCreate, SavedQueryResponse
from app.schemas.support_request import ErrorResponse
from app.services.saved_queries import SavedQueryService

router = APIRouter(
    prefix="/saved-queries",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid input"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
        500: {"model": ErrorResponse, "description": "Internal error"},
    },
)
Service = Annotated[SavedQueryService, Depends(get_saved_query_service)]


@router.get("", response_model_exclude_none=True)
def list_saved_queries(service: Service) -> list[SavedQueryResponse]:
    """List shared searches, newest first. Replay filters via GET /support-requests."""
    return service.list_all()


@router.post("", status_code=201, response_model_exclude_none=True)
def create_saved_query(data: SavedQueryCreate, service: Service) -> SavedQueryResponse:
    return service.create(data)


@router.delete("/{id}", status_code=204, responses={404: {"model": ErrorResponse}})
def delete_saved_query(
    query_id: Annotated[UUID, Path(alias="id")], service: Service
) -> Response:
    if not service.delete(query_id):
        raise HTTPException(404, "החיפוש השמור לא נמצא.")
    return Response(status_code=204)
