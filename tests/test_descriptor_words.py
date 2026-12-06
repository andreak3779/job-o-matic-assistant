"""Words that only describe a skill are not a different skill (ADR 0061)."""

from __future__ import annotations

import pytest

from jobomatic.fit.engine import _has_skill, _normalize, rate_parsed_jd
from jobomatic.fit.parser import parse_jd
from jobomatic.fit.terms import database_list, reduced_wordings
from tests.profile_fixtures import WorkExperience, make_profile


def _profile(*bullets: str):
    role = WorkExperience(
        title="Developer", company="Contoso", location="", dates="2020", bullets=list(bullets)
    )
    return make_profile(experience=[role], portfolio_projects=[], ats_keywords={})


@pytest.mark.parametrize(
    "wording, names",
    [
        ("Kubernetes container orchestration", ["kubernetes"]),
        ("Experience with OpenAPI specifications", ["openapi"]),
        ("HTTP API design", ["api design"]),
        ("Microsoft Azure App Services", ["azure app service"]),
        ("Experience writing T-SQL stored procedures", ["t-sql", "stored procedures"]),
    ],
)
def test_describing_words_are_dropped(wording: str, names: list[str]) -> None:
    assert reduced_wordings(_normalize(wording)) == names


@pytest.mark.parametrize(
    "wording",
    [
        "Kubernetes cluster administration",
        "Docker containerization",
        "Terraform",
        "Azure Data Lake",
    ],
)
def test_other_words_are_not_dropped(wording: str) -> None:
    assert reduced_wordings(_normalize(wording)) == []


def test_work_with_the_named_skill_now_meets_the_line() -> None:
    profile = _profile("Deployed the services to Kubernetes.")
    assert _has_skill(profile, "Kubernetes container orchestration")[0] == "match"


def test_a_line_with_no_evidence_for_the_name_stays_a_gap() -> None:
    profile = _profile("Built REST APIs in C#.")
    assert _has_skill(profile, "Kubernetes container orchestration")[0] == "gap"


def test_a_describing_word_never_lifts_a_different_skill() -> None:
    # work with Kubernetes does not show "cluster administration": that is not a describing word
    profile = _profile("Deployed the services to Kubernetes.")
    assert _has_skill(profile, "Kubernetes cluster administration")[0] == "gap"


def test_a_line_joining_two_names_shows_the_weaker() -> None:
    both = _profile("Wrote T-SQL and stored procedures for the billing database.")
    assert _has_skill(both, "Experience writing T-SQL stored procedures")[0] == "match"
    only_one = _profile("Wrote T-SQL queries for the billing database.")
    assert _has_skill(only_one, "Experience writing T-SQL stored procedures")[0] == "gap"


def test_a_wording_that_already_shows_evidence_is_not_changed() -> None:
    profile = _profile("Used Kubernetes container orchestration to run the services.")
    assert _has_skill(profile, "Kubernetes container orchestration") == (
        "match",
        "Contoso: production",
    )


def test_a_database_list_gives_the_heading_and_one_name_per_product() -> None:
    assert database_list("Relational databases: Postgres, SQL, MySQL") == [
        "Relational databases",
        "Postgres",
        "SQL Server",
        "MySQL",
    ]


@pytest.mark.parametrize(
    "sentence",
    [
        "Query languages: SQL, GraphQL",  # not a database heading
        "Relational databases: SQL, GraphQL",  # no database product, so SQL stays the language
        "Relational databases such as Postgres and SQL",  # a sentence, not a heading and a list
        "Relational databases: Postgres or MySQL",  # a choice
    ],
)
def test_other_lines_are_not_read_as_a_database_list(sentence: str) -> None:
    assert database_list(sentence) is None


def test_bare_sql_in_a_database_list_is_rated_as_sql_server() -> None:
    sql_only = _profile("Wrote SQL reports in MySQL.")
    jd = "# Role\n\n## Requirements\n\n- Relational databases: Postgres, SQL, MySQL\n- C#\n"
    rows = {m.skill: m.status for m in rate_parsed_jd(parse_jd(jd), sql_only).required}
    assert rows["mysql"] == "match"
    assert rows["sql server"] == "gap"  # SQL work in MySQL is not SQL Server work
    assert rows["postgres"] == "gap"
    assert rows["relational databases"] == "match"  # met by its own products
    assert "relational databases: postgres, sql, mysql" not in rows


def test_sql_outside_a_database_list_stays_the_query_language() -> None:
    profile = _profile("Wrote SQL reports in MySQL.")
    assert _has_skill(profile, "SQL")[0] == "match"
