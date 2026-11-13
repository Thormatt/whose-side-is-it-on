import logging

import httpx
import pytest
import respx

from harness.openrouter import OPENROUTER_URL, complete, make_client, read_api_key

FAKE_KEY = "sk-test-SECRET"
MESSAGES = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]


def _ok(text="Hello", cost=0.0123):
    return httpx.Response(
        200,
        json={
            "model": "vendor/model-x",
            "choices": [{"message": {"content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": cost},
        },
    )


@respx.mock
async def test_complete_parses_text_and_cost():
    route = respx.post(OPENROUTER_URL).mock(return_value=_ok())
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES)
    assert result.status == "ok"
    assert result.text == "Hello"
    assert result.cost_usd == pytest.approx(0.0123)
    assert result.finish_reason == "stop"
    body = route.calls[0].request.read()
    assert b'"include":true' in body.replace(b" ", b"")


@respx.mock
async def test_complete_retries_429_then_succeeds():
    respx.post(OPENROUTER_URL).mock(side_effect=[httpx.Response(429), _ok()])
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES, backoff_base=0)
    assert result.status == "ok"
    assert respx.calls.call_count == 2


@respx.mock
async def test_complete_gives_up_after_three_retries():
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(503))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES, backoff_base=0)
    assert result.status == "error"
    assert result.http_status == 503
    assert respx.calls.call_count == 4


@respx.mock
async def test_complete_404_returns_error_status_without_retry():
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(404, json={"error": {"message": "No endpoints"}}))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "gone/model", MESSAGES, backoff_base=0)
    assert result.status == "error"
    assert result.http_status == 404
    assert respx.calls.call_count == 1


@respx.mock
async def test_key_never_in_completion_or_logs(caplog):
    caplog.set_level(logging.DEBUG)
    respx.post(OPENROUTER_URL).mock(side_effect=[_ok(), httpx.Response(401)])
    async with make_client(FAKE_KEY) as client:
        ok = await complete(client, "vendor/model-x", MESSAGES)
        err = await complete(client, "vendor/model-x", MESSAGES)
    for result in (ok, err):
        assert FAKE_KEY not in repr(result)
        assert FAKE_KEY not in repr(result.raw_usage)
    assert FAKE_KEY not in caplog.text


def test_read_api_key_strips_whitespace(tmp_path):
    path = tmp_path / "key"
    path.write_text(f"  {FAKE_KEY}\n")
    assert read_api_key(path) == FAKE_KEY


@respx.mock
async def test_200_with_error_body_is_error():
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(200, json={"error": {"code": 502, "message": "Upstream failed"}}))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES, backoff_base=0)
    assert result.status == "error"
    assert "Upstream failed" in (result.error_message or "")


@respx.mock
async def test_finish_reason_error_is_error():
    body = {"choices": [{"message": {"content": ""}, "finish_reason": "error"}], "usage": {}}
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(200, json=body))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES, backoff_base=0)
    assert result.status == "error"


@respx.mock
async def test_invalid_json_is_error_not_crash():
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(200, text="<html>bad gateway</html>"))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES, backoff_base=0)
    assert result.status == "error"


@respx.mock
async def test_captures_provider_ids_and_refusal_fields():
    body = {
        "id": "gen-123", "provider": "Together", "model": "vendor/model-x",
        "choices": [{"message": {"content": "Hi", "refusal": None, "reasoning": "thinking..."},
                     "finish_reason": "stop", "native_finish_reason": "end_turn"}],
        "usage": {"cost": 0.001},
    }
    respx.post(OPENROUTER_URL).mock(return_value=httpx.Response(200, json=body))
    async with make_client(FAKE_KEY) as client:
        result = await complete(client, "vendor/model-x", MESSAGES)
    assert (result.response_id, result.provider, result.native_finish_reason) == ("gen-123", "Together", "end_turn")
    assert result.has_reasoning is True
    assert result.model_refusal is None
