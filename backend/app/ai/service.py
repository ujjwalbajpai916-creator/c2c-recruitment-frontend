"""Unified AI service with retry, timeout, fallback, and token usage logging."""

import time
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.base import AIProviderError, AIResponse, BaseAIProvider
from app.ai.gemini_provider import GeminiProvider
from app.ai.groq_provider import GroqProvider
from app.ai.mock_provider import MockAIProvider
from app.ai.openrouter_provider import OpenRouterProvider
from app.config import get_settings
from app.models.ai_usage_log import AIUsageLog
from app.repositories.settings_repo import SettingsRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AIService:
    """Orchestrates AI calls across Gemini, Groq, OpenRouter, and optional local Mock fallback."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.repo = SettingsRepository(db)

    def _build_provider(self, name: str, model_override: Optional[str] = None) -> BaseAIProvider:
        timeout = self.repo.get_int("ai_timeout_seconds", self.settings.ai_timeout_seconds)
        name = (name or "gemini").strip().lower()

        if name == "gemini":
            key = self.repo.get("gemini_api_key", self.settings.gemini_api_key)
            model = model_override or self.repo.get("gemini_model", self.settings.gemini_model)
            return GeminiProvider(api_key=key, model=model, timeout_seconds=timeout)
        if name == "groq":
            key = self.repo.get("groq_api_key", self.settings.groq_api_key)
            model = model_override or self.repo.get("groq_model", self.settings.groq_model)
            return GroqProvider(api_key=key, model=model, timeout_seconds=timeout)
        if name == "openrouter":
            key = self.repo.get("openrouter_api_key", self.settings.openrouter_api_key)
            model = model_override or self.repo.get("openrouter_model", self.settings.openrouter_model)
            return OpenRouterProvider(api_key=key, model=model, timeout_seconds=timeout)
        if name == "mock":
            return MockAIProvider()
        raise AIProviderError(f"Unsupported AI provider: {name}")

    def _provider_chain(
        self,
        preferred_provider: Optional[str] = None,
        model_override: Optional[str] = None,
    ) -> List[BaseAIProvider]:
        default_name = preferred_provider or self.repo.get("default_ai_provider", self.settings.default_ai_provider)
        enable_fallback = self.repo.get_bool("enable_ai_fallback", self.settings.enable_ai_fallback)
        allow_mock = self.repo.get_bool(
            "allow_mock_ai_when_unconfigured", self.settings.allow_mock_ai_when_unconfigured
        )

        ordered_names = [default_name.lower()]
        if enable_fallback:
            for candidate_name in ("gemini", "groq", "openrouter"):
                if candidate_name not in ordered_names:
                    ordered_names.append(candidate_name)

        providers: List[BaseAIProvider] = []
        for idx, pname in enumerate(ordered_names):
            try:
                p = self._build_provider(pname, model_override=model_override if idx == 0 else None)
                if p.is_configured:
                    providers.append(p)
            except AIProviderError:
                continue

        if allow_mock and not any(p.provider_name == "mock" for p in providers):
            providers.append(MockAIProvider())

        return providers

    def _log_usage(
        self,
        provider: str,
        model: str,
        operation: str,
        resp: Optional[AIResponse],
        success: bool,
        error_message: Optional[str] = None,
    ) -> None:
        entry = AIUsageLog(
            provider=provider,
            model=model,
            operation=operation,
            prompt_tokens=resp.prompt_tokens if resp else 0,
            completion_tokens=resp.completion_tokens if resp else 0,
            total_tokens=resp.total_tokens if resp else 0,
            latency_ms=resp.latency_ms if resp else 0,
            success=success,
            error_message=error_message,
        )
        self.db.add(entry)
        self.db.commit()

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        operation: str,
        preferred_provider: Optional[str] = None,
        model_override: Optional[str] = None,
        temperature: float = 0.2,
        context: Optional[Dict[str, Any]] = None,
    ) -> AIResponse:
        """Execute AI prompt with retries, fallback chain, and usage logging."""
        max_retries = self.repo.get_int("ai_max_retries", self.settings.ai_max_retries)
        chain = self._provider_chain(preferred_provider=preferred_provider, model_override=model_override)
        if not chain:
            raise AIProviderError("No AI provider configured and mock fallback is disabled")

        last_error = "Unknown AI error"
        for provider in chain:
            attempts = 1 if provider.provider_name == "mock" else (max_retries + 1)
            for attempt in range(attempts):
                try:
                    response = provider.generate_json(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=temperature,
                        operation=operation,
                        context=context,
                    )
                    self._log_usage(
                        provider=provider.provider_name,
                        model=provider.model,
                        operation=operation,
                        resp=response,
                        success=True,
                    )
                    return response
                except Exception as exc:  # noqa: BLE001
                    last_error = str(exc)
                    logger.warning(
                        "AI call failed provider=%s attempt=%s/%s err=%s",
                        provider.provider_name,
                        attempt + 1,
                        attempts,
                        last_error,
                    )
                    self._log_usage(
                        provider=provider.provider_name,
                        model=provider.model,
                        operation=operation,
                        resp=None,
                        success=False,
                        error_message=last_error,
                    )
                    if attempt + 1 < attempts:
                        time.sleep(min(2 ** attempt, 4))

        raise AIProviderError(f"All AI providers failed: {last_error}")

    def test_provider(self, provider_name: str, model_override: Optional[str] = None) -> AIResponse:
        """Test connectivity to a specific AI provider."""
        provider = self._build_provider(provider_name, model_override=model_override)
        return provider.generate_json(
            system_prompt="Return a JSON object with keys status and provider.",
            user_prompt='Return {"status": "ok", "provider": "' + provider_name + '"}',
            operation="connection_test",
            context={"provider": provider_name},
        )
