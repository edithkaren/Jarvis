import asyncio
from typing import Any, Optional
import httpx
from app.core.config import settings


class ProviderNotConfiguredError(RuntimeError):
    """Raised when no real LLM API key is configured for the requested provider."""


class LLMRouter:
    """Real multi-provider LLM router with fallback and retry logic."""

    DEFAULT_ORDER = ["gemini", "openai", "anthropic"]

    def available_providers(self) -> list[str]:
        readiness = settings.provider_readiness()
        return [p for p in self.DEFAULT_ORDER if readiness.get(p)]

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are JARVIS, an autonomous personal AI operating system.",
        preferred_provider: Optional[str] = None,
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        order = list(self.DEFAULT_ORDER)
        if preferred_provider in order:
            order.remove(preferred_provider)
            order.insert(0, preferred_provider)

        configured = [p for p in order if settings.provider_readiness().get(p)]
        if not configured:
            raise ProviderNotConfiguredError(
                "No LLM API key is configured. Set GEMINI_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY in .env."
            )

        last_error: Optional[Exception] = None
        for provider in configured:
            for attempt in range(2):
                try:
                    if provider == "gemini":
                        text, model = await self._call_gemini(prompt, system_prompt, temperature)
                    elif provider == "openai":
                        text, model = await self._call_openai(prompt, system_prompt, temperature)
                    else:
                        text, model = await self._call_anthropic(prompt, system_prompt, temperature)
                    return {"provider": provider, "model": model, "text": text}
                except Exception as exc:
                    last_error = exc
                    await asyncio.sleep(0.4 * (attempt + 1))

        raise RuntimeError(f"All configured LLM providers failed. Last error: {last_error}")

    async def _call_openai(self, prompt: str, system_prompt: str, temperature: float) -> tuple[str, str]:
        model = "gpt-4o-mini"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": model,
                    "temperature": temperature,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"], model

    async def _call_anthropic(self, prompt: str, system_prompt: str, temperature: float) -> tuple[str, str]:
        model = "claude-3-5-sonnet-latest"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": model,
                    "max_tokens": 2048,
                    "temperature": temperature,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["content"][0]["text"], model

    async def _call_gemini(self, prompt: str, system_prompt: str, temperature: float) -> tuple[str, str]:
        model = "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings.gemini_api_key}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": temperature},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"], model


llm_router = LLMRouter()
