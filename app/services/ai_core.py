"""
DataCRM — AI Core Service
Claude API -integraatio, embedding-generointi, kustannusseuranta
"""

import os
import time
import json
from typing import Optional
from uuid import UUID
from datetime import datetime

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.models.database import DataImport

# ─── Configuration ────────────────────────────────────────────

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "voyage-3")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))

ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
VOYAGE_BASE_URL = "https://api.voyageai.com/v1"
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY", "")

# Cost estimates (USD per 1M tokens, approximate)
COST_PER_1M = {
    "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0},
    "claude-haiku-4-5-20251001": {"input": 0.25, "output": 1.25},
    "voyage-3": {"input": 0.06, "output": 0.0},
}


class ClaudeClient:
    """Async Claude API client for text generation."""

    def __init__(self):
        self.api_key = ANTHROPIC_API_KEY
        self.model = CLAUDE_MODEL
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=ANTHROPIC_BASE_URL,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                timeout=120.0,
            )
        return self._client

    async def generate(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> dict:
        """
        Call Claude API and return response with metadata.
        
        Returns:
            {
                "text": str,
                "input_tokens": int,
                "output_tokens": int,
                "model": str,
                "duration_ms": int,
                "cost_estimate": float,
            }
        """
        client = await self._get_client()
        start = time.monotonic()

        messages = [{"role": "user", "content": prompt}]
        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages,
        }
        if system:
            body["system"] = system

        try:
            resp = await client.post("/messages", json=body)
            resp.raise_for_status()
            data = resp.json()

            duration_ms = int((time.monotonic() - start) * 1000)
            input_tokens = data.get("usage", {}).get("input_tokens", 0)
            output_tokens = data.get("usage", {}).get("output_tokens", 0)
            text_content = ""
            for block in data.get("content", []):
                if block.get("type") == "text":
                    text_content += block.get("text", "")

            # Cost estimate
            model_costs = COST_PER_1M.get(self.model, {"input": 3.0, "output": 15.0})
            cost = (input_tokens * model_costs["input"] + output_tokens * model_costs["output"]) / 1_000_000

            return {
                "text": text_content,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "model": self.model,
                "duration_ms": duration_ms,
                "cost_estimate": cost,
            }
        except httpx.HTTPStatusError as e:
            return {
                "text": "",
                "error": f"HTTP {e.response.status_code}: {e.response.text}",
                "input_tokens": 0,
                "output_tokens": 0,
                "model": self.model,
                "duration_ms": int((time.monotonic() - start) * 1000),
                "cost_estimate": 0,
            }

    async def close(self):
        if self._client:
            await self._client.aclose()


class EmbeddingClient:
    """
    Embedding generation client.
    
    Strategy: Use Voyage AI for embeddings (high quality, cost effective).
    Fallback: Can be replaced with any OpenAI-compatible embedding API.
    
    If no Voyage key is set, uses a simple hash-based pseudo-embedding
    for development/testing (NOT suitable for production).
    """

    def __init__(self):
        self.api_key = VOYAGE_API_KEY
        self.model = EMBEDDING_MODEL
        self.dim = EMBEDDING_DIM
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=VOYAGE_BASE_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "content-type": "application/json",
                },
                timeout=60.0,
            )
        return self._client

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for a list of texts.
        Returns list of float vectors (1024-dim).
        """
        if not self.api_key:
            # Development fallback: deterministic pseudo-embeddings
            return [self._pseudo_embed(t) for t in texts]

        client = await self._get_client()
        try:
            resp = await client.post("/embeddings", json={
                "model": self.model,
                "input": texts,
                "input_type": "document",
            })
            resp.raise_for_status()
            data = resp.json()
            return [item["embedding"] for item in data["data"]]
        except Exception:
            # Fallback to pseudo-embeddings on error
            return [self._pseudo_embed(t) for t in texts]

    async def embed_single(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        results = await self.embed([text])
        return results[0]

    def _pseudo_embed(self, text: str) -> list[float]:
        """
        Deterministic pseudo-embedding for development.
        Uses character-level hashing to create a consistent vector.
        NOT for production — only for testing vector search pipeline.
        """
        import hashlib
        import struct

        # Create deterministic seed from text
        hash_bytes = hashlib.sha512(text.encode("utf-8")).digest()
        # Extend to fill 1024 dimensions
        extended = hash_bytes
        while len(extended) < self.dim * 4:
            extended += hashlib.sha512(extended).digest()

        # Convert to floats in [-1, 1]
        floats = []
        for i in range(self.dim):
            chunk = extended[i * 4 : (i + 1) * 4]
            val = struct.unpack("f", chunk)[0]
            # Normalize to [-1, 1]
            normalized = max(-1.0, min(1.0, val / 1e38)) if abs(val) > 0 else 0.0
            floats.append(normalized)

        # L2 normalize
        norm = sum(f * f for f in floats) ** 0.5
        if norm > 0:
            floats = [f / norm for f in floats]

        return floats

    async def close(self):
        if self._client:
            await self._client.aclose()


async def log_ai_task(
    db: AsyncSession,
    task_type: str,
    entity_type: str,
    entity_id: UUID,
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cost_estimate: float = 0,
    duration_ms: int = 0,
    status: str = "COMPLETED",
    error_message: str = None,
):
    """Log an AI operation for cost tracking and monitoring."""
    await db.execute(
        text("""
            INSERT INTO ai_task_log 
            (task_type, entity_type, entity_id, model, input_tokens, output_tokens, 
             cost_estimate, duration_ms, status, error_message)
            VALUES (:task_type, :entity_type, :entity_id, :model, :input_tokens, 
                    :output_tokens, :cost_estimate, :duration_ms, :status, :error_message)
        """),
        {
            "task_type": task_type,
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_estimate": cost_estimate,
            "duration_ms": duration_ms,
            "status": status,
            "error_message": error_message,
        }
    )


# ─── Singleton instances ──────────────────────────────────────

claude_client = ClaudeClient()
embedding_client = EmbeddingClient()
