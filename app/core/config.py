import secrets
from functools import lru_cache
from typing import List, Optional

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings


DEFAULT_CORS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]


class Settings(BaseSettings):
    api_v1_prefix: str = "/api"
    project_name: str = "ConnectPro"

    backend_cors_origins: List[AnyHttpUrl] = Field(default_factory=lambda: DEFAULT_CORS)

    database_url: str = "postgresql+asyncpg://postgres:pgjacksonjane123@localhost:5432/connectpro"

    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    access_token_expire_minutes: int = 60 * 24
    algorithm: str = "HS256"

    google_client_id: Optional[str] = None

    paypal_client_id: Optional[str] = None
    paypal_client_secret: Optional[str] = None
    paypal_base_url: str = "https://api-m.sandbox.paypal.com"

    redis_url: str = "redis://localhost:6379/0"
    media_dir: str = "media"
    media_base_url: str = "/media"

    @field_validator("backend_cors_origins", mode="before")
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            # JSON list: ["http://localhost:3000", "http://localhost:5173"]
            if v.startswith("["):
                import json
                return json.loads(v)
            # Comma-separated: http://localhost:3000,http://localhost:5173
            return [i.strip() for i in v.split(",") if i.strip()]
        return v
    
    # class Config:
    #     env_file = ".env"
    #     # case_sensitive = True
    
    model_config = {
        "env_file": ".env",
        "env_ignore_empty": False,
    }



@lru_cache
def get_settings() -> Settings:
    return Settings()
