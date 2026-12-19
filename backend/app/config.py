from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime configuration, overridable via environment or backend/.env."""

    app_name: str = "邮知源"
    app_version: str = "0.8.0"
    api_prefix: str = "/api"

    # 本地默认 SQLite，生产环境通过 DATABASE_URL 切换 PostgreSQL。
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'youzhiyuan.db').as_posix()}"
    redis_url: str | None = None
    auto_create_tables: bool = True
    auto_seed: bool = True
    admin_token: str = "youzhiyuan-dev"

    contact_email: str = "3072666956@qq.com"
    user_agent: str = "YouZhiYuan/0.1 (educational research project)"
    request_timeout: float = 30.0
    cache_ttl_seconds: int = 86_400
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    openalex_api_key: str | None = None
    github_token: str | None = None
    semantic_scholar_api_key: str | None = None

    max_search_candidates: int = 5_000
    enable_scheduler: bool = False
    scheduler_hour: int = 3
    scoring_config: str | None = None
    # Comma-separated source names to skip, used for failure drills and isolation.
    disabled_sources: str = ""

    # 向量模型：默认使用确定性的本地哈希向量，离线可用。
    # 若安装了 sentence-transformers 且模型已缓存，可改为 bge-small-zh。
    embedding_backend: str = "hash"
    embedding_dim: int = 512
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    # 95 balances precision and recall after observing token_set_ratio false
    # merges (short generic titles) in the live snapshot pilot.
    title_similarity_threshold: float = 95.0
    content_title_similarity_threshold: float = 70.0
    simhash_hamming_threshold: int = 3
    vector_similarity_threshold: float = 0.88
    enable_vector_clustering: bool = True
    dedup_full_scan_limit: int = 3_000

    docs_enabled: bool = True
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
