from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_SECRET_KEY_LENGTH = 32


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="FACTORY_", env_file=".env", extra="ignore")

    app_name: str = "Software Factory Control Plane"
    # The API role: not a superuser, so Row-Level Security applies to it.
    database_url: str = (
        "postgresql+asyncpg://factory_app:factory_app_dev_password@localhost:5432/software_factory"
    )
    # Schema owner, used only by `python -m app.cli` and Alembic.
    admin_database_url: str = (
        "postgresql+asyncpg://factory:factory_dev_password@localhost:5432/software_factory"
    )
    redis_url: str = "redis://localhost:6379/0"
    repos_root: Path = Path("./data/repos")
    factory_config_root: Path = Path("..")
    secret_key: str = ""  # required, no default: set FACTORY_SECRET_KEY
    allow_dev_header_auth: bool = False
    branch_lock_ttl_seconds: int = 3600
    # Host headers the MCP endpoint accepts (DNS rebinding protection), as a JSON list.
    mcp_allowed_hosts: list[str] = ["127.0.0.1:*", "localhost:*", "[::1]:*"]

    def signing_key(self) -> bytes:
        """Token signing key. Refuses a missing or short key instead of signing with it."""
        if len(self.secret_key) < MIN_SECRET_KEY_LENGTH:
            raise RuntimeError(
                f"FACTORY_SECRET_KEY must be set to at least {MIN_SECRET_KEY_LENGTH} characters"
            )
        return self.secret_key.encode("utf-8")


settings = Settings()
