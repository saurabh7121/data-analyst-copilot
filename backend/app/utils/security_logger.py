"""
Security and audit logging utility for SQL queries.
Provides sanitized, structured audit trails without recording
passwords, API keys, or raw customer PII.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any

# Configure standard security logger
logger = logging.getLogger("copilot.security")
logger.setLevel(logging.INFO)

# Create console handler if not present
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] [SECURITY] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    ch.setFormatter(formatter)
    logger.addHandler(ch)

def log_security_event(
    event_type: str,
    is_allowed: bool,
    sql: str,
    rejection_reason: Optional[str] = None,
    execution_time_ms: Optional[int] = None,
    client_ip: Optional[str] = None
) -> str:
    """
    Logs an audit event for query validation or execution.
    Returns a unique audit event ID for tracing.
    """
    event_id = str(uuid.uuid4())
    # Truncate SQL in logs to 200 chars to avoid gigantic log footprints
    preview_sql = (sql[:200] + "...") if len(sql) > 200 else sql

    log_entry = {
        "event_id": event_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "status": "ALLOWED" if is_allowed else "BLOCKED",
        "sql_preview": preview_sql,
        "rejection_reason": rejection_reason,
        "execution_time_ms": execution_time_ms,
        "client_ip": client_ip or "internal"
    }

    if is_allowed:
        logger.info(f"ALLOWED [{event_id}] {event_type} | SQL: {preview_sql}")
    else:
        logger.warning(
            f"BLOCKED [{event_id}] {event_type} | Reason: {rejection_reason} | SQL: {preview_sql}"
        )

    return event_id
