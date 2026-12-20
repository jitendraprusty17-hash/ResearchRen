from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 500,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.", detail: str | None = None) -> None:
        super().__init__(code="NOT_FOUND", message=message, status_code=404, detail=detail)


class UpstreamTimeoutError(AppError):
    def __init__(self, message: str = "Upstream API request timed out.", detail: str | None = None) -> None:
        super().__init__(code="UPSTREAM_TIMEOUT", message=message, status_code=504, detail=detail)


class UpstreamRateLimitedError(AppError):
    def __init__(self, message: str = "Upstream API rate limit reached.", detail: str | None = None) -> None:
        super().__init__(code="UPSTREAM_RATE_LIMITED", message=message, status_code=429, detail=detail)


class UpstreamAuthError(AppError):
    def __init__(
        self,
        message: str = "Upstream authentication failed. Check OPENALEX_API_KEY in .env (optional for basic requests).",
        detail: str | None = None,
    ) -> None:
        super().__init__(code="UPSTREAM_AUTH", message=message, status_code=503, detail=detail)


class UpstreamError(AppError):
    def __init__(self, message: str = "Upstream API request failed.", detail: str | None = None) -> None:
        super().__init__(code="UPSTREAM_ERROR", message=message, status_code=502, detail=detail)


def _error_payload(code: str, message: str, detail: str | None = None) -> dict:
    payload: dict[str, object] = {"code": code, "message": message}
    if detail is not None:
        payload["detail"] = detail
    return {"error": payload}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                "VALIDATION_ERROR",
                "Request validation failed.",
                str(exc.errors()),
            ),
        )
