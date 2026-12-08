"""FastAPI entry point: ``uvicorn app.main:app --reload``."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as api_router
from app.config import cors_origins


def create_app() -> FastAPI:
    app = FastAPI(
        title="OINK-CODE API",
        description="API for pig epigenomic and 3D genome prediction workflows.",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(api_router, prefix="/api")
    return app


app = create_app()
