"""
EmbeddingClient — always uses local Ollama BGE-M3.

Embedding stays local regardless of LLM_MODE to ensure:
  - Consistent vector space across sessions
  - No data sent to external APIs
  - Known fixed dimension (1024)

WARNING: Do not change EMBED_MODEL after first run.
         All existing LanceDB vectors will become incompatible.
"""
from typing import Union
import httpx
from config import Settings, settings as _default_settings

OLLAMA_EMBED_BATCH_SIZE = 32   # process at most this many texts per HTTP call loop
EMBED_DIM = 1024        # BGE-M3 output dimension — must match LanceDB schema


class EmbeddingClient:
    def __init__(self, cfg: Settings = None):
        self._cfg = cfg or _default_settings

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a list of texts using BGE-M3 via Ollama.

        Automatically splits large inputs into batches of EMBED_BATCH_SIZE.

        Args:
            texts: List of strings to embed.

        Returns:
            List of float vectors, one per input string. Each vector has EMBED_DIM dimensions.
        """
        results: list[list[float]] = []
        for i in range(0, len(texts), OLLAMA_EMBED_BATCH_SIZE):
            batch = texts[i : i + OLLAMA_EMBED_BATCH_SIZE]
            batch_results = await self._embed_batch(batch)
            results.extend(batch_results)
        return results

    async def is_ready(self) -> bool:
        """Return True if Ollama is reachable and EMBED_MODEL is available."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self._cfg.OLLAMA_BASE_URL}/api/tags")
                resp.raise_for_status()
                model_names = [m["name"] for m in resp.json().get("models", [])]
                return any(self._cfg.EMBED_MODEL in name for name in model_names)
        except Exception:
            return False

    async def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            for text in texts:
                resp = await client.post(
                    f"{self._cfg.OLLAMA_BASE_URL}/api/embeddings",
                    json={"model": self._cfg.EMBED_MODEL, "prompt": text},
                )
                resp.raise_for_status()
                embeddings.append(resp.json()["embedding"])
        return embeddings


# Module-level singleton
embedding_client = EmbeddingClient()
