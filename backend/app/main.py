from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import os

from app.config import settings
from app.routes.health import router as health_router
from app.routes.database import router as database_router
from app.routes.query import router as query_router
from app.routes.auth import router as auth_router
from app.utils.error_handler import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)

def create_app() -> FastAPI:
    app = FastAPI(
        title="Data Analyst Copilot API",
        description="Text-to-SQL AI Backend: PostgreSQL Schema Discovery, Read-Only Query Sandbox, and Health Monitoring.",
        version="1.0.0",
        debug=settings.DEBUG,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )

    # Configure CORS for Vite React frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register Exception Handlers for safe, consistent JSON responses
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Include Routers
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(database_router)
    app.include_router(query_router)

    # Serve built React frontend (frontend/dist) if available
    frontend_dist_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
    )
    if os.path.isdir(frontend_dist_dir):
        assets_dir = os.path.join(frontend_dist_dir, "assets")
        if os.path.isdir(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/", include_in_schema=False)
        async def serve_frontend():
            return FileResponse(os.path.join(frontend_dist_dir, "index.html"))
    else:
        @app.get("/", include_in_schema=False)
        async def root_info():
            return {
                "application": "Data Analyst Copilot API",
                "status": "running",
                "docs": "/docs",
                "frontend_dev_url": "http://localhost:5173"
            }

    return app

app = create_app()
