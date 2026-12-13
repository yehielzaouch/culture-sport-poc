from enum import StrEnum


class OrganizationType(StrEnum):
    NONPROFIT = "nonprofit"
    LOCAL_AUTHORITY = "local_authority"
    ASSOCIATION = "association"
    CULTURAL_INSTITUTION = "cultural_institution"


class SupportDomain(StrEnum):
    CULTURE = "culture"
    SPORT = "sport"
    MUSEUMS = "museums"
    LIBRARIES = "libraries"


class RequestStatus(StrEnum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
