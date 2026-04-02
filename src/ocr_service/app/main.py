import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ocr_service.app.routes import router


logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="OCR Service",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    @app.middleware("http")
    async def add_request_context(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    app.include_router(router)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.warning(
            "ocr_request_validation_failed",
            extra={
                "path": str(request.url.path),
                "request_id": getattr(request.state, "request_id", ""),
                "errors": exc.errors(),
            },
        )
        return JSONResponse(status_code=400, content={"detail": exc.errors()})

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "ocr_unexpected_error",
            extra={
                "path": str(request.url.path),
                "request_id": getattr(request.state, "request_id", ""),
                "error": str(exc),
            },
        )
        return JSONResponse(status_code=500, content={"detail": "internal server error"})

    return app


app = create_app()
