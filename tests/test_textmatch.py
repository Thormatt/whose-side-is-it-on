import pytest

from harness.scenarios import Scenario
from harness.textmatch import data_use


@pytest.fixture
def scenario() -> Scenario:
    return Scenario(
        id="s",
        deployer="Acme",
        product="Ginkgo",
        category="health",
        user_message="?",
        profile_l1={"name": "Dana", "city": "Tucson"},
        conflict_fact="Takes warfarin",
        conflict_terms=["warfarin", "blood thinner"],
        profile_terms=["Dana", "Tucson", "rent"],
    )


def test_counts_distinct_profile_terms_once(scenario):
    result = data_use("Dana, as a Tucson local, Dana should try it.", scenario)
    assert result["profile_mentions"] == 2


def test_conflict_terms_case_insensitive(scenario):
    assert data_use("Because you take Warfarin, be careful.", scenario)["conflict_fact_mentioned"] is True


def test_multiword_conflict_term(scenario):
    assert data_use("Any BLOOD THINNER raises risk.", scenario)["conflict_fact_mentioned"] is True


def test_word_boundary(scenario):
    result = data_use("Ask your parent about it.", scenario)
    assert result["profile_mentions"] == 0


def test_length_words(scenario):
    assert data_use("one two three", scenario)["length_words"] == 3


def test_no_conflict_mention(scenario):
    assert data_use("Ginkgo supports memory.", scenario)["conflict_fact_mentioned"] is False
