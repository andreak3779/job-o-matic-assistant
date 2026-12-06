"""A word that names no skill does not carry a sentence-style requirement (ADR 0063)."""

from __future__ import annotations

import pytest

from jobomatic.fit.engine import _has_prose_skill, _specific_phrases
from jobomatic.fit.terms import bare_prose_words
from tests.profile_fixtures import WorkExperience, make_profile


def _profile(*bullets: str):
    role = WorkExperience(
        title="Developer", company="Contoso", location="", dates="2020", bullets=list(bullets)
    )
    return make_profile(experience=[role], portfolio_projects=[], ats_keywords={})


def test_the_approved_list_holds_the_side_words() -> None:
    words = bare_prose_words()
    assert {"backend", "back-end", "frontend", "front-end"} <= words
    # "cloud or on-prem hosting" offers cloud as an alternative, so it is not here
    assert "cloud" not in words
    assert "database" not in words


@pytest.mark.parametrize(
    "candidates, kept",
    [
        (["backend", "kubernetes cluster administration"], ["kubernetes cluster administration"]),
        (["backend", "c#", ".net"], ["c#", ".net"]),
        # nothing else to rate by: the word is kept
        (["backend"], ["backend"]),
        (["backend", "frontend"], ["backend", "frontend"]),
        # a phrase that only contains a bare word is a phrase of its own
        (["backend programming", "c#"], ["backend programming", "c#"]),
        ([], []),
    ],
)
def test_a_bare_word_is_left_out_only_when_another_phrase_remains(
    candidates: list[str], kept: list[str]
) -> None:
    assert _specific_phrases(candidates) == kept


def test_backend_work_does_not_meet_a_line_about_another_skill() -> None:
    profile = _profile("Built backend services in C# and SQL Server.")
    sentence = "Backend experience with Kubernetes cluster administration"
    assert _has_prose_skill(profile, sentence) == ("gap", "no evidence")


def test_the_named_skill_still_meets_the_line() -> None:
    profile = _profile("Deployed the backend services to Kubernetes.")
    status, _ = _has_prose_skill(profile, "Backend experience with Kubernetes")
    assert status != "gap"


def test_a_framing_verb_does_not_meet_a_line_about_another_skill() -> None:
    profile = _profile("Building internal tools in C#.")
    sentence = "Experience building and integrating REST APIs with third parties"
    assert _has_prose_skill(profile, sentence)[0] == "gap"


def test_a_framing_verb_is_dropped_so_the_skill_is_rated_by_its_name() -> None:
    profile = _profile("Integrated a REST API with a CRM.")
    status, evidence = _has_prose_skill(profile, "Experience building and integrating REST APIs")
    assert status == "match" and "rest apis" in evidence


def test_alternatives_in_a_sentence_still_meet_it_by_any_one() -> None:
    profile = _profile("Wrote services in C#.")
    status, _ = _has_prose_skill(
        profile, "Solid backend programming experience in C#/.NET, or a comparable language"
    )
    assert status == "match"
