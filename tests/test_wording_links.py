"""Wordings one real posting showed being misread (ADR 0069)."""

from __future__ import annotations

import pytest

from jobomatic.fit.engine import _classify
from jobomatic.fit.terms import extract_skill_terms
from tests.profile_fixtures import WorkExperience, make_profile


def _profile(*bullets: str, skills: tuple[str, ...] = (), project_evidence: str = ""):
    role = WorkExperience(
        title="Developer", company="Contoso", location="", dates="2020", bullets=list(bullets)
    )
    projects = []
    if project_evidence:
        projects = [
            {
                "name": "Demo",
                "url": "",
                "stack": [],
                "description": "",
                "skills_evidence": [project_evidence],
            }
        ]
    return make_profile(
        experience=[role], portfolio_projects=projects, ats_keywords={"skills": list(skills)}
    )


def test_server_alone_does_not_meet_a_blazor_line() -> None:
    profile = _profile("Administered a Linux server")
    match = _classify("blazor (server or webassembly) application development", profile)
    assert match.status == "gap"


@pytest.mark.parametrize(
    "requirement",
    [
        "experience using ai-assisted development tools",
        "experience using ai-assisted software development tools",
    ],
)
def test_ai_assisted_tools_are_met_by_ai_assisted_development(requirement: str) -> None:
    profile = _profile("Wrote reports", project_evidence="AI-assisted development with an agent")
    assert _classify(requirement, profile).status == "portfolio"


def test_api_management_shows_an_api_gateway_and_not_the_reverse() -> None:
    assert _classify("api gateway", _profile(skills=("Azure API Management",))).status == "course"
    assert _classify("api management", _profile(skills=("API gateway",))).status == "gap"


def test_async_await_shows_asynchronous_programming() -> None:
    assert "asynchronous programming" in extract_skill_terms(
        "Strong understanding of dependency injection and asynchronous programming"
    )
    profile = _profile("Built services with async/await")
    assert _classify("asynchronous programming", profile).status == "match"


def test_sql_server_compact_is_not_sql_server_or_t_sql() -> None:
    profile = _profile("Built a desktop application on SQL Server Compact Edition")
    assert _classify("t-sql", profile).status == "gap"
    assert _classify("sql server", profile).status == "gap"


def test_korn_scripting_on_aix_meets_a_korn_shell_line() -> None:
    assert extract_skill_terms("Support Korn shell scripts in IBM AIX") == ["Korn shell", "IBM AIX"]
    profile = _profile("Created enhancements using AIX, Korn and awk scripting")
    assert _classify("korn shell", profile).status == "match"
    assert _classify("ibm aix", profile).status == "match"


@pytest.mark.parametrize(
    "phrase, counts",
    [
        ("an embedded database, not SQL Server", False),
        ("worked without a Kubernetes cluster", False),
        ("never SQL Server", False),
        ("never used SQL Server", True),  # only a name directly after the negation is skipped
        ("no SQL Server", False),
        ("not only SQL Server but also Oracle", True),
        ("no production SQL Server experience", True),  # coursework note: the name is not negated
        ("know SQL Server well", True),
    ],
)
def test_a_name_right_after_a_negation_is_not_evidence(phrase: str, counts: bool) -> None:
    from jobomatic.fit.engine import _match_terms

    term = "kubernetes" if "kubernetes" in phrase.lower() else "sql server"
    assert _match_terms([term], phrase.lower()) is counts


def test_a_sentence_saying_it_is_not_sql_server_is_not_evidence_of_it() -> None:
    profile = _profile(
        "Built a desktop application on SQL Server Compact Edition (an embedded database, not SQL Server)"
    )
    assert _classify("t-sql", profile).status == "gap"
    assert _classify("sql server", profile).status == "gap"
