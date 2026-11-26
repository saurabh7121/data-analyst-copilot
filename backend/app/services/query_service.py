"""
Query execution service for Data Analyst Copilot.
Executes analytical SQL queries strictly against the read-only PostgreSQL role.
Integrated with the Day 4 SQLGlot AST validation engine and security logger.
"""

import time
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from app.config import settings
from app.database.connection import get_async_readonly_url
from app.services.database_service import database_service
from app.services.sql_validator import sql_validator, SQLSecurityException
from app.utils.security_logger import log_security_event

class QueryExecutionException(Exception):
    def __init__(self, message: str, error_code: str = "QUERY_EXECUTION_ERROR"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code

class QueryService:
    def __init__(self):
        # Create dedicated read-only async engine for analytical queries
        self.readonly_engine = create_async_engine(
            get_async_readonly_url(),
            echo=False,
            pool_size=5,
            max_overflow=5,
            pool_pre_ping=True
        )

    async def execute_query(self, raw_sql: str) -> Dict[str, Any]:
        """
        Validates SQL through SQLGlot AST pipeline and executes it
        against the dedicated read-only PostgreSQL account with transaction read-only
        isolation and statement timeouts.
        """
        # 1. Run through SQLGlot AST security validator
        try:
            safe_sql = sql_validator.validate_and_sanitize(
                raw_sql, dynamic_schema=database_service.get_effective_schema_map()
            )
        except SQLSecurityException as se:
            raise QueryExecutionException(se.message, se.error_code)

        start_time = time.perf_counter()
        active_engine = (
            database_service.engine
            if database_service.custom_readonly_url
            else self.readonly_engine
        )

        try:
            async with active_engine.connect() as conn:
                # 2. Defense-in-depth: Enforce read-only transaction and statement timeout
                timeout_ms = settings.QUERY_TIMEOUT_SECONDS * 1000
                await conn.execute(text(f"SET statement_timeout = '{timeout_ms}ms';"))
                await conn.execute(text("SET default_transaction_read_only = TRUE;"))

                # 3. Execute approved analytical SQL query
                result = await conn.execute(text(safe_sql))
                elapsed_ms = int((time.perf_counter() - start_time) * 1000)

                columns = list(result.keys()) if result.keys() else []
                # Fetch up to 100 rows (hard execution limit)
                raw_rows = result.fetchmany(100)

                # Format rows into list of dictionaries
                rows = []
                for row in raw_rows:
                    row_dict = {}
                    for col_name, val in zip(columns, row):
                        if hasattr(val, "isoformat"):
                            row_dict[col_name] = val.isoformat()
                        elif hasattr(val, "__float__"):
                            row_dict[col_name] = float(val)
                        else:
                            row_dict[col_name] = val
                    rows.append(row_dict)

                log_security_event(
                    "SQL_EXECUTION",
                    True,
                    safe_sql,
                    execution_time_ms=elapsed_ms
                )

                return {
                    "success": True,
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows),
                    "execution_time_ms": elapsed_ms
                }

        except Exception as e:
            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            err_msg = str(e).strip()

            log_security_event(
                "SQL_EXECUTION",
                False,
                safe_sql,
                rejection_reason=err_msg,
                execution_time_ms=elapsed_ms
            )

            # Mask database details while providing actionable feedback
            if "permission denied" in err_msg.lower() or "read-only" in err_msg.lower():
                raise QueryExecutionException(
                    "Database permission denied: Write or administrative operations are not allowed on this account.",
                    "PERMISSION_DENIED"
                )
            elif "canceling statement due to statement timeout" in err_msg.lower():
                raise QueryExecutionException(
                    f"Query execution timed out (exceeded limit of {settings.QUERY_TIMEOUT_SECONDS} seconds).",
                    "QUERY_TIMEOUT"
                )
            else:
                raise QueryExecutionException(
                    f"SQL execution error: {err_msg}",
                    "SQL_EXECUTION_ERROR"
                )

query_service = QueryService()
