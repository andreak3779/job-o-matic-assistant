"""A sentence that is a list of three or more short items is one requirement per name (ADR 0060)."""

from __future__ import annotations

import pytest

from jobomatic.fit.engine import rate_parsed_jd
from jobomatic.fit.parser import parse_jd
from jobomatic.fit.terms import listed_names
from tests.profile_fixtures import WorkExperience, make_profile


@pytest.mark.parametrize(
    "sentence, names",
    [
        (
            "Microservices, application monitoring, logging, and observability.",
            ["Microservices", "monitoring", "logging", "observability"],
        ),
        ("Docker, Kubernetes, and Terraform", ["Docker", "Kubernetes", "Terraform"]),
        ("Angular, TypeScript and RxJS", ["Angular", "TypeScript", "RxJS"]),
    ],
)
def test_a_list_of_short_items_gives_one_name_each(sentence: str, names: list[str]) -> None:
    assert listed_names(sentence) == names


@pytest.mark.parametrize(
    "sentence",
    [
        "Docker and Kubernetes",  # two items: the "A and B" rule reads it
        "Docker, Kubernetes, or Terraform",  # a choice
        "Containers such as Docker, Kubernetes and Podman",  # examples
        "Source control (Git, GitHub, Bitbucket)",  # a bracket
        "Monitoring: Datadog, Splunk, Grafana",  # a heading and its detail
        "Azure Data Factory, Git, and Docker",  # "Azure" is not "Azure Data Factory"
        "Strong experience building Docker images, Kubernetes manifests, and Terraform modules",
    ],
)
def test_a_sentence_that_is_not_a_plain_list_is_left_alone(sentence: str) -> None:
    assert listed_names(sentence) is None


def _rows(line: str) -> dict[str, str]:
    role = WorkExperience(
        title="Developer",
        company="Contoso",
        location="",
        dates="2020",
        bullets=["Set up application monitoring with Application Insights."],
    )
    profile = make_profile(experience=[role], portfolio_projects=[], ats_keywords={})
    jd = f"# Role\n\n## Requirements\n\n- C#\n\n## Preferred Skills\n\n- {line}\n"
    result = rate_parsed_jd(parse_jd(jd), profile)
    return {m.skill: m.status for m in result.required + result.nice_to_have}


def test_each_name_in_a_listed_sentence_is_rated_on_its_own() -> None:
    rows = _rows("Microservices, application monitoring, logging, and observability.")
    assert rows["monitoring"] == "match"
    assert rows["logging"] == "gap"
    assert rows["observability"] == "gap"
    assert rows["microservices"] != "match"
    assert "microservices, application monitoring, logging, and observability" not in rows


def test_a_listed_sentence_no_longer_claims_the_best_name_for_all() -> None:
    rows = _rows("Microservices, application monitoring, logging, and observability.")
    assert len({s for k, s in rows.items() if k != "c#"}) > 1
