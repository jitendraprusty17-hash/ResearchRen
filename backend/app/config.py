from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_BACKEND_DIR / ".env", _REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ResearchRadar Lite"
    app_version: str = "0.1.0"

    # Optional: basic OpenAlex requests work without a key.
    openalex_api_key: str | None = None
    crossref_mailto: str | None = None

    db_path: str = "data/radar.db"
    cache_ttl_hours: int = 24

    # Optional semantic embeddings (isolated in requirements-optional.txt)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_batch_size: int = 32

    # Hybrid scoring weights (used only when optional embeddings are available)
    hybrid_embedding_weight: float = 0.6
    hybrid_tfidf_weight: float = 0.4

    # Typo-tolerant academic query correction (SymSpell, CPU-only, zero extra deps)
    query_correction_enabled: bool = True
    query_correction_max_edit_distance: int = 2
    query_correction_min_confidence: float = 0.65
    query_correction_corpus_min_doc_freq: int = 2

    # Backup CORS origin for local Vite dev server
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def resolved_db_path(self) -> Path:
        path = Path(self.db_path)
        if not path.is_absolute():
            return _BACKEND_DIR / path
        return path


settings = Settings()
