"""
Abstract Base Interface for LLM Providers.
Decouples LLM implementations (Gemini, OpenAI, Groq, Ollama)
from the Text-to-SQL business and security logic.
"""

import re
from abc import ABC, abstractmethod
from typing import Optional
from app.schemas.llm import LLMSQLGenerationResult

class LLMProviderException(Exception):
    def __init__(self, message: str, error_code: str = "LLM_PROVIDER_ERROR", status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code

class BaseLLMProvider(ABC):
    """Abstract base class that all LLM client adapters must implement."""

    @staticmethod
    def _clean_json_text(text: Optional[str]) -> str:
        """Strips markdown code fences (```json ... ```) if returned by the model."""
        if not text:
            return "{}"
        cleaned = text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        return cleaned.strip()

    @abstractmethod
    async def generate_sql(self, system_prompt: str, user_question: str) -> LLMSQLGenerationResult:
        """
        Sends the schema-aware prompt and user question to the LLM
        and parses the response into a structured LLMSQLGenerationResult.
        """
        pass
