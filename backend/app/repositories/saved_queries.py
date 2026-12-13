from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import SavedQuery


class SavedQueryRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_all(self) -> Sequence[SavedQuery]:
        statement = select(SavedQuery).order_by(
            SavedQuery.created_at.desc(), SavedQuery.id.desc()
        )
        return self.session.scalars(statement).all()

    def add(self, name: str, filters: dict) -> SavedQuery:
        query = SavedQuery(name=name, filters=filters)
        self.session.add(query)
        self.session.flush()
        return query

    def delete(self, query_id: UUID) -> bool:
        statement = (
            delete(SavedQuery).where(SavedQuery.id == query_id).returning(SavedQuery.id)
        )
        return self.session.scalar(statement) is not None
