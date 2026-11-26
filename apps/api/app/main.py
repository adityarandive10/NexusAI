from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.modules.auth.router import router as auth_router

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
app.include_router(auth_router, prefix=settings.api_v1_prefix)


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