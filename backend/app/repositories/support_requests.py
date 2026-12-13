from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import SupportRequest
from app.schemas.support_request import SearchQuery, SortField

SORT_COLUMNS = {
    SortField.SUBMITTED_AT: SupportRequest.submitted_at,
    SortField.SUPPORT_YEAR: SupportRequest.support_year,
    SortField.REQUEST_NUMBER: SupportRequest.request_number,
    SortField.REQUESTED_AMOUNT: SupportRequest.requested_amount,
}


class SupportRequestRepository:
    def __init__(self, session: Session):
        self.session = session

    def years(self) -> list[int]:
        year = SupportRequest.support_year
        return list(self.session.scalars(select(year).distinct().order_by(year.desc())))

    def search(self, query: SearchQuery) -> tuple[Sequence[SupportRequest], int]:
        filters = {
            SupportRequest.organization_type: query.organization_type,
            SupportRequest.support_domain: query.support_domain,
            SupportRequest.status: query.status,
            SupportRequest.support_year: query.support_year,
        }
        predicates = [
            column == value for column, value in filters.items() if value is not None
        ]
        count = select(func.count()).select_from(SupportRequest).where(*predicates)
        total = self.session.execute(count).scalar_one()
        offset = (query.page - 1) * query.page_size
        if offset >= total:
            return [], total

        column = SORT_COLUMNS[query.sort_by]
        order = column.asc() if query.sort_order == "asc" else column.desc()
        statement = (
            select(SupportRequest)
            .where(*predicates)
            .order_by(order, SupportRequest.id.desc())
            .offset(offset)
            .limit(query.page_size)
        )
        return self.session.scalars(statement).all(), total
