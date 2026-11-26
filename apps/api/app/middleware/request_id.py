import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.request_context import request_id_context


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        context_token = request_id_context.set(request_id)

        try:
            response = await call_next(request)

            response.headers["X-Request-ID"] = request_id

            return response

        finally:
            request_id_context.reset(context_token)
