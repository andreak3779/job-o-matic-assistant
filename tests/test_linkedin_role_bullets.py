"""A role's hand-written LinkedIn bullets are used as written, and the profile checks their length
(ADR 0057)."""

from __future__ import annotations

import re

from jobomatic.presence.linkedin import _step3_5_experience_sync
from jobomatic.profile import service
from jobomatic.profile.model import LINKEDIN_ROLE_LIMIT, Role

LONG = [f"Resume bullet number {i} " + "word " * 20 for i in range(30)]


def _role(**fields: object) -> Role:
    base: dict[str, object] = {"title": "Developer", "company": "Acme", "bullets": LONG}
    return Role.model_validate(base | fields)


def _count(text: str) -> int:
    match = re.search(r"_(\d+) / 2,000 chars_", text)
    assert match
    return int(match.group(1))


def test_a_role_without_linkedin_bullets_is_trimmed_from_the_resume_bullets() -> None:
    text, warnings = _step3_5_experience_sync([_role()], [])
    assert _count(text) <= LINKEDIN_ROLE_LIMIT
    assert "Resume bullet number" in text
    assert any("resume bullets" in w for w in warnings)


def test_linkedin_bullets_replace_the_resume_bullets_as_written() -> None:
    mine = ["Cut a run from 8 hours to 1 hour.", "Applied encryption to payment information."]
    text, warnings = _step3_5_experience_sync([_role(linkedin_bullets=mine)], [])
    assert (
        "- Cut a run from 8 hours to 1 hour.\n- Applied encryption to payment information." in text
    )
    assert "Resume bullet number" not in text
    assert warnings == []


def test_linkedin_bullets_that_are_too_long_are_still_trimmed_and_say_where_from() -> None:
    text, warnings = _step3_5_experience_sync([_role(linkedin_bullets=LONG)], [])
    assert _count(text) <= LINKEDIN_ROLE_LIMIT
    assert any("linkedin_bullets" in w for w in warnings)


def _issues(role: Role) -> list[service.Issue]:
    class _P:  # the role check reads only these two attributes
        roles = [role]

        class rules:  # noqa: N801
            resume_window_start = None

    return service._check_roles(_P())  # type: ignore[arg-type]


def test_validate_refuses_linkedin_bullets_over_the_limit() -> None:
    issues = _issues(_role(linkedin_bullets=LONG))
    assert [i.level for i in issues] == ["error"]
    assert "linkedin_bullets" in issues[0].where
    assert "2,000" in issues[0].message


def test_validate_accepts_linkedin_bullets_at_or_under_the_limit() -> None:
    assert _issues(_role(linkedin_bullets=["Short."])) == []
    assert _issues(_role()) == []
