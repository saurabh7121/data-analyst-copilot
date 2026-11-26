"""
Groq LLM provider implementation.
Uses the ultra-fast Groq LPU API via OpenAI-compatible endpoints.
Supports Llama 3.3 70B with native JSON mode and sub-second inference.
"""

import json
from typing import Optional
from openai import AsyncOpenAI

from app.config import settings
from app.services.llm.base import BaseLLMProvider, LLMProviderException
from app.schemas.llm import LLMSQLGenerationResult, ChartSuggestion

class GroqProvider(BaseLLMProvider):
    """Adapter for Groq Cloud API."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.model = model or getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
        self.base_url = "https://api.groq.com/openai/v1"

    def _get_client(self) -> AsyncOpenAI:
        if not self.api_key:
            raise LLMProviderException(
                message="GROQ_API_KEY is not configured in environment variables. Please provide your Groq API key in backend/.env.",
                error_code="GROQ_KEY_MISSING",
                status_code=400
            )
        return AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)

    async def generate_sql(self, system_prompt: str, user_question: str) -> LLMSQLGenerationResult:
        client = self._get_client()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"USER QUESTION: {user_question}\n\nJSON RESPONSE:"}
        ]

        try:
            response = await client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,
                response_format={"type": "json_object"}
            )

            if not response.choices or not response.choices[0].message.content:
                raise LLMProviderException(
                    message="Groq returned an empty response.",
                    error_code="EMPTY_LLM_RESPONSE",
                    status_code=502
                )

            raw_content = response.choices[0].message.content
            cleaned_text = self._clean_json_text(raw_content)
            parsed = json.loads(cleaned_text)

            chart_sugg = None
            if parsed.get("chart_suggestion") and isinstance(parsed["chart_suggestion"], dict):
                cs = parsed["chart_suggestion"]
                chart_sugg = ChartSuggestion(
                    type=cs.get("type", "table"),
                    x_axis=cs.get("x_axis"),
                    y_axis=cs.get("y_axis")
                )

            raw_sql = parsed.get("sql")
            sql_str = str(raw_sql).strip() if raw_sql is not None else ""

            raw_explanation = parsed.get("explanation")
            explanation_str = str(raw_explanation).strip() if raw_explanation is not None else ""

            raw_clarification = parsed.get("clarification_question")
            clarification_str = str(raw_clarification).strip() if raw_clarification is not None else None

            return LLMSQLGenerationResult(
                success=parsed.get("success", True),
                sql=sql_str,
                explanation=explanation_str,
                chart_suggestion=chart_sugg,
                needs_clarification=parsed.get("needs_clarification", False),
                clarification_question=clarification_str
            )

        except json.JSONDecodeError as je:
            raise LLMProviderException(
                message=f"Groq output was not valid JSON: {str(je)}",
                error_code="MALFORMED_JSON_RESPONSE",
                status_code=502
            )
        except LLMProviderException:
            raise
        except Exception as e:
            err_str = str(e)
            if "rate_limit_exceeded" in err_str.lower():
                raise LLMProviderException(
                    message="Groq API rate limit reached. Please wait a moment and try again.",
                    error_code="GROQ_RATE_LIMIT",
                    status_code=429
                )
            raise LLMProviderException(
                message=f"Error communicating with Groq API: {err_str}",
                error_code="GROQ_API_ERROR",
                status_code=502
            )

groq_provider = GroqProvider()
