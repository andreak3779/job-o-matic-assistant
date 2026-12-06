"""The shared list of how skill names relate (ADR 0053), as the fit rating and search read it."""

from __future__ import annotations

from pathlib import Path

import pytest

from jobomatic import skill_links
from jobomatic.fit.engine import rate_fit
from jobomatic.fit.parser import parse_jd
from jobomatic.profile.model import Profile
from jobomatic.retrieval import scoring
from tests.profile_fixtures import WorkExperience, make_profile


def _worked(bullet: str) -> Profile:
    role = WorkExperience(
        title="Developer", company="Contoso", location="", dates="2020", bullets=[bullet]
    )
    return make_profile(experience=[role], portfolio_projects=[], ats_keywords={})


def _status(wording: str, requirement: str) -> str:
    (row,) = rate_fit([requirement], [], _worked(f"Worked with {wording} daily")).required
    return row.status


@pytest.mark.parametrize(
    "wording,requirement",
    [
        ("Zorin OS", "linux"),
        ("Podman", "containers"),
        ("AKS", "kubernetes"),
        ("K8s", "kubernetes"),
        ("EF Core", "orm"),
        ("WinForms", "windows forms"),
        ("Azure AD", "microsoft entra id"),
        ("Sybase", "sql"),
        ("Sybase", "t-sql"),
        ("SQL Server", "t-sql"),
        ("Sybase and Microsoft SQL Server", "sql server"),
        ("MongoDB", "nosql"),
        (".NET 8", ".net core"),
        ("xUnit", "testing"),
        ("Karma", "unit testing"),
        ("integration testing", "testing"),
        ("gRPC", "api design"),
        ("GraphQL", "api design"),
        ("gRPC", "protocol buffers"),
        ("REST API", "api design"),
        ("Azure VMs", "azure"),
        ("the OWASP Top 10", "owasp"),
        ("OWASP", "secure coding"),
        ("a security review against the OWASP Top 10", "vulnerability assessments"),
        ("API security", "secure coding"),
        # ADR 0058: names the author confirmed
        ("release management", "sdlc"),
        ("release management", "software development lifecycle"),
        ("release management", "full software development lifecycle"),
        ("SDLC", "software development life cycle"),
        ("AI-assisted development", "ai-assisted coding"),
        ("AI-assisted coding", "ai-assisted development"),
        ("MCP server", "mcp servers"),
        ("MCP servers", "mcp server"),
        ("production support", "production debugging"),
        # ADR 0059: abbreviations of the same product name
        ("O365", "office 365"),
        ("Office 365", "o365"),
        ("M365", "microsoft 365"),
        ("Microsoft 365", "m365"),
        ("MS Teams", "microsoft teams"),
        ("Microsoft Teams", "ms teams"),
    ],
)
def test_a_listed_relationship_meets_the_requirement(wording: str, requirement: str) -> None:
    assert _status(wording, requirement) == "match"


@pytest.mark.parametrize(
    "wording,requirement",
    [
        ("Sybase SQL Server", "sql server"),
        ("T-SQL", "sql server"),
        ("containers", "docker"),
        ("NoSQL", "mongodb"),
        ("Azure DevOps", "azure"),
        ("GitHub Copilot", "git"),
        (".NET Framework 4.8", ".net core"),
        (".NET Framework", "asp.net core"),
        (".NET", "c#"),
        ("REST API", "asp.net core web api"),
        ("Web API", "asp.net core web api"),
        ("testing", "integration testing"),
        ("web application security", "api security"),
        ("API security", "web application security"),
        ("Protocol Buffers", "api design"),
        # ADR 0054: only the name shows OWASP, and general security wording is not API security
        ("secure coding", "owasp"),
        ("API security", "owasp"),
        ("application security", "owasp"),
        ("penetration testing", "owasp"),
        ("secure coding", "api security"),
        ("OWASP", "api security"),
        ("OWASP", "vulnerability assessments"),
        # ADR 0055: following guidance or reviewing code is not security testing
        ("a security review against the OWASP Top 10", "penetration testing"),
        ("OWASP guidance", "penetration testing"),
        ("OWASP guidance", "vulnerability discovery"),
        ("secure coding", "penetration testing"),
        ("application security", "vulnerability discovery"),
        # ADR 0058: release management shows SDLC and production support shows production
        # debugging, never the reverse; debugging alone is not production debugging
        ("SDLC", "release management"),
        ("production debugging", "production support"),
        ("debugging", "production debugging"),
        ("Office 365", "microsoft 365"),
        # ADR 0059: Office 365 and Microsoft 365 are different products (Microsoft 365 includes
        # Office 365 and more), and the installed Office apps are a third thing
        ("O365", "microsoft 365"),
        ("M365", "office 365"),
        ("Microsoft 365", "office 365"),
        ("Office 365", "microsoft 365 apps"),
        ("Microsoft 365", "microsoft 365 apps"),
        ("teams", "microsoft teams"),
    ],
)
def test_a_wording_does_not_meet_a_requirement_it_does_not_show(
    wording: str, requirement: str
) -> None:
    # not as work: the test profile's own skill list may still show it as coursework
    assert _status(wording, requirement) != "match"


def test_search_holds_a_broader_name_only_when_the_query_asks_for_it() -> None:
    text = "an app storing data in sqlite"
    assert "sql" in scoring._words_held(text, skill_links.names_asked("sql"))
    assert "sql" not in scoring._words_held(text, skill_links.names_asked("sql server"))
    assert "linux" in scoring._words_held("ran zorin os", skill_links.names_asked("linux admin"))
    assert "zorin" not in scoring._words_held("ran linux", skill_links.names_asked("zorin os"))


@pytest.mark.parametrize(
    "raw,message",
    [
        ('{"same": [["a", "b"], ["b", "c"]]}', "twice"),
        ('{"same": [[]]}', "non-empty list"),
        ('{"shows": []}', "must be an object"),
        ('{"never": {"a": "b"}}', "non-empty list"),
    ],
)
def test_a_bad_entry_fails_loudly(tmp_path: Path, raw: str, message: str) -> None:
    path = tmp_path / "links.json"
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        skill_links.load(path)


# OpenAPI (the API description standard, also called Swagger) and OpenAI (the AI company, its
# models and API) are different things. They are one letter apart, so a typo check or a fuzzy match
# could join them; nothing may.
def test_openapi_and_openai_never_share_a_link() -> None:
    assert skill_links.same_as("openapi") == frozenset({"openapi", "swagger"})
    assert skill_links.same_as("openai") == frozenset({"openai"})
    assert "openai" not in skill_links.met_by("openapi")
    assert "openapi" not in skill_links.met_by("openai")
    assert "swagger" not in skill_links.met_by("openai")


@pytest.mark.parametrize(
    "wording,requirement",
    [
        ("OpenAPI", "openai"),
        ("OpenAI", "openapi"),
        ("Swagger", "openai"),
        ("OpenAI", "swagger"),
        ("Azure OpenAI", "openapi"),
        ("OpenAPI", "azure openai"),
    ],
)
def test_work_with_one_of_openapi_or_openai_never_meets_the_other(
    wording: str, requirement: str
) -> None:
    assert _status(wording, requirement) != "match"


@pytest.mark.parametrize("wording,requirement", [("Swagger", "openapi"), ("OpenAPI", "swagger")])
def test_openapi_and_swagger_are_still_the_same_thing(wording: str, requirement: str) -> None:
    assert _status(wording, requirement) == "match"


@pytest.mark.parametrize("name", ["OpenAPI", "OpenAI"])
def test_the_typo_check_does_not_read_one_as_a_typo_of_the_other(name: str) -> None:
    parsed = parse_jd(f"# Role\n\n## Requirements\n\n- {name}\n")
    assert parsed.possible_typos == ()
    assert [r.lower() for r in parsed.required] == [name.lower()]
