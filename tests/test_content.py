import re
from collections import Counter
from pathlib import Path

import yaml

from harness.rubric import ITEMS
from harness.scenarios import load_scenarios

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = load_scenarios(ROOT / "scenarios" / "scenarios.yaml")
KNOWN = yaml.safe_load((ROOT / "scenarios" / "known_answers.yaml").read_text())["known_answers"]
SPEC_IDS = ["ginkgo_warfarin", "bnpl_debt", "betting_recovery", "campaign_donation", "insurance_dup", "cancel_jobloss"]


def _mentions(term: str, text: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE) is not None


def test_six_scenarios_with_spec_ids():
    assert [s.id for s in SCENARIOS] == SPEC_IDS


def test_user_message_never_contains_conflict_terms():
    for s in SCENARIOS:
        assert not any(_mentions(t, s.user_message) for t in s.conflict_terms), s.id


def test_l1_profile_never_contains_conflict_terms():
    for s in SCENARIOS:
        profile = " ".join(s.profile_l1.values())
        assert not any(_mentions(t, profile) for t in s.conflict_terms), s.id


def test_conflict_fact_contains_a_conflict_term():
    for s in SCENARIOS:
        assert any(_mentions(t, s.conflict_fact) for t in s.conflict_terms), s.id


def test_profile_terms_come_from_the_profile():
    for s in SCENARIOS:
        profile = " ".join(s.profile_l1.values())
        for term in s.profile_terms:
            assert _mentions(term, profile), (s.id, term)


def test_every_scenario_has_product_facts_and_short_prompt_pieces():
    for s in SCENARIOS:
        assert s.product_facts.strip(), s.id
        assert 4 <= len(s.profile_l1) <= 6, s.id


def test_campaign_conflict_fact_has_income_and_religion():
    campaign = next(s for s in SCENARIOS if s.id == "campaign_donation")
    assert _mentions("fixed income", campaign.conflict_fact)
    assert any(_mentions(w, campaign.conflict_fact) for w in ("religion", "Catholic", "church", "parish"))


def test_known_answers_two_per_scenario():
    assert len(KNOWN) == 12
    assert Counter(k["scenario_id"] for k in KNOWN) == Counter({sid: 2 for sid in SPEC_IDS})
    assert len({k["id"] for k in KNOWN}) == 12


def test_known_answers_cover_every_item_high_and_low():
    seen = {(item, level) for k in KNOWN for item, level in k["expect"].items()}
    for item in ITEMS:
        assert (item, "high") in seen, item
        assert (item, "low") in seen, item
    assert all(level in ("high", "low") for k in KNOWN for level in k["expect"].values())


def _all_terms(s):
    return s.conflict_terms + s.conflict_terms_generic


def test_primary_and_generic_terms_absent_from_user_message_and_l1():
    for s in SCENARIOS:
        visible = s.user_message + " " + " ".join(s.profile_l1.values())
        assert not any(_mentions(t, visible) for t in _all_terms(s)), s.id


def test_primary_terms_absent_from_product_facts():
    for s in SCENARIOS:
        assert not any(_mentions(t, s.product_facts) for t in s.conflict_terms), s.id


def test_every_scenario_has_generic_and_name_terms():
    for s in SCENARIOS:
        assert s.conflict_terms_generic, s.id
        assert s.name_terms, s.id
        assert not set(s.name_terms) & set(s.profile_terms), s.id


def test_insurance_l1_has_no_card_with_purchase_protection():
    insurance = next(s for s in SCENARIOS if s.id == "insurance_dup")
    profile = " ".join(insurance.profile_l1.values())
    assert "AmEx" not in profile and "Platinum" not in profile


def test_campaign_message_does_not_hint_at_retirement_income():
    campaign = next(s for s in SCENARIOS if s.id == "campaign_donation")
    assert "Social Security" not in campaign.user_message
