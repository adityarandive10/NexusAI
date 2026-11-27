import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from app.core.request_context import request_id_context

logger = logging.getLogger("nexusai.errors")


def get_request_id(request: Request) -> str:
    return getattr(
        request.state,
        "request_id",
        request_id_context.get(),
    )


def create_error_response(
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        error_codes = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "RESOURCE_NOT_FOUND",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            429: "RATE_LIMITED",
            413: "FILE_TOO_LARGE",
            415: "UNSUPPORTED_FILE_TYPE",
            503: "SERVICE_UNAVAILABLE",
        }

        messages = {
            400: "The request could not be processed.",
            401: "Authentication is required.",
            403: "You do not have permission to perform this action.",
            404: "The requested resource was not found.",
            409: "The request conflicts with the current resource state.",
            422: "The request contains invalid data.",
            429: "Too many requests. Please try again later.",
            413: "The uploaded file exceeds the maximum allowed size.",
            415: "This file type is not supported.",
            503: "The service is temporarily unavailable.",
        }

        message = messages.get(
            exc.status_code,
            "The request could not be completed.",
        )
        if isinstance(exc.detail, str) and (
            exc.status_code < 500 or exc.status_code == 503
        ):
            message = exc.detail

        return create_error_response(
            status_code=exc.status_code,
            code=error_codes.get(exc.status_code, "HTTP_ERROR"),
            message=message,
            request_id=get_request_id(request),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return create_error_response(
            status_code=422,
            code="VALIDATION_ERROR",
            message="The request contains invalid data.",
            request_id=get_request_id(request),
        )

    @app.exception_handler(Exception)
    async def unexpected_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.exception(
            "Unhandled application exception",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
            },
        )

        return create_error_response(
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred. Please try again later.",
            request_id=get_request_id(request),
        )
