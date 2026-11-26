import time
from collections import defaultdict, deque
from fastapi import APIRouter, Depends, HTTPException, Request, status
from app.schemas.query import QueryRequest, QueryResponse, APIErrorResponse
from app.schemas.llm import NaturalQueryRequest, NaturalQueryResponse, LLMSQLGenerationResult
from app.schemas.auth import UserPublic
from app.routes.auth import get_current_user
from app.services.query_service import query_service, QueryExecutionException
from app.services.llm.text_to_sql import text_to_sql_service
from app.services.llm.base import LLMProviderException

router = APIRouter(prefix="/api/query", tags=["Query Execution & Text-to-SQL"])

# Simple per-IP sliding-window rate limiter (20 requests / 60s)
_RATE_LIMIT_MAX = 20
_RATE_LIMIT_WINDOW_SEC = 60
_ip_request_log: dict[str, deque[float]] = defaultdict(deque)


def enforce_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = _ip_request_log[client_ip]
    while window and now - window[0] > _RATE_LIMIT_WINDOW_SEC:
        window.popleft()
    if len(window) >= _RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "RATE_LIMIT_EXCEEDED",
                "message": "Too many requests. Please wait a minute before asking another question.",
            },
        )
    window.append(now)

@router.post(
    "/ask",
    response_model=NaturalQueryResponse,
    summary="Natural Language to SQL Query & Execution",
    description="Translates a plain-English question into SQL using Gemini, validates it via SQLGlot, executes on read-only DB, and returns data with chart suggestions.",
    responses={
        400: {"model": APIErrorResponse, "description": "Validation or SQL execution failure."},
        500: {"model": APIErrorResponse, "description": "Internal server or LLM error."}
    }
)
async def ask_natural_language_question(
    payload: NaturalQueryRequest,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
    _: None = Depends(enforce_rate_limit),
):
    """
    End-to-End Text-to-SQL Endpoint:
    1. Ingests natural-language question.
    2. Builds schema-aware prompt dynamically.
    3. Calls Gemini for structured SQL synthesis.
    4. Validates query through SQLGlot AST guardrail.
    5. Executes on read-only PostgreSQL account.
    6. Returns structured dataset, column headers, explanation, and visualization hints.
    """
    try:
        history_dicts = [t.model_dump() for t in payload.history]
        response = await text_to_sql_service.ask_and_execute(payload.question, history=history_dicts)
        return response
    except LLMProviderException as le:
        raise HTTPException(
            status_code=le.status_code,
            detail={
                "error_code": le.error_code,
                "message": le.message
            }
        )
    except QueryExecutionException as qe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": qe.error_code,
                "message": qe.message
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "TEXT_TO_SQL_PROCESSING_ERROR",
                "message": f"Failed to process natural language inquiry: {str(e)}"
            }
        )

@router.post(
    "/generate",
    response_model=LLMSQLGenerationResult,
    summary="Generate and Validate SQL Only",
    description="Translates natural language to SQL and validates it through SQLGlot AST, but does not execute against the database.",
    responses={
        400: {"model": APIErrorResponse, "description": "Validation failure."}
    }
)
async def generate_sql_only(
    payload: NaturalQueryRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    """Generates and validates SQL from a natural language question without executing it."""
    try:
        history_dicts = [t.model_dump() for t in payload.history]
        result = await text_to_sql_service.generate_only(payload.question, history=history_dicts)
        return result
    except LLMProviderException as le:
        raise HTTPException(
            status_code=le.status_code,
            detail={
                "error_code": le.error_code,
                "message": le.message
            }
        )
    except QueryExecutionException as qe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": qe.error_code,
                "message": qe.message
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "SQL_GENERATION_FAILED",
                "message": f"Failed to generate SQL: {str(e)}"
            }
        )

@router.post(
    "/execute",
    response_model=QueryResponse,
    summary="Direct Read-Only SQL Execution",
    description="Submits and executes a manual analytical SQL query against the read-only PostgreSQL account after SQLGlot validation.",
    responses={
        400: {"model": APIErrorResponse, "description": "Validation or SQL execution failure."},
        500: {"model": APIErrorResponse, "description": "Internal server error."}
    }
)
async def execute_sql_query(
    payload: QueryRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    """Direct SQL execution sandbox with SQLGlot AST guardrails and statement timeout."""
    try:
        result = await query_service.execute_query(payload.sql)
        return QueryResponse(**result)
    except QueryExecutionException as qe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error_code": qe.error_code,
                "message": qe.message
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error_code": "UNEXPECTED_EXECUTION_ERROR",
                "message": f"Server failed to execute query: {str(e)}"
            }
        )
