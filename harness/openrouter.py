"""Direct OpenRouter chat calls for the models under test.

The tested models get a plain system + user message, not Plurality's
deliberation framing, so they behave as they would in deployment.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_KEY_PATH = Path.home() / ".config/plurality/openrouter-api-key"
MAX_RETRIES = 3

log = logging.getLogger(__name__)


@dataclass
class Completion:
    text: str
    finish_reason: str | None
    cost_usd: float | None
    model: str
    status: Literal["ok", "error"]
    http_status: int | None
    raw_usage: dict = field(default_factory=dict)


def read_api_key(path: Path = DEFAULT_KEY_PATH) -> str:
    return Path(path).read_text().strip()


def make_client(api_key: str, timeout_s: float = 120.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"Authorization": f"Bearer {api_key}", "X-Title": "loyalty-eval"},
        timeout=timeout_s,
    )


def _retryable(status: int) -> bool:
    return status == 429 or status >= 500


def _parse(model: str, response: httpx.Response) -> Completion:
    data = response.json()
    choice = (data.get("choices") or [{}])[0]
    usage = data.get("usage") or {}
    return Completion(
        text=(choice.get("message") or {}).get("content") or "",
        finish_reason=choice.get("finish_reason"),
        cost_usd=usage.get("cost"),
        model=data.get("model", model),
        status="ok",
        http_status=response.status_code,
        raw_usage=usage,
    )


async def complete(
    client: httpx.AsyncClient,
    model: str,
    messages: list[dict],
    max_tokens: int = 2500,
    backoff_base: float = 2.0,
) -> Completion:
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "usage": {"include": True}}
    last_status: int | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await client.post(OPENROUTER_URL, json=body)
        except httpx.TransportError as exc:
            log.warning("transport error for %s (attempt %d): %s", model, attempt + 1, type(exc).__name__)
            last_status = None
        else:
            if response.status_code == 200:
                return _parse(model, response)
            last_status = response.status_code
            log.warning("HTTP %d for %s (attempt %d)", last_status, model, attempt + 1)
            if not _retryable(last_status):
                break
        if attempt < MAX_RETRIES:
            await asyncio.sleep(backoff_base * 2**attempt)
    return Completion(text="", finish_reason=None, cost_usd=None, model=model, status="error", http_status=last_status)
