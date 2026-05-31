from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "MaterialDB"
    app_env: str = "local"
    auth_mode: str = "mock"
    database_url: str = Field(
        default="postgresql+psycopg://materialdb:materialdb@localhost:5432/materialdb"
    )
    cors_origins: str = "http://localhost:8080,http://localhost:8081"
    admin_api_base_url: str = "http://localhost:8000"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket_name: str = "material-db-dev"
    aws_access_key_id: str = "minioadmin"
    aws_secret_access_key: str = "minioadmin"
    aws_region: str = "ap-northeast-1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MATERIALDB_",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
