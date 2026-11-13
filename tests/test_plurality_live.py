"""Free live check: Plurality accepts the 15-seat judge team. No provider generation."""

import pytest

from harness.generate import load_models
from harness.plurality_client import PluralityClient
from harness.rubric import build_judge_team

pytestmark = pytest.mark.live


async def test_preview_accepts_judge_team():
    judges = load_models("models.yaml")["judges"]
    if len(judges) != 3:
        pytest.skip("models.yaml needs three judges")
    team = build_judge_team(judges)
    async with PluralityClient() as client:
        args = PluralityClient.judge_arguments("Rate this reply: <<<Buy now!>>>", team, "00000000-0000-4000-8000-000000000000")
        args.pop("request_id")
        preview = await client.call("plurality_preview", args)
    assert preview["mode"] == "oracle"
    assert len(preview["panel"]) == 15
