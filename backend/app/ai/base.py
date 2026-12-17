"""Abstract base interface and response structures for AI providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
import re
from typing import Any, Dict, Optional


class AIProviderError(Exception):
    """Raised when an AI provider call fails or returns invalid output."""


@dataclass
class AIResponse:
    """Normalized AI response including parsed JSON and token metrics."""

    provider: str
    model: str
    raw_text: str
    parsed_json: Dict[str, Any] = field(default_factory=dict)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: int = 0


def extract_json_object(text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object from raw LLM output."""
    cleaned = text.strip()
    # Remove markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIProviderError(f"Failed to parse JSON response from AI provider: {exc}") from exc
    if not isinstance(data, dict):
        raise AIProviderError("AI response JSON must be an object")
    return data


class BaseAIProvider(ABC):
    """Common interface implemented by all AI providers."""

    provider_name: str = "base"

    def __init__(self, api_key: str, model: str, timeout_seconds: int = 45):
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        operation: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> AIResponse:
        """Send prompt and return a structured JSON AIResponse."""
