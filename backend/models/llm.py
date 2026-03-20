"""
LLMClient — dual-mode LLM interface.

Modes:
  local: calls Ollama REST API directly via httpx (no LangChain)
  api:   calls any OpenAI-compatible API via openai SDK

Both modes expose identical async interface. The rest of the codebase must
never check LLM_MODE — only use this client.
"""
import json
import logging
from typing import AsyncGenerator, Union
import httpx
from config import Settings, settings as _default_settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, cfg: Settings = None):
        self._cfg = cfg or _default_settings
        self._mode = self._cfg.LLM_MODE

        if self._mode == "api":
            from openai import AsyncOpenAI
            self._openai = AsyncOpenAI(
                api_key=self._cfg.API_KEY,
                base_url=self._cfg.API_BASE_URL or None,
            )

    async def chat(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Union[str, AsyncGenerator[str, None]]:
        """
        Send a chat request.

        Args:
            messages: List of {"role": "user"|"assistant"|"system", "content": str}
            stream: If True, returns an AsyncGenerator yielding text deltas.
                    If False, returns the full response string.

        Returns:
            str if stream=False, AsyncGenerator[str, None] if stream=True
        """
        if self._mode == "local":
            return await self._local_chat(messages, stream)
        return await self._api_chat(messages, stream)

    async def is_ready(self) -> bool:
        """
        Check whether the LLM backend is reachable and the configured model is available.
        """
        if self._mode == "local":
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(f"{self._cfg.OLLAMA_BASE_URL}/api/tags")
                    resp.raise_for_status()
                    model_names = [m["name"] for m in resp.json().get("models", [])]
                    return any(self._cfg.LLM_MODEL in name for name in model_names)
            except Exception:
                return False
        else:
            return bool(self._cfg.API_KEY and self._cfg.API_BASE_URL)

    # ── Local (Ollama) helpers ────────────────────────────────────────────────

    async def _local_chat(self, messages, stream):
        from collectors.game_detector import is_fullscreen_game_running
        _game_running = is_fullscreen_game_running()
        if _game_running:
            logger.info("Game detected — switching to CPU inference")
        options = {"options": {"num_gpu": 0}} if _game_running else {}
        payload = {"model": self._cfg.LLM_MODEL, "messages": messages, "stream": stream, **options}
        if stream:
            return self._local_stream(payload)
        async with httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=self._cfg.LLM_TIMEOUT, write=10.0, pool=5.0)) as client:
            resp = await client.post(f"{self._cfg.OLLAMA_BASE_URL}/api/chat", json=payload)
            resp.raise_for_status()
            return resp.json()["message"]["content"]

    async def _local_stream(self, payload) -> AsyncGenerator[str, None]:
        async with httpx.AsyncClient(timeout=httpx.Timeout(connect=10.0, read=self._cfg.LLM_TIMEOUT, write=10.0, pool=5.0)) as client:
            async with client.stream(
                "POST", f"{self._cfg.OLLAMA_BASE_URL}/api/chat", json=payload
            ) as resp:
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    if not data.get("done"):
                        yield data["message"]["content"]

    # ── API (OpenAI-compatible) helpers ──────────────────────────────────────

    async def _api_chat(self, messages, stream):
        if stream:
            return self._api_stream(messages)
        resp = await self._openai.chat.completions.create(
            model=self._cfg.LLM_MODEL,
            messages=messages,
            stream=False,
        )
        return resp.choices[0].message.content

    async def _api_stream(self, messages) -> AsyncGenerator[str, None]:
        resp = await self._openai.chat.completions.create(
            model=self._cfg.LLM_MODEL,
            messages=messages,
            stream=True,
        )
        async for chunk in resp:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


# Module-level singleton — use this everywhere
llm_client = LLMClient()
