from functools import lru_cache
from urllib.parse import quote

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "media-agent-suite"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 18080
    log_level: str = "INFO"

    database_url: str | None = None
    db_host: str | None = None
    db_port: int = 3306
    db_user: str | None = None
    db_password: str | None = None
    db_name: str | None = None
    db_charset: str = "utf8mb4"

    browser_bridge_base_url: str = "http://127.0.0.1:17777"
    browser_bridge_timeout_seconds: int = 60
    browser_bridge_repo_url: str = "https://github.com/CuiGuidong/browser-bridge"
    browser_bridge_local_path: str = "/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project"

    llm_provider: str = "openai_compatible"
    llm_base_url: str = "http://127.0.0.1:11234/v1"
    llm_api_key: str = "change-me"
    llm_model: str = "qwen3-max"

    scheduler_enabled: bool = True
    metrics_collection_interval_minutes: int = 30
    creator_watch_interval_minutes: int = 120
    trending_collection_interval_minutes: int = 150  # 2.5 hours average
    trending_cleanup_days: int = 7

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def build_database_url(self) -> "Settings":
        if self.database_url:
            return self
        if self.db_host and self.db_user and self.db_password is not None and self.db_name:
            user = quote(self.db_user, safe="")
            password = quote(self.db_password, safe="")
            database = quote(self.db_name, safe="")
            charset = quote(self.db_charset, safe="")
            self.database_url = (
                f"mysql+pymysql://{user}:{password}@{self.db_host}:{self.db_port}/{database}"
                f"?charset={charset}"
            )
            return self
        raise ValueError("DATABASE_URL or DB_HOST/DB_USER/DB_PASSWORD/DB_NAME must be configured")


@lru_cache
def get_settings() -> Settings:
    return Settings()
