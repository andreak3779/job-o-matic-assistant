"""The general IT resume: built from the profile, one DOCX, from the command line and MCP."""

from __future__ import annotations

from pathlib import Path

import pytest

from jobomatic import applications, bootstrap
from jobomatic.commands import it_resume
from jobomatic.documents.service import DocumentError
from jobomatic.interfaces.cli.main import main
from jobomatic.interfaces.mcp.server import generate_it_resume
from jobomatic.learning.model import LearningItem
from jobomatic.profile import service as profile_service
from jobomatic.profile.model import ITSkillLine, Profile
from scripts import golden_outputs


def _default() -> Path:
    return it_resume.default_path(bootstrap.load_profile().identity.name)


def _with_it_wording() -> Profile:
    profile = bootstrap.load_profile()
    profile.identity.it_headline = "IT Professional | Databases"
    profile.identity.it_summary = ["Knows databases."]
    profile.skills.it_lines = [ITSkillLine(label="Databases", skills="SQL Server, T-SQL")]
    profile.resume_roles[0].it_bullets = ["Ran the servers."]
    for project in profile.projects:
        project.it_bullets = []
    profile.projects[0].it_bullets = ["Built it."]
    profile.projects[0].it_subtitle = "Bash"
    profile.education[0].it_resume = False
    return profile


def test_the_command_writes_the_docx_and_a_pdf_from_the_profile_and_logs_nothing() -> None:
    assert main(["generate-it-resume"]) == 0
    assert main(["generate-it-resume"]) == 0
    assert sorted(_default().parent.iterdir()) == [_default(), _default().with_suffix(".pdf")]
    assert bootstrap.load_profile().identity.name.upper() in golden_outputs.docx_text(_default())
    assert applications.load_applications() == []


def test_the_mcp_tool_writes_the_same_file() -> None:
    blocks = generate_it_resume()
    assert _default().is_file()
    assert _default().name in blocks[0].text


def test_the_it_fields_replace_the_platform_wording() -> None:
    profile = _with_it_wording()
    resume = it_resume.content(profile, [])
    assert resume.tagline == "IT Professional | Databases"
    assert resume.summary == ["Knows databases."]
    assert [line.label for line in resume.skills] == ["Databases"]
    assert resume.experience[0].bullets == ["Ran the servers."]
    assert [(p.name, p.subtitle) for p in resume.projects] == [(profile.projects[0].name, "Bash")]
    assert len(resume.education) == len(profile.education) - 1


def test_counts_are_filled_from_the_learning_data() -> None:
    profile = _with_it_wording()
    profile.resume_roles[0].it_bullets = ["Completed {pluralsight_courses} courses."]
    course = LearningItem.model_construct(
        provider=it_resume.Provider.PLURALSIGHT, kind=it_resume.Kind.COURSE
    )
    resume = it_resume.content(profile, [course, course])
    assert resume.experience[0].bullets == ["Completed 2 courses."]


@pytest.mark.parametrize("placeholder", ["{pluralsight_courses}", "{courses}"])
def test_a_count_that_cannot_be_filled_is_refused(placeholder: str) -> None:
    profile = _with_it_wording()
    profile.identity.it_summary = [f"Completed {placeholder} courses."]
    with pytest.raises(DocumentError):
        it_resume.content(profile, [])


def test_the_it_wording_never_reaches_the_public_view() -> None:
    view = profile_service.presence_view(_with_it_wording()).model_dump_json()
    for private in (
        "IT Professional | Databases",
        "Knows databases.",
        "Ran the servers.",
        "Built it.",
    ):
        assert private not in view


def test_no_pdf_writes_only_the_docx() -> None:
    assert main(["generate-it-resume", "--no-pdf"]) == 0
    assert list(_default().parent.iterdir()) == [_default()]
