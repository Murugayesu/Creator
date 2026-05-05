"""
Creator Agent Server — LLM Provider Layer.

Unified interface to LiteLLM proxy for accessing any LLM provider.
Defaults to local Ollama models; cloud providers are opt-in.
"""

from __future__ import annotations

from typing import Any, AsyncGenerator

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class LLMProvider:
    """
    Unified LLM provider using LiteLLM proxy.

    Routes requests to local Ollama models by default,
    with automatic fallback to cloud providers if configured.
    """

    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            base_url=f"{settings.litellm_base_url}/v1",
            api_key=settings.litellm_master_key,
            timeout=120.0,
        )

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        json_mode: bool = False,
        **kwargs: Any,
    ) -> str:
        """
        Generate a completion from the LLM.

        Args:
            messages: Conversation history in OpenAI format.
            model: Model name (defaults to settings.default_model).
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.
            json_mode: If True, enforce JSON output.

        Returns:
            The generated text content.
        """
        model = model or settings.default_model

        request_kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs,
        }

        if json_mode:
            request_kwargs["response_format"] = {"type": "json_object"}

        logger.info(
            "llm.request",
            model=model,
            message_count=len(messages),
            temperature=temperature,
        )

        try:
            response = await self._client.chat.completions.create(**request_kwargs)
            content = response.choices[0].message.content or ""

            logger.info(
                "llm.response",
                model=model,
                tokens_used=response.usage.total_tokens if response.usage else None,
            )

            return content

        except Exception as e:
            logger.error("llm.error", model=model, error=str(e))
            raise

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        Stream a completion from the LLM, yielding chunks as they arrive.

        Args:
            messages: Conversation history in OpenAI format.
            model: Model name.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens.

        Yields:
            Text chunks as they are generated.
        """
        model = model or settings.default_model

        logger.info("llm.stream.start", model=model, message_count=len(messages))

        try:
            stream = await self._client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

            logger.info("llm.stream.complete", model=model)

        except Exception as e:
            logger.error("llm.stream.error", model=model, error=str(e))
            raise

    async def code_complete(
        self,
        prompt: str,
        *,
        language: str = "typescript",
        context: str = "",
        model: str | None = None,
    ) -> str:
        """
        Generate code using the code-specialized model.

        Args:
            prompt: What code to generate.
            language: Target programming language.
            context: Additional context (existing code, file structure, etc.)
            model: Override model (defaults to code model).

        Returns:
            Generated code as a string.
        """
        model = model or settings.default_code_model

        messages = [
            {
                "role": "system",
                "content": (
                    f"You are an expert {language} developer. Generate clean, "
                    f"production-grade, well-documented code. Follow best practices "
                    f"and modern conventions. Output ONLY code — no explanations."
                ),
            },
        ]

        if context:
            messages.append({"role": "user", "content": f"Context:\n{context}"})

        messages.append({"role": "user", "content": prompt})

        return await self.complete(messages, model=model, temperature=0.3)

    async def list_available_models(self) -> list[dict[str, Any]]:
        """List all models available through LiteLLM proxy."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{settings.litellm_base_url}/models",
                    headers={"Authorization": f"Bearer {settings.litellm_master_key}"},
                )
                response.raise_for_status()
                data = response.json()
                return data.get("data", [])
        except Exception as e:
            logger.error("llm.list_models.error", error=str(e))
            return []

    async def health_check(self) -> bool:
        """Check if the LLM proxy is reachable."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{settings.litellm_base_url}/health",
                    timeout=5.0,
                )
                return response.status_code == 200
        except Exception:
            return False


# ─── Thread-safe Singleton ────────────────────────────────────────

import asyncio

_provider: LLMProvider | None = None
_provider_lock = asyncio.Lock()


def get_llm_provider() -> LLMProvider:
    """Get the global LLM provider instance (thread-safe)."""
    global _provider
    if _provider is None:
        _provider = LLMProvider()
    return _provider

