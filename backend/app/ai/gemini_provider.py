"""Google Gemini API provider implementation."""

import time
from typing import Any, Dict, Optional

import httpx

from app.ai.base import AIProviderError, AIResponse, BaseAIProvider, extract_json_object


class GeminiProvider(BaseAIProvider):
    """Calls Google Gemini generateContent REST API with JSON output mode."""

    provider_name = "gemini"
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        operation: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> AIResponse:
        if not self.is_configured:
            raise AIProviderError("Gemini API key is not configured")

        url = f"{self.BASE_URL}/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        start = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIProviderError(f"Gemini request timed out after {self.timeout_seconds}s") from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(f"Gemini HTTP error: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code >= 400:
            raise AIProviderError(f"Gemini API error ({resp.status_code}): {resp.text[:300]}")

        body = resp.json()
        candidates = body.get("candidates") or []
        if not candidates:
            raise AIProviderError("Gemini returned no candidates")
        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = "".join(p.get("text", "") for p in parts)
        if not raw_text.strip():
            raise AIProviderError("Gemini returned empty text")

        usage = body.get("usageMetadata") or {}
        prompt_tokens = int(usage.get("promptTokenCount", 0))
        completion_tokens = int(usage.get("candidatesTokenCount", 0))
        total_tokens = int(usage.get("totalTokenCount", prompt_tokens + completion_tokens))

        parsed = extract_json_object(raw_text)
        return AIResponse(
            provider=self.provider_name,
            model=self.model,
            raw_text=raw_text,
            parsed_json=parsed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
        )
