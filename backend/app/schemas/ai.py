from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.filters import SearchFilters


class ParseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500, pattern=r"^[^\x00]+$")


class ParseResponse(BaseModel):
    filters: SearchFilters
    provider: Literal["openai", "keyword"]
    warnings: list[str] = Field(default_factory=list)
