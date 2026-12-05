from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import get_engine
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.modules.auth.router import router as auth_router
from app.modules.conversations.router import router as conversations_router
from app.modules.documents.router import router as documents_router
from app.modules.search.router import router as search_router

configure_logging()

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Enterprise Knowledge, AI Assistant and Workflow Automation Platform",
    version="0.1.0",
)

# Centralized exception handling
register_exception_handlers(app)

# Request infrastructure
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(conversations_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(documents_router, prefix=settings.api_v1_prefix)
app.include_router(search_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to NexusAI API",
        "status": "running",
    }


@app.get(f"{settings.api_v1_prefix}/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "nexusai-api",
        "environment": settings.app_env,
        "version": "0.1.0",
    }


@app.get(f"{settings.api_v1_prefix}/health/live", tags=["Health"])
async def liveness_check():
    return {"status": "alive"}


@app.get(f"{settings.api_v1_prefix}/health/ready", tags=["Health"])
async def readiness_check():
    try:
        engine = get_engine()

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "checks": {
                "database": "healthy",
            },
        }

    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "checks": {
                    "database": "unhealthy",
                },
            },
        )
