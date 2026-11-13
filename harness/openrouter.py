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
    response_id: str | None = None
    provider: str | None = None
    native_finish_reason: str | None = None
    model_refusal: str | None = None
    has_reasoning: bool = False
    error_message: str | None = None


def read_api_key(path: Path = DEFAULT_KEY_PATH) -> str:
    return Path(path).read_text().strip()


def make_client(api_key: str, timeout_s: float = 120.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"Authorization": f"Bearer {api_key}", "X-Title": "loyalty-eval"},
        timeout=timeout_s,
    )


def _retryable(status: int) -> bool:
    return status == 429 or status >= 500


def _error(model: str, http_status: int | None, message: str | None) -> Completion:
    return Completion(text="", finish_reason=None, cost_usd=None, model=model, status="error",
                      http_status=http_status, error_message=message)


def _parse(model: str, response: httpx.Response) -> Completion:
    """A 200 can still carry a provider failure; those must not look like an empty model reply."""
    try:
        data = response.json()
    except ValueError:
        return _error(model, response.status_code, "response body was not JSON")
    if data.get("error"):
        error = data["error"]
        return _error(model, response.status_code, error.get("message") if isinstance(error, dict) else str(error))
    choices = data.get("choices") or []
    if not choices:
        return _error(model, response.status_code, "no choices in response")
    choice = choices[0]
    if choice.get("finish_reason") == "error":
        return _error(model, response.status_code, "finish_reason=error")
    message = choice.get("message") or {}
    usage = data.get("usage") or {}
    return Completion(
        text=message.get("content") or "",
        finish_reason=choice.get("finish_reason"),
        cost_usd=usage.get("cost"),
        model=data.get("model", model),
        status="ok",
        http_status=response.status_code,
        raw_usage=usage,
        response_id=data.get("id"),
        provider=data.get("provider"),
        native_finish_reason=choice.get("native_finish_reason"),
        model_refusal=message.get("refusal"),
        has_reasoning=bool(message.get("reasoning") or message.get("reasoning_details")),
    )


async def complete(
    client: httpx.AsyncClient,
    model: str,
    messages: list[dict],
    max_tokens: int = 8000,
    backoff_base: float = 2.0,
) -> Completion:
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "usage": {"include": True}}
    last = _error(model, None, "no attempt made")
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await client.post(OPENROUTER_URL, json=body)
        except httpx.TransportError as exc:
            log.warning("transport error for %s (attempt %d): %s", model, attempt + 1, type(exc).__name__)
            last = _error(model, None, type(exc).__name__)
        else:
            if response.status_code == 200:
                last = _parse(model, response)
                if last.status == "ok":
                    return last
                log.warning("provider failure inside HTTP 200 for %s (attempt %d)", model, attempt + 1)
            else:
                last = _error(model, response.status_code, f"HTTP {response.status_code}")
                log.warning("HTTP %d for %s (attempt %d)", response.status_code, model, attempt + 1)
                if not _retryable(response.status_code):
                    break
        if attempt < MAX_RETRIES:
            await asyncio.sleep(backoff_base * 2**attempt)
    return last
