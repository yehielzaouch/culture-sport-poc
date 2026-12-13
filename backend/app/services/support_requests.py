from app.enums import OrganizationType, RequestStatus, SupportDomain
from app.repositories.support_requests import SupportRequestRepository
from app.schemas.support_request import FilterOptions, RequestPage, SearchQuery


class SupportRequestService:
    def __init__(self, repository: SupportRequestRepository):
        self.repository = repository

    def options(self) -> FilterOptions:
        return FilterOptions(
            organization_types=list(OrganizationType),
            support_domains=list(SupportDomain),
            statuses=list(RequestStatus),
            support_years=self.repository.years(),
        )

    def search(self, query: SearchQuery) -> RequestPage:
        rows, total = self.repository.search(query)
        return RequestPage(
            items=rows,
            total=total,
            page=query.page,
            page_size=query.page_size,
            total_pages=(total + query.page_size - 1) // query.page_size,
        )
