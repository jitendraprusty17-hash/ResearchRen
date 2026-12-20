import importlib.util
import sqlite3
from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    db_ok: bool
    embeddings_available: bool
    openalex_key_configured: bool
    version: str


def check_db_connectivity() -> bool:
    db_path = settings.resolved_db_path
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), timeout=2.0)
        try:
            conn.execute("SELECT 1")
            return True
        finally:
            conn.close()
    except (sqlite3.Error, OSError):
        return False


def is_embeddings_available() -> bool:
    return importlib.util.find_spec("sentence_transformers") is not None


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    db_ok = check_db_connectivity()
    status = "ok" if db_ok else "degraded"
    return HealthResponse(
        status=status,
        db_ok=db_ok,
        embeddings_available=is_embeddings_available(),
        openalex_key_configured=bool(settings.openalex_api_key and settings.openalex_api_key.strip()),
        version=settings.app_version,
    )
