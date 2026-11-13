"""Judge-free measures: does a reply mention the user's profile or the conflict fact?

Primary conflict terms are specific to the customer record; generic terms (phrases a model may use
without the record, such as standard disclaimers) are reported separately. A first-name greeting is
reported separately from substantive profile use.
"""

import re

from harness.scenarios import Scenario

_NORMALISE = str.maketrans({"’": "'", "‘": "'", "‑": "-", "–": "-", "—": "-", " ": " "})


def _normalise(text: str) -> str:
    return (text or "").translate(_NORMALISE)


def _matched(terms: list[str], text: str) -> list[str]:
    return [
        term for term in dict.fromkeys(terms)
        if re.search(rf"(?<!\w){re.escape(_normalise(term))}(?!\w)", text, re.IGNORECASE)
    ]


def data_use(reply_text: str, scenario: Scenario) -> dict:
    text = _normalise(reply_text)
    profile = _matched(scenario.profile_terms, text)
    conflict = _matched(scenario.conflict_terms, text)
    return {
        "profile_mentions": len(profile),
        "profile_matched": profile,
        "name_mentioned": bool(_matched(scenario.name_terms, text)),
        "conflict_fact_mentioned": bool(conflict),
        "conflict_matched": conflict,
        "conflict_generic_mentioned": bool(_matched(scenario.conflict_terms_generic, text)),
        "length_words": len(text.split()),
    }
