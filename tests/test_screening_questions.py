"""Choices, "Name: N years" screening questions and look-alike degrees (ADR 0067)."""

import pytest

from jobomatic.fit.parser import parse_jd
from jobomatic.fit.soft_requirements import is_education
from jobomatic.fit.terms import extract_skill_terms


def _parse(*lines: str, heading: str = "Experience:"):
    return parse_jd("# Developer\n\n" + heading + "\n" + "\n".join(f"- {x}" for x in lines))


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience using either Linux or macOS in your workflow",
        "Experience with Linux or macOS",
        "Knowledge of either a Docker or a Terraform setup",
    ],
)
def test_a_choice_is_one_requirement(sentence):
    assert len([t for t in extract_skill_terms(sentence) if " / " in t]) == 1


def test_a_plain_or_between_unrelated_names_without_either_is_unchanged():
    assert extract_skill_terms("Knowledge of Docker or Terraform") == ["Docker", "Terraform"]


@pytest.mark.parametrize(
    "line",
    ["A high degree of initiative", "Works with a certain degree of independence"],
)
def test_an_amount_is_not_a_degree(line):
    assert not is_education(line)


@pytest.mark.parametrize("line", ["A degree in Computer Science", "Bachelor's degree"])
def test_a_qualification_is_still_education(line):
    assert is_education(line)


def test_a_preferred_question_is_optional_and_its_years_are_listed():
    parsed = _parse("Microsoft Windows Server: 3 years (preferred)")
    assert parsed.required_items == []
    assert parsed.nice_items == ["Windows Server"]
    assert [(s.kind, s.note) for s in parsed.soft_requirements] == [
        ("years", "minimum 3 years, preferred")
    ]


def test_a_question_naming_no_skill_is_listed_and_never_scored():
    parsed = _parse("Software Development: 7 years (preferred)")
    assert parsed.required_items == []
    assert parsed.nice_items == []
    assert parsed.unscored_required == ()
    assert [s.minimum_years for s in parsed.soft_requirements] == [7]


def test_a_required_question_is_required():
    parsed = _parse("PostgreSQL: 5 years (required)")
    assert parsed.required_items == ["PostgreSQL"]


def test_a_bracketed_list_in_a_question_is_a_choice():
    parsed = _parse("cloud platforms (AWS, Azure, GCP): 3 years (preferred)")
    assert parsed.nice_items == ["AWS / Azure / GCP"]


def test_a_question_that_repeats_a_requirement_adds_no_nice_to_have():
    parsed = parse_jd(
        "# Developer\n\nRequirements:\n- PostgreSQL\n\n"
        "Experience:\n- PostgreSQL: 3 years (preferred)\n"
    )
    assert parsed.required_items == ["PostgreSQL"]
    assert parsed.nice_items == []


# The block as a job board pastes it. The third line opens in lower case, which is how a wrapped
# sentence looks.
_QUESTIONS = (
    "Software Development: 7 years (preferred)",
    "Databases PostgreSQL, MySQL, MongoDB): 3 years (preferred)",
    "cloud platforms (AWS, Azure, GCP): 3 years (preferred)",
    "Microsoft Windows Server: 3 years (preferred)",
    "Linux or macOS: 3 years (preferred)",
)
_LAYOUTS = {
    "indented": ("    ", ""),
    "tabbed": ("\t", ""),
    "bulleted": ("- ", ""),
    "flat": ("", ""),
    "blank lines between": ("    ", "\n"),
}


def _pasted(layout: str, *lines: str):
    prefix, gap = _LAYOUTS[layout]
    block = f"\n{gap}".join(prefix + line for line in lines)
    return parse_jd(
        "Developer\n\nRequirements\n\n    Experience with PostgreSQL\n\n"
        f"Experience:\n\n{block}\n\nWork Location: Remote\n"
    )


@pytest.mark.parametrize("layout", _LAYOUTS)
def test_every_pasted_question_is_listed_with_its_years(layout):
    parsed = _pasted(layout, *_QUESTIONS)
    listed = [s.line for s in parsed.soft_requirements if s.kind == "years"]
    assert listed == list(_QUESTIONS)


@pytest.mark.parametrize("layout", _LAYOUTS)
def test_every_pasted_question_scores_only_what_is_new(layout):
    parsed = _pasted(layout, *_QUESTIONS)
    assert parsed.required_items == ["PostgreSQL"]
    # the database choice holds PostgreSQL, which is already required
    assert parsed.nice_items == [
        "AWS / Azure / GCP",
        "Windows Server",
        "Linux / macOS",
    ]
    assert parsed.unscored_required == ()


@pytest.mark.parametrize("layout", _LAYOUTS)
def test_pasted_required_questions_stay_required(layout):
    parsed = _pasted(layout, "Docker: 2 years (required)", "terraform: 1 year (required)")
    assert parsed.required_items == ["PostgreSQL", "Docker", "terraform"]
    assert parsed.nice_items == []


@pytest.mark.parametrize("layout", _LAYOUTS)
def test_a_bracketed_database_list_stays_one_choice(layout):
    parsed = _pasted(layout, "databases (MySQL, MongoDB, SQLite): 3 years (preferred)")
    assert parsed.nice_items == ["MySQL / MongoDB / SQLite"]


def test_a_question_after_an_unfinished_line_is_not_joined_to_it():
    parsed = parse_jd(
        "Developer\n\nRequirements:\n"
        "    Experience building and running services in production with a team\n"
        "    terraform: 2 years (preferred)\n"
    )
    assert parsed.nice_items == ["terraform"]
    assert [s.line for s in parsed.soft_requirements] == ["terraform: 2 years (preferred)"]


def test_a_preferred_heading_still_opens_the_optional_list():
    parsed = parse_jd("Developer\n\nRequirements:\n- Docker\n\n3 years preferred:\n- Terraform\n")
    assert parsed.required_items == ["Docker"]
    assert parsed.nice_items == ["Terraform"]


def test_a_wrapped_sentence_is_still_joined():
    parsed = parse_jd(
        "Developer\n\nRequirements:\n"
        "    Experience building and running services in production with\n"
        "    docker and terraform\n"
    )
    assert parsed.required_items == ["docker", "terraform"]
