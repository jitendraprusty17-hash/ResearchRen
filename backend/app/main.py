from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.errors import register_exception_handlers
from app.routers.compare import router as compare_router
from app.routers.domains import router as domains_router
from app.routers.health import router as health_router
from app.routers.insights import router as insights_router
from app.routers.papers import router as papers_router
from app.routers.search import router as search_router
from app.routers.searches import router as searches_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(health_router, prefix="/api")
    app.include_router(domains_router, prefix="/api")
    app.include_router(search_router, prefix="/api")
    app.include_router(searches_router, prefix="/api")
    app.include_router(papers_router, prefix="/api")
    app.include_router(compare_router, prefix="/api")
    app.include_router(insights_router, prefix="/api")
    return app


app = create_app()
