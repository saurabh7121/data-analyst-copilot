"""
Google Gemini LLM provider implementation.
Uses the modern google-genai SDK with structured JSON output,
model selection, rate limit and timeout handling.
"""

import json
from typing import Optional
from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.config import settings
from app.services.llm.base import BaseLLMProvider, LLMProviderException
from app.schemas.llm import LLMSQLGenerationResult, ChartSuggestion

class GeminiProvider(BaseLLMProvider):
    """Adapter for Google Gemini API."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or getattr(settings, "GEMINI_MODEL", "gemini-1.5-flash")

    def _get_client(self) -> genai.Client:
        if not self.api_key:
            raise LLMProviderException(
                message="GEMINI_API_KEY is not configured in environment variables. Please provide your Gemini API key in backend/.env.",
                error_code="GEMINI_KEY_MISSING",
                status_code=400
            )
        return genai.Client(api_key=self.api_key)

    async def generate_sql(self, system_prompt: str, user_question: str) -> LLMSQLGenerationResult:
        client = self._get_client()

        full_prompt = f"{system_prompt}\n\nUSER QUESTION: {user_question}\n\nJSON RESPONSE:"

        try:
            # Request JSON output using the client
            response = client.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1  # Low temperature for deterministic SQL generation
                )
            )

            if not response or not response.text:
                raise LLMProviderException(
                    message="Gemini returned an empty response.",
                    error_code="EMPTY_LLM_RESPONSE",
                    status_code=502
                )

            cleaned_text = self._clean_json_text(response.text)
            parsed = json.loads(cleaned_text)

            chart_sugg = None
            if parsed.get("chart_suggestion") and isinstance(parsed["chart_suggestion"], dict):
                cs = parsed["chart_suggestion"]
                chart_sugg = ChartSuggestion(
                    type=cs.get("type", "table"),
                    x_axis=cs.get("x_axis"),
                    y_axis=cs.get("y_axis")
                )

            return LLMSQLGenerationResult(
                success=parsed.get("success", True),
                sql=parsed.get("sql", "").strip(),
                explanation=parsed.get("explanation", ""),
                chart_suggestion=chart_sugg,
                needs_clarification=parsed.get("needs_clarification", False),
                clarification_question=parsed.get("clarification_question")
            )

        except json.JSONDecodeError as je:
            raise LLMProviderException(
                message=f"Gemini output was not valid JSON: {str(je)}",
                error_code="MALFORMED_JSON_RESPONSE",
                status_code=502
            )
        except APIError as ae:
            err_str = str(ae)
            if "RESOURCE_EXHAUSTED" in err_str or "quota" in err_str.lower():
                raise LLMProviderException(
                    message="Gemini API rate limit exceeded. Please try again shortly.",
                    error_code="GEMINI_RATE_LIMIT",
                    status_code=429
                )
            raise LLMProviderException(
                message=f"Gemini API Error: {err_str}",
                error_code="GEMINI_API_ERROR",
                status_code=502
            )
        except LLMProviderException:
            raise
        except Exception as e:
            raise LLMProviderException(
                message=f"Unexpected error communicating with Gemini API: {str(e)}",
                error_code="GEMINI_COMMUNICATION_ERROR",
                status_code=500
            )

gemini_provider = GeminiProvider()
