from uuid import UUID

from app.repositories.saved_queries import SavedQueryRepository
from app.schemas.saved_query import SavedQueryCreate, SavedQueryResponse


class SavedQueryService:
    def __init__(self, repository: SavedQueryRepository):
        self.repository = repository

    def list_all(self) -> list[SavedQueryResponse]:
        return [
            SavedQueryResponse.model_validate(row) for row in self.repository.list_all()
        ]

    def create(self, data: SavedQueryCreate) -> SavedQueryResponse:
        filters = data.filters.model_dump(mode="json", exclude_none=True)
        with self.repository.session.begin():
            row = self.repository.add(data.name, filters)
            return SavedQueryResponse.model_validate(row)

    def delete(self, query_id: UUID) -> bool:
        with self.repository.session.begin():
            return self.repository.delete(query_id)
