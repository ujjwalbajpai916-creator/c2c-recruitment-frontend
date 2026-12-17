"""OpenRouter API provider implementation."""

import time
from typing import Any, Dict, Optional

import httpx

from app.ai.base import AIProviderError, AIResponse, BaseAIProvider, extract_json_object


class OpenRouterProvider(BaseAIProvider):
    """Calls OpenRouter Chat Completions endpoint."""

    provider_name = "openrouter"
    API_URL = "https://openrouter.ai/api/v1/chat/completions"

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        operation: str = "generic",
        context: Optional[Dict[str, Any]] = None,
    ) -> AIResponse:
        if not self.is_configured:
            raise AIProviderError("OpenRouter API key is not configured")

        payload = {
            "model": self.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "C2C Recruitment Automation",
        }

        start = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(self.API_URL, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIProviderError(f"OpenRouter request timed out after {self.timeout_seconds}s") from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(f"OpenRouter HTTP error: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code >= 400:
            raise AIProviderError(f"OpenRouter API error ({resp.status_code}): {resp.text[:300]}")

        body = resp.json()
        choices = body.get("choices") or []
        if not choices:
            raise AIProviderError("OpenRouter returned no choices")
        raw_text = choices[0].get("message", {}).get("content", "")
        if not raw_text.strip():
            raise AIProviderError("OpenRouter returned empty content")

        usage = body.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens))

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
