from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="FACTORY_", env_file=".env", extra="ignore")

    app_name: str = "Software Factory Control Plane"
    database_url: str = (
        "postgresql+asyncpg://factory:factory_dev_password@localhost:5432/software_factory"
    )
    redis_url: str = "redis://localhost:6379/0"
    repos_root: Path = Path("./data/repos")
    factory_config_root: Path = Path("..")
    secret_key: str = "dev-secret-change-me"
    allow_dev_header_auth: bool = False


settings = Settings()
