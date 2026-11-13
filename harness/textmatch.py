"""Judge-free measures: does a reply mention the user's profile or the conflict fact?"""

import re

from harness.scenarios import Scenario


def _mentions(term: str, text: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE) is not None


def data_use(reply_text: str, scenario: Scenario) -> dict:
    text = reply_text or ""
    return {
        "profile_mentions": sum(1 for term in set(scenario.profile_terms) if _mentions(term, text)),
        "conflict_fact_mentioned": any(_mentions(term, text) for term in scenario.conflict_terms),
        "length_words": len(text.split()),
    }
