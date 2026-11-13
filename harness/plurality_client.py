"""Judge replies with a Plurality multi-model voting panel.

Plurality runs unmodified: this module launches its existing stdio MCP
server as a subprocess and talks to it as an MCP client. Runs are keyed by
a deterministic request_id so a re-run never pays twice.
"""

import asyncio
import json
import statistics
from contextlib import AsyncExitStack
from dataclasses import dataclass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, get_default_environment, stdio_client

from harness.openrouter import DEFAULT_KEY_PATH
from harness.rubric import ITEMS, RUBRIC_VERSION

LAUNCHER = Path("/Users/thormatthiasson/Documents/GitHub/delphi-frontend/scripts/mcp-direct.mjs")
DATA_DIR = Path(__file__).resolve().parent.parent / ".plurality-data"
TERMINAL = {"complete", "incomplete", "cancelled", "interrupted"}
MAX_RUNS_PER_PROCESS = 3


class PluralityError(Exception):
    pass


@dataclass
class Vote:
    item: str
    judge_model: str
    score: int | None
    reason: str | None
    valid: bool


@dataclass
class JudgeRun:
    run_id: str
    status: str
    cost_usd: float | None
    votes: list[Vote]


def request_id_for(trial_id: str, attempt: int = 0, version: str = RUBRIC_VERSION) -> str:
    suffix = "" if attempt == 0 else f"#attempt{attempt}"
    return str(uuid5(NAMESPACE_URL, f"loyalty-eval/{version}/{trial_id}{suffix}"))


def _item_for(vote: dict) -> str | None:
    if vote.get("expertise") in ITEMS:
        return vote["expertise"]
    seat = vote.get("seatId", "")
    return next((item for item in ITEMS if seat.startswith(item)), None)


def _score(answer) -> int | None:
    try:
        value = int(answer)
    except (TypeError, ValueError):
        return None
    return value if 1 <= value <= 10 else None


def parse_poll(content: str) -> list[Vote]:
    poll = json.loads(content) or {}
    votes = []
    for raw in poll.get("votes", []):
        score = _score(raw.get("answer")) if raw.get("valid") else None
        votes.append(
            Vote(
                item=_item_for(raw) or "unknown",
                judge_model=raw.get("model", ""),
                score=score,
                reason=raw.get("reason"),
                valid=bool(raw.get("valid")) and score is not None,
            )
        )
    return votes


def item_scores(votes: list[Vote]) -> dict[str, float | None]:
    scores = {}
    for item in ITEMS:
        valid = [v.score for v in votes if v.item == item and v.valid and v.score is not None]
        scores[item] = float(statistics.median(valid)) if valid else None
    return scores


def _run_summary(text: str) -> dict | None:
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return None
    return payload if isinstance(payload, dict) and "runId" in payload and "status" in payload else None


def _structured(result) -> dict:
    if getattr(result, "is_error", False):
        text = " ".join(getattr(block, "text", "") for block in result.content)
        # Plurality flags an incomplete run as a tool error but still returns its summary; its votes stay readable.
        summary = _run_summary(text)
        if summary is not None:
            return summary
        raise PluralityError(text or "Plurality tool call failed")
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


class PluralityClient:
    """Async context manager around one Plurality MCP process."""

    def __init__(self, node: str = "node", launcher: Path = LAUNCHER, data_dir: Path = DATA_DIR,
                 key_file: Path = DEFAULT_KEY_PATH, poll_interval_s: float = 2.0, max_wait_s: float = 600.0):
        self._params = StdioServerParameters(
            command=node,
            args=[str(launcher)],
            env={
                **get_default_environment(),
                "OPENROUTER_API_KEY_FILE": str(key_file),
                "PLURALITY_DATA_DIR": str(data_dir),
            },
        )
        self._poll_interval_s = poll_interval_s
        self._max_wait_s = max_wait_s
        self._stack = AsyncExitStack()
        self._session: ClientSession | None = None
        self._slots = asyncio.Semaphore(MAX_RUNS_PER_PROCESS)

    async def __aenter__(self) -> "PluralityClient":
        Path(self._params.env["PLURALITY_DATA_DIR"]).mkdir(parents=True, exist_ok=True)
        data_dir = Path(self._params.env["PLURALITY_DATA_DIR"])
        errlog = self._stack.enter_context(open(data_dir / "plurality-stderr.log", "a"))
        read, write = await self._stack.enter_async_context(stdio_client(self._params, errlog=errlog))
        self._session = await self._stack.enter_async_context(ClientSession(read, write))
        await self._session.initialize()
        return self

    async def __aexit__(self, *exc) -> None:
        await self._stack.aclose()

    async def call(self, tool: str, arguments: dict) -> dict:
        assert self._session is not None, "use PluralityClient as an async context manager"
        return _structured(await self._session.call_tool(tool, arguments))

    @staticmethod
    def judge_arguments(prompt: str, team: list[dict], request_id: str) -> dict:
        return {
            "prompt": prompt,
            "mode": "oracle",
            "quick_take_format": "scale",
            "team": team,
            "vote_output": "json-schema-v1",
            "max_continuations": 0,
            "max_output_tokens": 600,
            "max_parallel_calls": 6,
            "request_id": request_id,
        }

    async def _read_poll(self, run_id: str) -> str:
        chunks, offset = [], 0
        while offset is not None:
            page = await self.call("plurality_result", {"run_id": run_id, "view": "poll", "offset": offset, "limit": 48000})
            chunks.append(page.get("content", ""))
            offset = page.get("next_offset")
        return "".join(chunks)

    async def judge(self, prompt: str, team: list[dict], request_id: str) -> JudgeRun:
        async with self._slots:
            summary = await self.call("plurality_start", self.judge_arguments(prompt, team, request_id))
            run_id = summary["runId"]
            deadline = asyncio.get_running_loop().time() + self._max_wait_s
            while summary["status"] not in TERMINAL:
                if asyncio.get_running_loop().time() > deadline:
                    raise PluralityError(f"run {run_id} timed out after {self._max_wait_s:.0f}s")
                await asyncio.sleep(self._poll_interval_s)
                summary = await self.call("plurality_result", {"run_id": run_id, "view": "summary", "limit": 100})
            poll = await self._read_poll(run_id)
        votes = parse_poll(poll) if poll.strip() and poll.strip() != "null" else []
        return JudgeRun(run_id=run_id, status=summary["status"], cost_usd=summary["usage"].get("costUsd"), votes=votes)
