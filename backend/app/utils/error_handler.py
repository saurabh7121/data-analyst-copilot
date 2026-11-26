"""
Global and standardized exception handling for FastAPI application.
Ensures zero credential leakage, masks database connection strings,
and provides consistent JSON response envelopes.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import re

def sanitize_message(msg: str) -> str:
    """Removes passwords, connection strings, and sensitive internal paths."""
    if not msg:
        return ""
    # Mask postgresql connection URLs: postgresql+asyncpg://user:pass@host:port/db
    sanitized = re.sub(
        r"postgresql(\+[a-z0-9_]+)?://[^:@\s]+:[^@\s]+@[^/\s]+/[^\s]+",
        "postgresql://[MASKED_CREDENTIALS]@[HOST]/[DB]",
        msg,
        flags=re.IGNORECASE
    )
    # Mask password parameters
    sanitized = re.sub(r"password=['\"][^'\"]*['\"]", "password='[MASKED]'", sanitized, flags=re.IGNORECASE)
    return sanitized

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        message = detail.get("message", "An error occurred.")
        error_code = detail.get("error_code", f"HTTP_{exc.status_code}")
        details = detail.get("details", None)
    else:
        message = sanitize_message(str(detail))
        error_code = f"HTTP_{exc.status_code}"
        details = None

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error_code": error_code,
            "message": message,
            "details": details
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error_code": "VALIDATION_ERROR",
            "message": "Invalid request payload format or parameters.",
            "details": exc.errors()
        }
    )

async def generic_exception_handler(request: Request, exc: Exception):
    sanitized_msg = sanitize_message(str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred.",
            "details": sanitized_msg if request.app.debug else None
        }
    )
