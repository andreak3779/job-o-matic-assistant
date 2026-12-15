"""Tests for jobomatic.fit.terms — skill-name extraction from sentence-style JD bullets."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jobomatic.fit.engine import rate_parsed_jd
from jobomatic.fit.parser import parse_jd
from jobomatic.fit.terms import (
    conjoined_terms,
    extract_skill_terms,
    find_possible_typos,
    find_terms_to_confirm,
    find_unknown_names,
    is_kind_term,
    load_alternative_groups,
    load_caps_only,
    load_category_terms,
    load_kind_nouns,
    load_list_only,
    load_or_other,
    load_phrase_expansions,
    load_umbrella_terms,
    load_umbrellas,
    load_vocabulary,
    phrase_expansion,
    reduce_to_terms,
    umbrella_parts,
)
from tests.profile_fixtures import WorkExperience, make_profile


@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "Experience building Azure applications using event-driven or microservice architectures",
            ["Azure", "event-driven", "microservice"],
        ),
        ("professional software development with strong C# and .NET experience", ["C#", ".NET"]),
        (
            "Strong knowledge of OOP, design patterns, SOLID principles, secure development, and testing",
            ["OOP", "design patterns", "SOLID", "secure development", "testing"],
        ),
        (
            "Hands-on with ASP.NET Core, Azure DevOps pipelines and CI/CD",
            ["ASP.NET Core", "Azure DevOps", "CI/CD"],
        ),
    ],
)
def test_extracts_terms_in_the_postings_own_spelling(sentence: str, expected: list[str]) -> None:
    assert extract_skill_terms(sentence) == expected


def test_longest_term_wins_over_its_prefix() -> None:
    # "GitHub Copilot" must not also yield a bare "copilot"; "ASP.NET Core" not ".NET".
    assert extract_skill_terms("Daily use of GitHub Copilot with ASP.NET Core") == [
        "GitHub Copilot",
        "ASP.NET Core",
    ]


def test_or_comparable_collapses_preceding_list_into_one_alternatives_entry() -> None:
    result = extract_skill_terms(
        "Advanced experience with GitHub Copilot, Claude Code, Windsurf, or comparable platforms"
    )
    assert result == ["GitHub Copilot / Claude Code / Windsurf"]


def test_alternatives_only_cover_the_clause_before_or_comparable() -> None:
    result = extract_skill_terms(
        "Strong Azure skills and experience with GitHub Copilot or comparable tools"
    )
    assert "Azure" in result
    assert "GitHub Copilot" in result  # a single term before "or comparable" stays itself


def test_plain_or_is_not_treated_as_alternatives() -> None:
    # Only "or comparable/similar/equivalent/other" marks alternatives; a bare
    # "or" stays conservative — each term is its own required skill.
    assert extract_skill_terms("Experience with Kubernetes or Docker in production systems") == [
        "Kubernetes",
        "Docker",
    ]


def test_examples_after_such_as_are_one_alternatives_entry() -> None:
    # One requirement, met by any one tool; the broad "AI" label is dropped (umbrella term).
    result = extract_skill_terms(
        "Experience using AI-assisted development tools such as GitHub Copilot, Claude Code, or Cursor"
    )
    assert result == ["GitHub Copilot / Claude Code / Cursor"]


@pytest.mark.parametrize(
    "sentence",
    [
        "Familiar with build tooling, e.g. Docker, Kubernetes and Terraform",
        "Experience with tooling including Docker, Kubernetes, and Terraform",
        "Experience with tooling like Docker, Kubernetes or Terraform",
        "Experience with tooling for example Docker, Kubernetes, Terraform",
    ],
)
def test_every_example_marker_collapses_the_list_whether_it_ends_in_and_or_or(
    sentence: str,
) -> None:
    assert extract_skill_terms(sentence) == ["Docker / Kubernetes / Terraform"]


def test_a_single_example_stays_itself() -> None:
    assert extract_skill_terms("Experience with cloud platforms such as Azure") == ["Azure"]


def test_examples_stop_at_a_new_requirement_in_the_same_sentence() -> None:
    result = extract_skill_terms(
        "Tools such as GitHub Copilot, Claude Code, and experience with Docker"
    )
    assert sorted(result) == ["Docker", "GitHub Copilot / Claude Code"]


def test_examples_stop_at_a_semicolon() -> None:
    result = extract_skill_terms("Tools such as Docker, Kubernetes; Azure DevOps pipelines")
    assert sorted(result) == ["Azure DevOps", "Docker / Kubernetes"]


@pytest.mark.parametrize(
    "clause",
    [
        ", with a deep understanding of testing",
        ", with strong working knowledge of testing",
        " with experience in testing",
    ],
)
def test_examples_stop_at_a_with_clause_that_adds_a_requirement(clause: str) -> None:
    result = extract_skill_terms(f"A language like Java or Kotlin{clause}")
    assert result == ["Java / Kotlin", "testing"]


@pytest.mark.parametrize(
    "phrase",
    [
        "front end applications",
        "front-end applications",
        "frontend application",
        "front end development",
        "front-end development",
        "frontend development",
    ],
)
def test_front_end_work_is_a_skill_scored_by_the_web_front_end_parts(phrase: str) -> None:
    assert extract_skill_terms(f"Experience with {phrase}") == [phrase.removesuffix("s")]
    assert umbrella_parts(phrase.removesuffix("s")) == umbrella_parts("web frontend technology")


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Front-end development with React", ["React"]),
        ("Building frontend applications using Angular and TypeScript", ["Angular", "TypeScript"]),
        ("Front end development in React or Vue", ["React / Vue"]),
    ],
)
def test_front_end_work_is_not_a_second_requirement_beside_a_named_tool(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_terms_before_the_marker_are_not_swept_into_the_examples() -> None:
    result = extract_skill_terms("Strong Python and cloud tools such as Docker or Kubernetes")
    assert sorted(result) == ["Docker / Kubernetes", "Python"]


def test_an_umbrella_label_is_dropped_before_or_comparable_too() -> None:
    result = extract_skill_terms(
        "AI-assisted tools such as GitHub Copilot, Claude Code, or comparable platforms"
    )
    assert result == ["GitHub Copilot / Claude Code"]


def test_sentence_with_no_known_skill_returns_empty() -> None:
    assert extract_skill_terms("Computer science degree or equivalent practical experience") == []


def test_ordinary_english_words_do_not_false_match() -> None:
    # "go", "rest", "c" are deliberately not in the vocabulary.
    assert extract_skill_terms("We value go-getters who go above and beyond and rest easy") == []


def test_duplicates_are_removed_case_insensitively() -> None:
    assert extract_skill_terms("Azure experience, azure certifications and AZURE skills") == [
        "Azure"
    ]


def test_plural_forms_match() -> None:
    assert extract_skill_terms("Design and ship microservices backed by containers and agents") == [
        "microservices",
        "containers",
        "agents",
    ]


def test_shipped_vocabulary_loads() -> None:
    vocab = load_vocabulary()
    assert "azure" in vocab and "c#" in vocab and "kubernetes" in vocab


@pytest.mark.parametrize(
    "payload,match",
    [
        ({"terms": []}, "non-empty"),
        ({"terms": "azure"}, "non-empty"),
        ({"terms": [1, 2]}, "non-empty"),
        ({"terms": ["azure", "x"]}, "at least 2"),
        ({}, "non-empty"),
    ],
)
def test_malformed_vocabulary_fails_loudly(tmp_path: Path, payload: dict, match: str) -> None:
    path = tmp_path / "vocab.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        load_vocabulary(path)


# ── alternative groups (ADR 0021): same-kind tools joined by "/" or "or" are one requirement ──


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        (
            "Proficiency with .NET Core, Entity Framework/ Dapper, and Microservices",
            [".NET Core", "Entity Framework / Dapper", "Microservices"],
        ),
        ("Experience with AWS or Azure cloud platforms", ["AWS / Azure"]),
        ("Experience with C#, Java, or Python in production", ["C# / Java / Python"]),
        ("Experience shipping apps with React/Angular frontends", ["React / Angular"]),
        ("Experience with Kafka, RabbitMQ or SQS in production", ["Kafka / RabbitMQ / SQS"]),
    ],
)
def test_same_group_terms_joined_by_slash_or_or_are_one_alternatives_entry(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # "and" asks for both
        (
            "Experience with React and Angular in production apps",
            ["React", "Angular"],
        ),
        ("Strong C# and Java and Python skills in production systems", ["C#", "Java", "Python"]),
        # a plain comma list says nothing about choice
        ("Experience with Azure, AWS, GCP in production", ["Azure", "AWS", "GCP"]),
        # different groups are different requirements
        ("Experience with C#/.NET Core web services in production", ["C#", ".NET Core"]),
        # HTML and CSS are asked for together; JavaScript/TypeScript is one skill (owner's call)
        (
            "Build tooling around JavaScript/TypeScript and HTML/CSS for production sites",
            ["JavaScript / TypeScript", "HTML", "CSS"],
        ),
    ],
)
def test_and_commas_and_cross_group_terms_stay_separate_requirements(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_a_group_run_does_not_swallow_a_term_after_an_and() -> None:
    result = extract_skill_terms("Experience with Azure or AWS and Kubernetes in production")
    assert sorted(result) == ["Azure / AWS", "Kubernetes"]


def test_the_shipped_groups_are_valid_and_only_name_known_terms() -> None:
    groups = load_alternative_groups()
    assert groups["entity framework"] == groups["dapper"]
    assert groups["azure"] == groups["aws"]
    assert groups["azure"] != groups["c#"]
    assert groups["javascript"] == groups["typescript"]
    assert "css" not in groups and "html" not in groups


@pytest.mark.parametrize(
    ("groups", "match"),
    [
        ({"orm": ["entity framework", "not-a-term"]}, "not in 'terms'"),
        ({"a": ["azure", "aws"], "b": ["aws", "gcp"]}, "two alternative groups"),
        ({"orm": ["dapper"]}, "at least two terms"),
        ("nope", "must be an object"),
    ],
)
def test_malformed_groups_fail_loudly(tmp_path: Path, groups: object, match: str) -> None:
    path = tmp_path / "vocab.json"
    path.write_text(
        json.dumps(
            {
                "terms": ["entity framework", "dapper", "azure", "aws", "gcp"],
                "alternative_groups": groups,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=match):
        load_alternative_groups(path)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        (
            "Experience building web apps with ASP.NET Core MVC, ASP.NET Core Blazor or "
            "ASP.NET Web Forms",
            ["ASP.NET Core MVC / ASP.NET Core Blazor / ASP.NET Web Forms"],
        ),
        ("Experience with ASP.NET MVC or Blazor in production systems", ["ASP.NET MVC / Blazor"]),
        # "and" asks for both
        (
            "Experience with ASP.NET Core MVC and ASP.NET Core Blazor in production",
            ["ASP.NET Core MVC", "ASP.NET Core Blazor"],
        ),
        # Web Forms is its own skill, not the generic "ASP.NET"
        (
            "Hands-on experience with ASP.NET Web Forms in legacy applications",
            ["ASP.NET Web Forms"],
        ),
    ],
)
def test_aspnet_ui_frameworks_keep_their_own_names_and_join_only_as_a_choice(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # html5 or htmls: a plural of a singular-only term is searched as the singular, which
        # the fit engine matches in either form
        ("Experience with Node.js, HTMLS, CSS, and Python", ["Node.js", "HTML", "CSS", "Python"]),
        ("Experience building apps with HTMLs and Dockers in production", ["HTML", "Docker"]),
        # a term that is itself in the vocabulary as a plural keeps its spelling
        ("Experience with LLMs and microservices in production systems", ["LLMs", "microservices"]),
    ],
)
def test_a_plural_of_a_singular_term_is_returned_as_the_singular(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_a_plural_inside_an_alternatives_list_is_returned_as_the_singular() -> None:
    result = extract_skill_terms("Tools such as Dockers, Kubernetes in production systems")
    assert result == ["Docker / Kubernetes"]


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # the adjective is not the design principles
        ("Solid understanding of CI/CD practices and pipelines", ["CI/CD"]),
        ("Solid backend experience in C# and Python in production", ["C#", "Python"]),
        # in capitals it is the skill
        ("Knowledge of SOLID principles in production systems", ["SOLID"]),
        ("Solid foundation in OOP and SOLID design for production services", ["OOP", "SOLID"]),
    ],
)
def test_solid_counts_as_a_skill_only_when_written_in_capitals(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_the_shipped_caps_only_terms_are_known_terms() -> None:
    assert load_caps_only() == {"solid", "soap"}


@pytest.mark.parametrize(
    ("caps_only", "match"),
    [(["not-a-term"], "not in 'terms'"), ("solid", "must be a list")],
)
def test_malformed_caps_only_fails_loudly(tmp_path: Path, caps_only: object, match: str) -> None:
    path = tmp_path / "vocab.json"
    path.write_text(json.dumps({"terms": ["solid", "python"], "caps_only": caps_only}))
    with pytest.raises(ValueError, match=match):
        load_caps_only(path)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Solid CI/CD practices and pipelines", ["solid"]),
        ("Solid understanding of CI/CD practices and pipelines", []),  # the adjective
        ("solid principles and Solid design in production systems", ["solid"]),  # once
        ("Knowledge of SOLID principles in production systems", []),  # capitals: the skill
        ("Experience with Python in production systems", []),
    ],
)
def test_ambiguous_words_not_in_capitals_are_listed_to_confirm(
    sentence: str, expected: list[str]
) -> None:
    assert find_terms_to_confirm(sentence) == expected


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # category + examples = one requirement, met by the category or any example
        ("Experience with NoSQL databases such as MongoDB", ["NoSQL / MongoDB"]),
        (
            "Experience with message queues such as SQS, RabbitMQ, or Kafka",
            ["message queues / SQS / RabbitMQ / Kafka"],
        ),
        (
            "Experience using AI-assisted development tools such as GitHub Copilot, Claude Code, "
            "or Cursor",
            ["GitHub Copilot / Claude Code / Cursor"],
        ),
        # a product is not a category: Python alone must not meet "Python libraries such as ..."
        (
            "Experience with Python libraries such as Pandas and NumPy in production",
            ["Pandas / NumPy", "Python"],
        ),
        # a label with no vocabulary term, or far from the marker, does not join
        ("Experience with cloud platforms such as Azure", ["Azure"]),
        (
            "Experience with testing, and other practices in teams, tools such as Jest or Jasmine",
            ["Jest / Jasmine", "testing"],
        ),
    ],
)
def test_a_category_term_joins_its_examples_but_a_product_does_not(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_the_shipped_category_terms_are_known_terms_and_name_kinds_not_products() -> None:
    categories = load_category_terms()
    assert {"nosql", "message queues"} <= categories
    assert not categories & {"ai", "generative ai", "machine learning", "deep learning"}
    assert not categories & {"python", "azure", "docker", "mongodb", "react"}


@pytest.mark.parametrize(
    ("category_terms", "match"),
    [(["not-a-term"], "not in 'terms'"), ("nosql", "must be a list")],
)
def test_malformed_category_terms_fail_loudly(
    tmp_path: Path, category_terms: object, match: str
) -> None:
    path = tmp_path / "vocab.json"
    path.write_text(json.dumps({"terms": ["nosql", "python"], "category_terms": category_terms}))
    with pytest.raises(ValueError, match=match):
        load_category_terms(path)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # the umbrella is dropped when examples follow: any AI project would otherwise meet it
        (
            "Experience using AI-assisted development tools such as GitHub Copilot, Claude Code, "
            "or Cursor",
            ["GitHub Copilot / Claude Code / Cursor"],
        ),
        ("AI-assisted tools such as GitHub Copilot in production", ["GitHub Copilot"]),
        (
            "Experience with machine learning libraries such as Pandas and NumPy",
            ["Pandas / NumPy"],
        ),
        # "testing" alone is met by any test work: the tools named after it carry the requirement
        (
            "Testing tools such as Selenium, Playwright, or WireMock",
            ["Selenium / Playwright / WireMock"],
        ),
        # an umbrella that is itself the requirement is scored as usual
        (
            "Experience with AI and machine learning in production systems",
            ["AI", "machine learning"],
        ),
    ],
)
def test_an_umbrella_term_is_dropped_when_examples_follow_and_kept_when_alone(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_the_shipped_umbrella_terms() -> None:
    assert load_umbrella_terms() == {
        "ai",
        "generative ai",
        "machine learning",
        "deep learning",
        "cloud-native",
        "identity and access management",
        "testing",
        # general kinds: "one or more common languages", "various databases"
        "common languages",
        "common programming languages",
        "modern languages",
        "modern programming languages",
        "various databases",
        "multiple databases",
        "web frontend technology",
        "web frontend technologies",
        "web front-end technology",
        "web front-end technologies",
        "front end application",
        "front-end application",
        "frontend application",
        "front end development",
        "front-end development",
        "frontend development",
        "web frameworks",
        "multiple programming languages",
    }


@pytest.mark.parametrize(
    ("umbrella", "category", "match"),
    [
        (["not-a-term"], [], "not in 'terms'"),
        (["ai"], ["ai"], "both an umbrella term and a category term"),
        ("ai", [], "must be a list"),
    ],
)
def test_malformed_umbrella_terms_fail_loudly(
    tmp_path: Path, umbrella: object, category: list[str], match: str
) -> None:
    path = tmp_path / "vocab.json"
    path.write_text(
        json.dumps(
            {"terms": ["ai", "python"], "umbrella_terms": umbrella, "category_terms": category}
        )
    )
    with pytest.raises(ValueError, match=match):
        load_umbrella_terms(path)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        (
            "Experience with Typscript and Javscript",
            [("Typscript", "typescript"), ("Javscript", "javascript")],
        ),
        ("Deploying to kubernates clusters", [("kubernates", "kubernetes")]),
        ("a transposed Postgresql is fine but Postgresqul is not", [("Postgresqul", "postgresql")]),
    ],
)
def test_a_word_one_letter_from_a_long_skill_name_is_a_possible_typo(
    sentence: str, expected: list[tuple[str, str]]
) -> None:
    assert find_possible_typos(sentence) == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "Agile sprint planning with signals, strings and informs",  # short words near SignalR, Spring...
        "Experience with TypeScript, JavaScript and Kubernetes",  # spelled right
        "Docker containers and a single container image",  # plural and singular of a known term
        "Python3 and SQLite3 scripts",  # version numbers
        "Strong written and verbal communication skills",  # ordinary English
    ],
)
def test_correct_spelling_and_ordinary_words_are_never_flagged(sentence: str) -> None:
    assert find_possible_typos(sentence) == []


@pytest.mark.parametrize(
    "phrase,expected",
    [
        ("Strong Postgresql skills", ["Postgresql"]),
        ("Good SQL knowledge", ["SQL"]),
        ("Solid React experience", ["React"]),
        ("Knowledge of Git", ["Git"]),
        ("Experience with Docker", ["Docker"]),
    ],
)
def test_a_short_requirement_that_is_a_term_plus_filler_reduces_to_the_term(phrase, expected):
    assert reduce_to_terms(phrase) == expected


@pytest.mark.parametrize(
    "phrase",
    [
        "Python",  # nothing to strip
        "Azure fundamentals",  # "fundamentals" says something: keep the phrase
        "Excellent communication",  # no known term
        "Strong Postgresql tuning habits",  # extra words are never dropped
        "Unit testing with Jasmine",  # two terms: one requirement, kept whole
    ],
)
def test_a_phrase_with_nothing_to_strip_or_a_meaningful_extra_word_is_left_alone(phrase):
    assert reduce_to_terms(phrase) is None


# ── "or other <kind>": any tool of the group meets the requirement ──


@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "Experience in building cloud services using AWS, or other cloud platforms",
            ["AWS / Azure / GCP / Google Cloud"],
        ),
        (
            "Experience using Azure or any other cloud providers",
            ["Azure / AWS / GCP / Google Cloud"],
        ),
        (
            "Experience with Entity Framework or other ORMs",
            [
                "Entity Framework / Entity Framework Core / EF Core / Dapper / Nhibernate / "
                "Hibernate / Mongoose / Sequelize / Prisma"
            ],
        ),
    ],
)
def test_or_other_kind_after_a_tool_means_any_tool_of_that_group(sentence, expected):
    assert extract_skill_terms(sentence) == expected


def test_the_kind_named_in_an_or_other_phrase_is_not_a_skill_of_its_own():
    terms = extract_skill_terms("Experience with Jenkins or other CI/CD tools")
    assert len(terms) == 1 and terms[0].startswith("Jenkins / ")
    assert "CI/CD" not in terms


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience with Kafka or other cloud platforms",  # Kafka is not a cloud platform
        "Experience with AWS or other languages",  # "languages" is too broad to name a group
        "Experience with AWS",  # nothing said about other tools
    ],
)
def test_or_other_does_not_widen_a_requirement_it_does_not_name(sentence):
    assert "Azure" not in " ".join(extract_skill_terms(sentence))


def test_or_other_with_an_unknown_group_fails_loudly(tmp_path: Path):
    path = tmp_path / "vocab.json"
    path.write_text(
        json.dumps(
            {
                "terms": ["aws", "azure"],
                "alternative_groups": {"cloud": ["aws", "azure"]},
                "or_other": {"database": ["databases"]},
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="not an alternative group"):
        load_or_other(path)


# ── list-only terms: "Go" is the language only inside a list of terms ──


@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "Proficiency in web technologies, such as Java, Go, GraphQL, etc.",
            ["Java / Go / GraphQL"],
        ),
        ("Experience with Go or Rust", ["Go / Rust"]),
        ("Experience with Java, Go", ["Java", "Go"]),
    ],
)
def test_go_counts_when_it_sits_in_a_list_of_terms(sentence, expected):
    assert extract_skill_terms(sentence) == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience with Go",  # alone: could be the English word
        "Ready to go to market with Java",
        "Strong in C# and go",  # lower case is the verb
    ],
)
def test_go_alone_or_in_lower_case_is_not_the_language(sentence):
    assert "Go" not in extract_skill_terms(sentence)
    assert "go" not in " ".join(extract_skill_terms(sentence)).lower().split(" / ")


def test_a_list_only_term_unknown_to_the_vocabulary_fails_loudly(tmp_path: Path):
    path = tmp_path / "vocab.json"
    path.write_text(json.dumps({"terms": ["azure"], "list_only": ["go"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="not in 'terms'"):
        load_list_only(path)


def test_no_plural_forms_holds_go_and_every_entry_is_a_known_term():
    from jobomatic.fit.terms import load_vocabulary, no_plural_terms

    assert "go" in no_plural_terms()
    assert no_plural_terms() <= set(load_vocabulary())


# ── "Solid understanding of…" is an adjective, not the SOLID principles ──


@pytest.mark.parametrize(
    "sentence",
    [
        "Has solid understanding of the product development lifecycle",
        "Solid grasp of unit testing",
        "Solid experience building APIs",
    ],
)
def test_solid_before_understanding_or_experience_is_ordinary_english(sentence):
    assert find_terms_to_confirm(sentence) == []


def test_solid_elsewhere_in_lower_case_is_still_asked_about():
    assert find_terms_to_confirm("Knowledge of solid principles") == ["solid"]


@pytest.mark.parametrize(
    "sentence",
    [
        "Has solid understanding of the product development lifecycle",
        "Knowledge of the software development life cycle",
        "Understanding of SDLC",
    ],
)
def test_the_development_lifecycle_in_any_wording_is_a_known_skill(sentence):
    assert len(extract_skill_terms(sentence)) == 1


# ── a bracket after a category term lists examples of it ──


def test_a_bracket_of_examples_after_a_category_term_is_one_requirement():
    terms = extract_skill_terms(
        "Familiarity with the broader Microsoft Power Platform ecosystem "
        "(Power Apps, Power BI, SharePoint, Teams)"
    )
    assert terms == ["Power Platform / Power Apps / Power BI / SharePoint"]


def test_a_bracket_after_an_ordinary_skill_is_left_alone():
    terms = extract_skill_terms("Strong Azure fundamentals (App Service, Functions, Cosmos DB)")
    assert terms == ["Azure", "App Service", "Cosmos DB"]


# ── "OAuth authentication": the kind word after a specific term adds nothing ──


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        (
            "Working knowledge of REST APIs, JSON, and OAuth authentication",
            ["REST API", "JSON", "OAuth"],
        ),
        ("Experience with JWT authorization", ["JWT"]),
        ("Experience with authentication", ["authentication"]),
    ],
)
def test_a_kind_word_directly_after_a_specific_term_is_dropped(sentence, expected):
    assert extract_skill_terms(sentence) == expected


def test_a_kind_noun_unknown_to_the_vocabulary_fails_loudly(tmp_path: Path):
    path = tmp_path / "vocab.json"
    path.write_text(
        json.dumps({"terms": ["azure"], "kind_nouns": ["authentication"]}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="not in 'terms'"):
        load_kind_nouns(path)


def test_workflow_automation_wordings_are_one_either_or_requirement():
    terms = extract_skill_terms(
        "building and maintaining automated workflows or business process automations"
    )
    assert terms == ["automated workflow / business process automation"]


# ── names in a list of examples that the skill list does not know ──


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("tools such as Frobnicator, Zorp, or Acme Suite", ["Frobnicator", "Zorp", "Acme Suite"]),
        ("Knowledge of ToolOne, ToolTwo, Java, or similar technologies", ["ToolTwo"]),
        ("Knowledge of tools like Docker and Kubernetes", []),
        ("Experience with Azure", []),
        ("platforms such as MuleSoft or similar middleware", []),  # MuleSoft is a known term now
    ],
)
def test_unrecognised_capitalised_names_in_an_example_list_are_found(sentence, expected):
    assert find_unknown_names(sentence) == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "Knowledge of .NET MAUI",
        "Oracle APEX experience",
        "Experience with Oracle Pro*C",
        "Strong release management and production support",
    ],
)
def test_the_lead_posting_products_are_known_terms(sentence):
    assert extract_skill_terms(sentence)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("monitoring", True), ("NoSQL", True), ("AI", True), ("React", False), ("Node.js", False)],
)
def test_a_kind_term_names_a_kind_of_tool_not_a_product(text, expected):
    assert is_kind_term(text) is expected


# ── Agile/Scrum and JavaScript/TypeScript are each one skill when written with "/" or "or" ──


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Familiarity with Agile/Scrum development methodologies", ["Agile / Scrum"]),
        ("Experience with Agile or Scrum", ["Agile / Scrum"]),
        ("Strong proficiency in JavaScript and/or TypeScript.", ["JavaScript / TypeScript"]),
        (
            "Experience with React, JavaScript/TypeScript, and SQL",
            ["React", "JavaScript / TypeScript", "SQL"],
        ),
        ("Agile and Scrum", ["Agile", "Scrum"]),  # "and" keeps them separate
        ("JavaScript and TypeScript", ["JavaScript", "TypeScript"]),
    ],
)
def test_agile_scrum_and_javascript_typescript_join_only_with_slash_or_or(sentence, expected):
    assert extract_skill_terms(sentence) == expected


def test_a_term_plus_development_methodology_or_practices_reduces_to_the_term():
    assert reduce_to_terms("C# development") == ["C#"]
    assert reduce_to_terms("Agile practices") == ["Agile"]


def test_professional_is_a_filler_word_not_a_meaningful_one():
    assert reduce_to_terms("professional C# development experience") == ["C#"]


# ── umbrellas scored by their parts (ADR 0022) ──


def test_the_owners_ai_parts_are_loaded_and_generative_ai_shares_them():
    parts = umbrella_parts("AI")
    assert parts is not None
    for expected in (
        "agentic",
        "rag",
        "embeddings",
        "claude code",
        "ollama",
        "llm",
        "mcp",
        "vector database",
        "prompt engineering",
        "langchain",
    ):
        assert expected in parts
    assert umbrella_parts("generative ai") == parts
    assert umbrella_parts("react") is None


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        ({"umbrellas": {"cloud": ["azure", "aws"]}}, "not an umbrella term"),
        ({"umbrellas": {"ai": ["nope"]}}, "not in 'terms'"),
        ({"umbrellas": {"ai": []}}, "non-empty list"),
        ({"umbrellas": {"ai": ["ai"]}}, "itself an umbrella"),
        ({"umbrellas": {"ai": "ml"}}, "no parts"),
    ],
)
def test_a_bad_umbrella_entry_fails_loudly(tmp_path: Path, payload: dict, match: str):
    path = tmp_path / "vocab.json"
    base = {
        "terms": ["ai", "ml", "azure", "aws", "claude code"],
        "umbrella_terms": ["ai", "ml"],
        **payload,
    }
    path.write_text(json.dumps(base), encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        load_umbrellas(path)


# ── a phrase that stands for two skills ──


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Modern AI-assisted automation techniques", ["AI", "Workflow Automation"]),
        ("Experience with AI-powered automation", ["AI", "Workflow Automation"]),
        ("AI assisted automation", ["AI", "Workflow Automation"]),
        ("Experience with automation", []),
    ],
)
def test_ai_assisted_automation_stands_for_ai_and_workflow_automation(sentence, expected):
    assert phrase_expansion(sentence) == expected


def test_a_line_with_an_expansion_phrase_and_another_skill_keeps_both():
    terms = extract_skill_terms("AI-assisted automation of Azure DevOps pipelines")
    assert {"AI", "Azure DevOps", "Workflow Automation"} <= set(terms)


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience modernizing or refactoring legacy platforms",
        "Experience modernizing legacy systems",
        "Modernisation of legacy platforms",
        "Legacy application modernization experience",
        "Experience with legacy modernization",
    ],
)
def test_modernization_wording_asks_for_legacy_modernization(sentence):
    assert [term.lower() for term in extract_skill_terms(sentence)] == ["legacy modernization"]


@pytest.mark.parametrize(
    "sentence", ["Familiarity with legacy systems", "Maintain legacy applications"]
)
def test_other_legacy_wording_does_not_ask_for_modernization(sentence):
    assert extract_skill_terms(sentence) == []


def test_a_modernization_line_keeps_its_other_skills():
    terms = extract_skill_terms("Modernize legacy .NET Framework applications")
    assert {".NET Framework", "Legacy Modernization"} <= set(terms)


@pytest.mark.parametrize(
    "bullet",
    [
        "Modernized legacy payroll software",
        "Modernized a legacy reporting application",
        "Moved the system, migrating from legacy ASP.NET Web Forms to Angular",
    ],
)
def test_modernization_work_meets_a_legacy_modernization_line(bullet):
    result = rate_parsed_jd(parse_jd(_legacy_posting()), _legacy_profile(bullet))
    assert [(m.skill.lower(), m.status) for m in result.required][-1] == (
        "legacy modernization",
        "match",
    )


def test_maintaining_legacy_software_is_not_modernizing_it():
    profile = _legacy_profile("Maintained a legacy WinForms application")
    result = rate_parsed_jd(parse_jd(_legacy_posting()), profile)
    assert result.required[-1].status == "gap"


def _legacy_posting() -> str:
    return (
        "Developer\n\n## Requirements\n- C#\n"
        "- Experience modernizing or refactoring legacy platforms\n"
    )


def _legacy_profile(bullet: str):
    role = WorkExperience(title="Dev", company="Acme", dates="2020", bullets=[bullet])
    return make_profile(experience=[role], technical_skills=[], portfolio_projects=[])


def test_the_microsoft_ai_tools_are_ai_parts():
    parts = umbrella_parts("ai")
    assert parts is not None and "copilot studio" in parts and "ai builder" in parts


def test_a_phrase_expansion_with_an_unknown_term_fails_loudly(tmp_path: Path):
    path = tmp_path / "vocab.json"
    path.write_text(
        json.dumps({"terms": ["ai"], "phrase_expansions": {"x automation": ["ai", "nope"]}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="not in 'terms'"):
        load_phrase_expansions(path)


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Experience with Azure and REST APIs", ["Azure", "REST API"]),
        ("Docker, Kubernetes and Helm", ["Docker", "Kubernetes", "Helm"]),
        ("Familiarity with Git, CI/CD and Docker", ["Git", "CI/CD", "Docker"]),
        # "professional ... experience" frames the skills; it is not a requirement of its own
        ("professional C# and .NET development experience", ["C#", ".NET"]),
        ("Professional C# and .NET experience", ["C#", ".NET"]),
    ],
)
def test_conjoined_terms_returns_every_skill_of_a_plain_list(sentence, expected):
    assert conjoined_terms(sentence) == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "Azure",  # one term is not a list
        "Azure fundamentals and REST APIs",  # "fundamentals" is a meaningful word
        "Docker or Kubernetes",  # a choice
        "Azure and REST APIs, e.g. OpenAPI",  # examples
        "Python/Java",  # alternatives
    ],
)
def test_conjoined_terms_refuses_anything_it_would_have_to_reinterpret(sentence):
    assert conjoined_terms(sentence) is None


@pytest.mark.parametrize(
    "sentence",
    [
        "Accessibility (WCAG)",  # a parenthesis explains one requirement
        "Monitoring and observability with Azure Monitor",  # "with" is not a list link
        "xunit testing",  # two words of one requirement, no separator
        "CI/CD with GitHub Actions and Docker",  # "with" between the first two terms
    ],
)
def test_conjoined_terms_does_not_split_a_description_into_a_list(sentence):
    assert conjoined_terms(sentence) is None


def test_a_web_security_sentence_is_reduced_to_its_security_terms():
    terms = extract_skill_terms(
        "Understanding of web application security best practices, including preparing for "
        "and interpreting vulnerability assessments and pen tests"
    )
    assert {"web application security", "vulnerability assessments / pen tests"} <= set(terms)


def test_each_piece_of_a_slash_row_is_alias_expanded() -> None:
    from jobomatic.fit.engine import skill_match_terms

    assert "penetration testing" in skill_match_terms("vulnerability assessments / pen tests")


# ── fixes found by running real LinkedIn pastes ──────────────────────────────


def test_a_bare_rest_is_the_skill_rest_api_only_in_capitals() -> None:
    """Atlassian: "platform integrations using REST" named no skill, so it scored 🔴 whole."""
    assert extract_skill_terms("Experience performing platform integrations using REST") == [
        "REST API"
    ]
    assert extract_skill_terms("REST API design") == ["REST API"]


@pytest.mark.parametrize(
    "sentence", ["the rest of the team", "Rest and recharge", "freedom to rest and recharge"]
)
def test_the_english_word_rest_is_never_a_skill_nor_a_question(sentence: str) -> None:
    from jobomatic.fit.terms import find_terms_to_confirm

    assert extract_skill_terms(sentence) == []
    assert find_terms_to_confirm(sentence) == []


def test_hibernate_is_a_known_orm_and_not_a_typo_of_nhibernate() -> None:
    from jobomatic.fit.terms import find_possible_typos

    assert find_possible_typos("proficiency in Java/Spring/Hibernate") == []
    assert extract_skill_terms("Experience with Hibernate or Entity Framework") == [
        "Hibernate / Entity Framework"
    ]


def test_junit_joins_the_unit_test_frameworks() -> None:
    terms = extract_skill_terms("Experience with TDD using frameworks like xUnit, NUnit, or Junit")
    assert terms == ["xUnit / NUnit / Junit", "TDD"]


def test_a_dotted_name_in_a_list_is_not_reported_as_an_unknown_name() -> None:
    """Accion: ".NET Core" in "including .NET 2.0, 4.0, and .NET Core" was shown as "NET Core"."""
    from jobomatic.fit.terms import find_unknown_names

    sentence = (
        "Experience across multiple .NET frameworks, including .NET 2.0, 4.0, 4.5, and .NET Core"
    )
    assert find_unknown_names(sentence) == []


def test_slash_stacks_joined_by_or_come_back_as_one_choice() -> None:
    assert extract_skill_terms("Java/Spring/Hibernate or React/TypeScript") == [
        "Java / Spring / Hibernate / React / TypeScript"
    ]
    # an "or" with no "/" list is left to the same-group alternatives rule, as before
    assert extract_skill_terms("Python or Node.js on the backend") == ["Python", "Node.js"]
    # a "/" list with no "or" is not a choice
    assert extract_skill_terms("Docker/Kubernetes and Helm") == ["Docker", "Kubernetes", "Helm"]


def test_work_and_programming_are_filler_around_a_skill() -> None:
    """HCLTech: "5+ years of work experience with C#" and "Strong programming expertise in C#"."""
    assert reduce_to_terms("work experience with C#") == ["C#"]
    assert reduce_to_terms("Strong programming expertise in C#") == ["C#"]
    assert reduce_to_terms("Strong programming of legacy mainframes") is None


# --- Round three ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "Experience with Java or another object-oriented programming language.",
            ["Java / object-oriented"],
        ),
        ("Experience working with SQL and/or NoSQL databases.", ["SQL / NoSQL"]),
        ("Experience with SQL/NoSQL databases", ["SQL / NoSQL"]),
        ("Active access to VS Code and a GitHub or GitLab account", ["VS Code", "GitHub / GitLab"]),
        ("Experience with Git/GitHub", ["Git / GitHub"]),
        ("Expertise using Ruby and Ruby on Rails", ["Ruby on Rails"]),
    ],
)
def test_either_or_and_subsumed_terms(sentence: str, expected: list[str]) -> None:
    assert extract_skill_terms(sentence) == expected


def test_sql_and_nosql_stay_two_requirements() -> None:
    assert extract_skill_terms("Experience with SQL and NoSQL databases") == ["SQL", "NoSQL"]


def test_examples_of_concepts_are_not_further_requirements() -> None:
    sentence = "HTML/CSS experience, including concepts like layout, specificity, and accessibility"
    assert extract_skill_terms(sentence) == ["HTML", "CSS"]


def test_an_umbrella_after_or_equivalent_is_not_a_further_requirement() -> None:
    sentence = (
        "Practical experience with Generative AI, GitHub Copilot, or equivalent AI coding tools."
    )
    assert extract_skill_terms(sentence) == ["Generative AI / GitHub Copilot"]


# --- Round four ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("Backend Technologies: PHP, Python, Node.js, or Java.", ["PHP / Python / Node.js / Java"]),
        (
            "Database Management: MySQL, MongoDB, PostgreSQL, or SQL Server.",
            ["MySQL / MongoDB / PostgreSQL / SQL Server"],
        ),
        ("Frontend Frameworks: React.js, Angular, or Vue.js.", ["React.js / Angular / Vue.js"]),
        (
            "Proficiency in both front-end (JavaScript/TypeScript, Vue/React) and back-end "
            "(Node.js, Golang) technologies.",
            ["JavaScript / TypeScript", "Vue / React", "Node.js / Golang"],
        ),
        (
            "Experience with AI-assisted development and security tools (GitHub Copilot, Claude "
            "similar)",
            ["GitHub Copilot / Claude"],
        ),
        (
            "Experience with any of the technologies the product runs on: Go, Typescript, React.",
            ["Go / Typescript / React"],
        ),
    ],
)
def test_lists_of_choices_and_bracket_examples_are_one_row(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience with Azure, Docker and Kubernetes",
        "Python, SQL, or Excel",
        "Web Services (WSDL, SOAP, XML, and XML Schemas)",
    ],
)
def test_lists_with_and_stay_separate_requirements(sentence: str) -> None:
    assert not any(" / " in term for term in extract_skill_terms(sentence))


def test_css3_react_js_and_visual_studio_code_are_known_names() -> None:
    assert extract_skill_terms("CSS3") == ["CSS3"]
    assert extract_skill_terms("React.js") == ["React.js"]
    assert extract_skill_terms("Visual Studio Code") == ["Visual Studio Code"]


# --- Round five ----------------------------------------------------------------------------


def test_a_skill_after_without_is_not_asked_for() -> None:
    sentence = (
        "You must be comfortable working directly with T-SQL without reliance on Entity Framework "
        "or other ORMs."
    )
    terms = extract_skill_terms(sentence)
    assert terms[0] == "T-SQL"
    assert not any("Entity Framework" in term for term in terms)


def test_a_dash_ends_a_category_label() -> None:
    sentence = "Experience with DevOps, deployments, and monitoring - including AWS/cloud setup"
    terms = extract_skill_terms(sentence)
    assert "monitoring" in [t.lower() for t in terms]
    assert not any("monitoring /" in t.lower() for t in terms)


def test_solid_before_a_language_is_the_adjective_and_before_ci_cd_still_asks() -> None:
    assert find_terms_to_confirm("Proficiency with React; solid JavaScript skills") == []
    assert find_terms_to_confirm("Solid CI/CD practices") == ["solid"]


@pytest.mark.parametrize(
    "phrase,expected",
    [
        ("Experience with the React framework", ["React"]),
        ("Some understanding of XML", ["XML"]),
        ("Firm awareness of Docker tools", ["Docker"]),
    ],
)
def test_framework_and_hedging_words_are_filler(phrase: str, expected: list[str]) -> None:
    from jobomatic.fit.terms import reduce_to_terms

    assert reduce_to_terms(phrase) == expected


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("Object Oriented Programming and UML", ["object oriented", "UML"]),
        ("Experience with RESTful APIs", ["RESTful API"]),
        ("Deep knowledge of message queues (RabbitMQ, Redis, AWS SQS)", None),
        ("Applied knowledge of container technologies", ["container technologies"]),
        ("Continuous Delivery pipelines", ["Continuous Delivery"]),
    ],
)
def test_round_five_vocabulary(sentence: str, expected: list[str] | None) -> None:
    terms = [t.lower() for t in extract_skill_terms(sentence)]
    if expected is None:
        assert any("aws sqs" in t for t in terms) and not any(t == "aws" for t in terms)
    else:
        assert terms == [e.lower() for e in expected]


# --- Round six ---------------------------------------------------------------------------------


def test_go_is_the_language_when_the_sentence_gives_it_a_role() -> None:
    sentence = "Hands-on experience using Go on the backend and React on the frontend."
    assert extract_skill_terms(sentence) == ["Go", "React"]


@pytest.mark.parametrize(
    "sentence",
    [
        "Experience with Go",
        "Ready to go to market with Java",
        "We want you to go on the backend team",
    ],
)
def test_go_without_a_backend_role_is_still_not_the_language(sentence: str) -> None:
    assert "Go" not in extract_skill_terms(sentence)


@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "Experience with security data management, logging, or monitoring solutions",
            ["logging / monitoring"],
        ),
        (
            "Knowledge of data processing frameworks such as Spark, Hadoop, or similar technologies",
            ["Spark / Hadoop"],
        ),
        ("Expertise in containerization (Docker, Kubernetes)", ["Docker / Kubernetes"]),
    ],
)
def test_round_six_choice_rows(sentence: str, expected: list[str]) -> None:
    assert extract_skill_terms(sentence) == expected


def test_two_terms_joined_by_plain_or_stay_separate() -> None:
    assert extract_skill_terms("Python or Node.js on the backend") == ["Python", "Node.js"]


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("Experience reviewing code", ["reviewing code"]),
        ("Maestro for mobile UI tests", ["Maestro"]),
        ("Testing Android and iOS applications", ["Testing", "Android", "iOS"]),
        ("Testing firmware and embedded systems", ["Testing", "firmware", "embedded systems"]),
        ("Windows Server and Active Directory", ["Windows Server", "Active Directory"]),
        (
            "Production systems on AWS (ECS, RDS, Redshift, CloudWatch)",
            ["AWS", "ECS", "RDS", "Redshift", "CloudWatch"],
        ),
    ],
)
def test_round_six_vocabulary(sentence: str, expected: list[str]) -> None:
    assert extract_skill_terms(sentence) == expected


def test_spelled_out_identity_and_access_management_is_an_umbrella_over_its_parts() -> None:
    from jobomatic.fit.terms import umbrella_parts

    assert extract_skill_terms("Experience with identity and access management") == [
        "identity and access management"
    ]
    parts = umbrella_parts("identity and access management")
    assert parts is not None
    assert {"rbac", "oauth", "entra id", "managed identity"} <= set(parts)


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("Knowledge of IAM policies and roles", ["AWS IAM"]),
        (
            "Production systems on AWS (ECS, RDS, CloudWatch, IAM)",
            ["AWS", "ECS", "RDS", "CloudWatch", "AWS IAM"],
        ),
        ("the iam word in lower case", []),
    ],
)
def test_a_capitalised_iam_is_aws_iam_and_lower_case_is_ignored(
    sentence: str, expected: list[str]
) -> None:
    assert extract_skill_terms(sentence) == expected


def test_a_web_frameworks_example_stands_for_any_front_end_framework() -> None:
    sentence = "Proficiency with Java, React and modern web frameworks such as Next.js; MySQL"
    terms = extract_skill_terms(sentence)
    assert "React" in terms and "Java" in terms
    expanded = next(t for t in terms if t.startswith("Next.js"))
    assert {"angular", "vue", "svelte"} <= {part.lower() for part in expanded.split(" / ")}
    assert terms.count("Next.js") == 0


def test_examples_after_a_non_framework_label_are_not_expanded() -> None:
    assert extract_skill_terms("Experience with tools such as Next.js") == ["Next.js"]


def test_chatgpt_is_a_known_ai_tool_and_the_umbrella_is_not_repeated() -> None:
    terms = extract_skill_terms(
        "Familiarity with AI tools (such as GitHub Copilot, ChatGPT, or similar) and responsible AI usage"
    )
    assert terms == ["GitHub Copilot / ChatGPT"]
    assert extract_skill_terms("Experience with AI and machine learning") == [
        "AI",
        "machine learning",
    ]


def test_webapi_written_as_one_word_is_a_known_term() -> None:
    assert extract_skill_terms("Experience with WebAPI") == ["WebAPI"]


@pytest.mark.parametrize(
    "text,expected",
    [(".NET Core", ".NET Core"), (", SQL,", "SQL"), ("Git.", "Git"), ("... Python", "Python")],
)
def test_strip_skill_punctuation_keeps_the_dot_of_dot_net(text: str, expected: str) -> None:
    from jobomatic.fit.terms import strip_skill_punctuation

    assert strip_skill_punctuation(text) == expected


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("Experience as a full-stack developer", ["full-stack"]),
        ("Experience as a full stack developer", ["full stack"]),
        ("Fullstack application development", ["Fullstack"]),
    ],
)
def test_full_stack_is_a_known_skill_in_all_its_spellings(
    sentence: str, expected: list[str]
) -> None:
    assert [t.lower() for t in extract_skill_terms(sentence)] == [e.lower() for e in expected]


def test_full_stack_spellings_are_searched_as_each_other() -> None:
    from jobomatic.fit.engine import skill_match_terms

    assert {"full-stack", "full stack", "fullstack"} <= set(skill_match_terms("full-stack"))
    assert {"full-stack", "full stack", "fullstack"} <= set(skill_match_terms("fullstack"))


# --- Application security testing: SAST, DAST, SCA ----------------------------------------------


def test_sast_dast_and_sca_are_known_terms_and_the_tools_are_one_choice() -> None:
    sentence = "Hands-on experience with DAST, SAST, and SCA tools such as AppScan, Checkmarx, SonarQube, or equivalent."
    terms = extract_skill_terms(sentence)
    assert "DAST" in terms and "SAST" in terms
    assert "software composition analysis" in terms
    assert "AppScan / Checkmarx / SonarQube" in terms


def test_a_lowercase_sca_is_not_the_skill() -> None:
    assert extract_skill_terms("the sca of the problem") == []


# --- "web, backend, and mobile": mobile is a requirement of its own ----------------------------


@pytest.mark.parametrize(
    "sentence",
    [
        "across web, backend, and mobile, not just isolated features",
        "Experience with web and mobile applications",
        "frontend, backend and mobile",
        "web and mobile",
        "Full-stack: web / mobile development",
    ],
)
def test_mobile_in_a_list_with_web_or_backend_is_a_requirement(sentence: str) -> None:
    assert "mobile development" in extract_skill_terms(sentence)


@pytest.mark.parametrize(
    "sentence",
    [
        "Responsive layouts for web and mobile browsers",
        "Mobile-first design for the web",
        "Ensure cross-browser compatibility and mobile responsiveness",
        "Mobile phones are provided",
    ],
)
def test_mobile_as_an_adjective_is_not_a_requirement(sentence: str) -> None:
    assert "mobile development" not in extract_skill_terms(sentence)


def test_mobile_is_not_added_when_ios_or_android_is_already_named() -> None:
    assert extract_skill_terms("Testing web, iOS, and Android apps") == [
        "Testing",
        "iOS",
        "Android",
    ]


def _one_line_posting(line: str) -> str:
    return f"Dev\n\n## Requirements\n- {line}\n"


@pytest.mark.parametrize(
    "line",
    [
        "Competitive salary (between $80,000-$90,000)",
        "Comprehensive health plan with vision care",
        "Health, dental and vision coverage from your first day",
        "Flexible time off and paid holidays",
    ],
)
def test_a_pay_or_benefits_line_without_its_heading_is_not_a_requirement(line: str) -> None:
    posting = f"Dev\n\nRequirements\n\n    Experience with C# and Docker\n\n,\n\n    {line}\n"

    parsed = parse_jd(posting)

    assert parsed.required == ["C#", "Docker"]
    assert not parsed.unscored_required


def test_a_requirement_about_benefits_work_stays_a_requirement() -> None:
    parsed = parse_jd(_one_line_posting("Experience building health benefits systems in C#"))

    assert "C#" in parsed.required


@pytest.mark.parametrize(
    "line", ["Databases PostgreSQL and MySQL.", "Databases: PostgreSQL and MySQL."]
)
def test_a_database_label_is_not_part_of_the_first_database(line: str) -> None:
    assert parse_jd(_one_line_posting(line)).required == ["PostgreSQL", "MySQL"]


def test_database_work_keeps_its_other_words() -> None:
    assert reduce_to_terms("SQL Server database administration") is None


def test_iis_is_read_beside_windows_server() -> None:
    assert {"Windows Server", "IIS"} <= set(extract_skill_terms("Windows Server/IIS hosting"))


@pytest.mark.parametrize(
    "heading",
    [
        "As Our New Teammate You Will Have These",
        "What you will have",
        "The successful candidate will bring",
    ],
)
def test_a_you_will_have_heading_opens_the_requirements(heading: str) -> None:
    posting = f"Dev\n\n{heading}\n\n    Experience with C# and Docker\n"

    assert parse_jd(posting).required == ["C#", "Docker"]


@pytest.mark.parametrize("heading", ["You will have the opportunity to", "You will have access to"])
def test_a_you_will_have_offer_does_not_open_the_requirements(heading: str) -> None:
    posting = f"Dev\n\n{heading}\n\n    Experience with C# and Docker\n"

    assert parse_jd(posting).required == []


@pytest.mark.parametrize(
    "line",
    [
        "Hybrid, in-office or work from home.",
        "Remote position",
        "This is a hybrid, in-office role",
    ],
)
def test_a_work_arrangement_line_is_not_a_requirement(line: str) -> None:
    parsed = parse_jd(f"Dev\n\n## Requirements\n- C#\n- {line}\n")

    assert parsed.required == ["C#"]
    assert not parsed.unscored_required


@pytest.mark.parametrize(
    "line", ["Support for remote office networks", "Microsoft Office administration"]
)
def test_work_that_mentions_an_office_is_still_a_requirement(line: str) -> None:
    parsed = parse_jd(_one_line_posting(line))

    assert parsed.required or parsed.unscored_required


@pytest.mark.parametrize(
    "line,required,optional",
    [
        (
            "Understanding of Terraform, or the ability to learn Terraform quickly is required.",
            [],
            ["Terraform"],
        ),
        ("C#, Angular or the ability to learn React", ["C#", "Angular"], ["React"]),
        ("Experience with Docker or willing to learn it", [], ["Docker"]),
        ("Experience with Docker and the ability to learn quickly", ["Docker"], []),
    ],
)
def test_a_skill_that_may_be_learned_is_optional(
    line: str, required: list[str], optional: list[str]
) -> None:
    parsed = parse_jd(_one_line_posting(line))

    assert parsed.required == required
    assert parsed.nice_to_have == optional


@pytest.mark.parametrize(
    "sentence", ["Exposure to AWS or Microsoft Azure", "Azure or Google Cloud"]
)
def test_a_vendor_name_does_not_split_a_choice(sentence: str) -> None:
    terms = extract_skill_terms(sentence)

    assert len(terms) == 1
    assert " / " in terms[0]


@pytest.mark.parametrize(
    "line,row",
    [
        ("7+ years of hands-on full-stack software development experience.", "full-stack"),
        ("3+ years of professional full stack software development experience", "full stack"),
        ("5+ years of C# software engineering experience", "C#"),
    ],
)
def test_a_skill_framed_as_software_development_experience_is_rated_as_the_skill(
    line: str, row: str
) -> None:
    parsed = parse_jd(_one_line_posting(line))

    assert parsed.required_for_rating == [row]


@pytest.mark.parametrize(
    "phrase",
    [
        "full-stack software",  # "software" on its own is not framing
        "full-stack software development for mainframes",  # extra words are never dropped
    ],
)
def test_only_the_whole_software_development_pair_is_framing(phrase: str) -> None:
    assert reduce_to_terms(phrase) is None


@pytest.mark.parametrize(
    "line,row",
    [
        ("Experience with React or Zorblat.js.", "React / Zorblat.js"),
        ("Knowledge of Docker or Zorblat", "Docker / Zorblat"),
    ],
)
def test_a_choice_with_an_unknown_name_still_searches_for_the_known_skill(
    line: str, row: str
) -> None:
    parsed = parse_jd(_one_line_posting(line))

    assert parsed.required_for_rating == [row]


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        # "or similar CI servers" widens Jenkins to the group; "CI servers" is not a skill of its own
        (
            "CI/CD and DevOps tooling, including Jenkins or similar CI servers.",
            [
                "CI/CD",
                "DevOps",
                "Jenkins / Github Actions / Gitlab CI / Azure Devops / Teamcity / Octopus Deploy",
            ],
        ),
        ("Bruno, Postman, Insomnia, or similar API tools.", ["Bruno / Postman / Insomnia"]),
        ("Healthcare IT standards such as HL7 and FHIR.", ["HL7 / FHIR"]),
        (
            "Message queue technologies such as RabbitMQ, MSMQ, SQS, or ElasticMQ.",
            ["Message queue / RabbitMQ / MSMQ / SQS / ElasticMQ"],
        ),
        (
            "Experience building automated API and integration test suites",
            ["API", "Integration Testing"],
        ),
        ("Experience with distributed architectures", ["Distributed Systems"]),
        # Insomnia and Bruno are ordinary words: a skill only in a list beside another tool
        ("We use Insomnia", []),
        ("Insomnia kept me up at night", []),
    ],
)
def test_names_a_real_posting_listed_are_read_as_skills(sentence: str, expected: list[str]) -> None:
    assert extract_skill_terms(sentence) == expected
