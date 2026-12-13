from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ai_provider: Literal["auto", "keyword"] = "auto"
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = Field(default="gpt-4.1-mini", min_length=1)
    ai_timeout_seconds: float = Field(default=8, gt=0, le=60)

    database_url: SecretStr = SecretStr(
        "postgresql+psycopg://support:local-demo@127.0.0.1:5432/support"
    )


settings = Settings()
