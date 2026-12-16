from __future__ import annotations

from app.core.config import Settings
from app.providers.llm.anthropic_llm import AnthropicLLM
from app.providers.llm.base import LLMClient
from app.providers.llm.fake import FakeLLM


def get_llm(settings: Settings) -> LLMClient:
    if settings.llm_provider == "anthropic":
        return AnthropicLLM(
            api_key=settings.anthropic_api_key,
            model_extraction=settings.llm_model_extraction,
            model_synthesis=settings.llm_model_synthesis,
        )
    return FakeLLM()
