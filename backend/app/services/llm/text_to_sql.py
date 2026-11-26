"""
Text-to-SQL Orchestrator Service.
Coordinates the end-to-end workflow:
1. Dynamic schema retrieval from PostgreSQL information_schema.
2. Prompt formulation with business logic.
3. LLM SQL generation (Gemini or pluggable provider).
4. SQLGlot AST validation & allow-list verification.
5. Sandboxed read-only PostgreSQL execution.
6. Packaging structured results with explanation & chart hints.
"""

from typing import Dict, Any, List, Optional
from app.config import settings
from app.services.database_service import database_service
from app.services.llm.prompt_builder import prompt_builder
from app.services.llm.base import BaseLLMProvider, LLMProviderException
from app.services.llm.gemini_provider import gemini_provider
from app.services.llm.groq_provider import groq_provider
from app.services.sql_validator import sql_validator, SQLSecurityException
from app.services.query_service import query_service, QueryExecutionException
from app.schemas.llm import NaturalQueryResponse, LLMSQLGenerationResult, ChartSuggestion
from app.utils.security_logger import log_security_event

def get_default_provider() -> BaseLLMProvider:
    """Selects the active LLM provider based on settings.LLM_PROVIDER or available API keys."""
    configured_provider = getattr(settings, "LLM_PROVIDER", "").lower()
    
    if configured_provider == "groq" or (settings.GROQ_API_KEY and not settings.GEMINI_API_KEY):
        return groq_provider
    elif configured_provider == "gemini" or settings.GEMINI_API_KEY:
        return gemini_provider
    elif settings.GROQ_API_KEY:
        return groq_provider
    return gemini_provider

class TextToSQLService:
    def __init__(self, provider: Optional[BaseLLMProvider] = None):
        self._custom_provider = provider

    @property
    def provider(self) -> BaseLLMProvider:
        return self._custom_provider or get_default_provider()

    async def generate_only(self, question: str, history: Optional[List[Dict[str, str]]] = None) -> LLMSQLGenerationResult:
        """
        Generates and validates SQL from natural language without executing it on the DB.
        Useful for SQL preview and dry-run inspections.
        """
        # 1. Retrieve dynamic schema from PostgreSQL
        schema_data = await database_service.get_full_schema()
        schema_context = prompt_builder.format_schema_context(schema_data)
        system_prompt = prompt_builder.build_system_prompt(schema_context, history=history)

        live_schema_map = {
            t["table_name"].lower(): {c["column_name"].lower() for c in t.get("columns", [])}
            for t in schema_data.get("tables", [])
        }
        database_service.active_schema_map = live_schema_map

        # 2. Call LLM to generate SQL
        generation_result = await self.provider.generate_sql(system_prompt, question)

        # If LLM requests clarification or returns a conversational reply (no SQL), return immediately without validating
        if generation_result.needs_clarification or not generation_result.sql:
            return generation_result

        # 3. Security validation through SQLGlot AST engine
        try:
            sanitized_sql = sql_validator.validate_and_sanitize(
                generation_result.sql, dynamic_schema=database_service.get_effective_schema_map()
            )
            generation_result.sql = sanitized_sql
        except SQLSecurityException as se:
            log_security_event("TEXT_TO_SQL", False, generation_result.sql, rejection_reason=se.message)
            raise QueryExecutionException(
                message=f"Generated SQL failed security validation: {se.message}",
                error_code=se.error_code
            )

        log_security_event("TEXT_TO_SQL", True, generation_result.sql)
        return generation_result

    async def ask_and_execute(self, question: str, history: Optional[List[Dict[str, str]]] = None) -> NaturalQueryResponse:
        """
        Full End-to-End Pipeline:
        Question -> Schema -> LLM -> AST Validation -> Read-Only DB Execution -> Formatted Response.
        """
        # 1. Generate & Validate SQL
        gen_result = await self.generate_only(question, history=history)

        # Handle questions that require user clarification or conversational replies (no SQL)
        if gen_result.needs_clarification or not gen_result.sql:
            return NaturalQueryResponse(
                success=True,
                question=question,
                sql="",
                explanation=gen_result.explanation or "The question requires additional clarification.",
                columns=[],
                rows=[],
                row_count=0,
                execution_time_ms=0,
                chart_suggestion=gen_result.chart_suggestion,
                needs_clarification=gen_result.needs_clarification,
                clarification_question=gen_result.clarification_question
            )

        # 2. Execute validated query on read-only database account
        # Notice we reuse the query_service from Day 3 & 4!
        db_result = await query_service.execute_query(gen_result.sql)

        # 3. Package response
        return NaturalQueryResponse(
            success=True,
            question=question,
            sql=gen_result.sql,
            explanation=gen_result.explanation,
            columns=db_result.get("columns", []),
            rows=db_result.get("rows", []),
            row_count=db_result.get("row_count", 0),
            execution_time_ms=db_result.get("execution_time_ms", 0),
            chart_suggestion=gen_result.chart_suggestion,
            needs_clarification=False,
            clarification_question=None
        )

text_to_sql_service = TextToSQLService()
