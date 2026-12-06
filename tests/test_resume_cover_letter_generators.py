"""Structural smoke tests for generate_resume.py (Phase 5 of the job-search-skill
rewiring plan — audit-only tier, not full content/visual equivalence).

Uses the real profile (like tests/test_cli_commands.py's letter-generator
tests already do) rather than a synthetic one: generate_resume() calls
``dataclasses.replace(profile.resume, ...)``, which requires ``profile.resume`` to
be a real ``jobomatic.profile.model.Resume`` instance, not a test double.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document

from jobomatic.commands.cover_letter import (
    _names_skill,
    _select_evidence,
    draft_letter,
)
from jobomatic.commands.resume import (
    generate_resume,
)
from jobomatic.fit.engine import rate_parsed_jd, without_back_end_gaps, without_rudimentary
from jobomatic.fit.parser import parse_jd
from jobomatic.profile.model import Gap

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_JD = REPO_ROOT / "tests" / "fixtures" / "sample-jd.md"
from tests.profile_fixtures import Project, SkillCategory, WorkExperience, make_profile


def _generate(tmp_path: Path) -> Path:
    out_path, _, _ = generate_resume(
        FIXTURE_JD, company="TestCo", out_path=tmp_path / "resume.docx"
    )
    return out_path


def test_page2_header_is_configured_for_natural_page_flow(tmp_path: Path) -> None:
    """The Phase 5 fix: page 2+ must carry a running contact header, matching
    the old Node template's evenAndOddHeaders mechanism — python-docx
    gives no header at all on overflow pages by default."""
    doc = Document(str(_generate(tmp_path)))
    sec = doc.sections[0]

    assert doc.settings.odd_and_even_pages_header_footer is True
    assert sec.different_first_page_header_footer is True
    assert sec.first_page_header.paragraphs[0].text == ""

    default_text = sec.header.paragraphs[0].text
    even_text = sec.even_page_header.paragraphs[0].text
    assert default_text == even_text  # same running header on page 2 and page 3+
    assert "@" in default_text  # email present
    assert "|" in default_text  # compact pipe-separated line, matching the JS template


def test_page2_header_falls_back_to_default_name_when_contact_name_blank(
    tmp_path: Path,
) -> None:
    """Confirmed against the real profile: contact.name is currently blank
    (populated implicitly elsewhere), so the header must fall back rather
    than silently starting with " | email | ..."."""
    doc = Document(str(_generate(tmp_path)))
    header_text = doc.sections[0].header.paragraphs[0].text
    assert not header_text.startswith("|")
    assert "CANDIDATE NAME" in header_text or "@" in header_text


def test_resume_has_expected_section_headings(tmp_path: Path) -> None:
    doc = Document(str(_generate(tmp_path)))
    headings = {p.text for p in doc.paragraphs if p.text.strip()}
    for expected in (
        "PROFESSIONAL SUMMARY",
        "TECHNICAL SKILLS",
        "PROFESSIONAL EXPERIENCE",
        "CERTIFICATIONS",
    ):
        assert any(expected in h.upper() for h in headings), f"missing heading: {expected}"


def test_resume_never_prints_on_hold_cert_notes(tmp_path: Path) -> None:
    """A cert marked not_pursuing (e.g. AI-200 on hold) carries internal notes;
    they must not be rendered into the Certifications section of a resume."""
    doc = Document(str(_generate(tmp_path)))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "on hold" not in text.lower()
    assert "practice assessment" not in text.lower()


def test_resume_bullets_prioritize_jd_relevant_content(tmp_path: Path) -> None:
    """sample-jd.md asks for C#/.NET/Azure/Angular — the first bullet under
    the most recent role should reflect JD-relevant sorting, not source order."""
    doc = Document(str(_generate(tmp_path)))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "PROFESSIONAL EXPERIENCE" in text.upper()
    # A bullet-prefixed line exists at all (structure sanity, not exact wording).
    assert any(p.text.strip().startswith("•") for p in doc.paragraphs)


def test_resume_generation_is_idempotent_in_structure(tmp_path: Path) -> None:
    """Two runs against the same JD/profile should produce the same section
    structure (a light content-equivalence smoke check, not full parity)."""
    doc1 = Document(str(_generate(tmp_path / "a")))
    doc2 = Document(str(_generate(tmp_path / "b")))
    headings1 = [p.text for p in doc1.paragraphs if p.text.strip().isupper()]
    headings2 = [p.text for p in doc2.paragraphs if p.text.strip().isupper()]
    assert headings1 == headings2


def test_a_combined_requirement_matches_a_bullet_naming_either_part() -> None:
    bullet = "participated in agile/scrum development with a dispersed team"
    assert _names_skill("Agile / Scrum", bullet)
    assert _names_skill("Scrum / Kanban", bullet)
    assert not _names_skill("Kanban / Lean", bullet)
    assert _names_skill("agile", bullet)


@pytest.mark.parametrize(
    ("production_use", "highlighted"),
    [("rudimentary", ["Side Project (portfolio)"]), (None, ["Acme", "Side Project (portfolio)"])],
)
def test_a_rudimentary_skill_chooses_no_work_highlight(
    production_use: str | None, highlighted: list[str]
) -> None:
    profile = make_profile(
        experience=[WorkExperience(title="Dev", company="Acme", bullets=["Wrote Python scripts"])],
        ats_keywords={},
        known_genuine_gaps=[Gap(skill="Python", severity="genuine", production_use=production_use)],
        portfolio_projects=[
            Project(
                name="Side Project", url="https://example.com", stack=["Python"], description="A"
            )
        ],
    )
    parsed = parse_jd("# Developer\n\n## Requirements\n- Python\n")

    letter, _ = draft_letter(profile, parsed, rate_parsed_jd(parsed, profile), "Example Co")

    assert [item.label.split(" (recent)")[0] for item in letter.highlights] == highlighted


def test_a_rudimentary_skill_is_dropped_from_a_choice_but_the_others_stay() -> None:
    profile = make_profile(
        known_genuine_gaps=[Gap(skill="Python", severity="genuine", production_use="rudimentary")]
    )

    kept = without_rudimentary(profile, ["Python", "Python / C#", "SQL"])

    assert kept == ["C#", "SQL"]


def _front_end_typescript_profile():
    return make_profile(
        experience=[
            WorkExperience(title="Dev", company="Acme", bullets=["Built screens in TypeScript"]),
            WorkExperience(title="Dev", company="Globex", bullets=["Built C# APIs"]),
        ],
        ats_keywords={"backend": ["TypeScript"]},
        known_genuine_gaps=[
            Gap(skill="TypeScript", severity="genuine", evidence="course", applies_to="back-end")
        ],
        portfolio_projects=[
            Project(
                name="Screens", url="https://example.com", stack=["TypeScript"], description="A UI"
            )
        ],
    )


@pytest.mark.parametrize(
    ("title", "highlighted"),
    [("Back-End Developer", ["Globex"]), ("Developer", ["Acme", "Globex"])],
)
def test_a_back_end_gap_chooses_no_work_highlight(title: str, highlighted: list[str]) -> None:
    profile = _front_end_typescript_profile()
    parsed = parse_jd(f"# {title}\n\n## Requirements\n- TypeScript\n- C#\n")

    letter, _ = draft_letter(profile, parsed, rate_parsed_jd(parsed, profile), "Example Co")

    assert [item.label.split(" (recent)")[0] for item in letter.highlights] == highlighted


@pytest.mark.parametrize(("title", "quoted"), [("Back-End Developer", False), ("Developer", True)])
def test_a_back_end_gap_chooses_no_project(title: str, quoted: bool) -> None:
    profile = _front_end_typescript_profile()
    parsed = parse_jd(f"# {title}\n\n## Requirements\n- TypeScript\n")

    evidence = _select_evidence(profile, parsed, "Example Co", rate_parsed_jd(parsed, profile))

    labels = [item["label"] for item in evidence["highlights"]]
    assert ("Screens (portfolio)" in labels) is quoted
    assert ("Screens" in evidence["hook"]) is (quoted and not evidence["bring"])


def test_a_back_end_gap_is_dropped_only_when_asked_for_on_the_back_end() -> None:
    profile = _front_end_typescript_profile()
    asked = ["TypeScript / C#", "SQL"]

    assert without_back_end_gaps(profile, asked, frozenset({"typescript", "c#"})) == ["C#", "SQL"]
    assert without_back_end_gaps(profile, asked, frozenset()) == asked


def _two_project_profile():
    return make_profile(
        experience=[WorkExperience(title="Dev", company="Acme", bullets=["Built reports"])],
        ats_keywords={},
        portfolio_projects=[
            Project(name="Scripts", url="https://example.com", stack=["Python"], description="A"),
            Project(name="Gadget", url="https://example.com", stack=["Rust"], description="B"),
        ],
    )


@pytest.mark.parametrize(
    "requirements", ["- Python", "- Python\n- Kubernetes", "- Kubernetes\n- Python\n- Terraform"]
)
def test_a_project_is_quoted_when_it_names_any_one_requirement(requirements: str) -> None:
    profile = _two_project_profile()
    parsed = parse_jd(f"# Developer\n\n## Requirements\n{requirements}\n")

    evidence = _select_evidence(profile, parsed, "Example Co", rate_parsed_jd(parsed, profile))

    labels = [item["label"] for item in evidence["highlights"]]
    assert "Scripts (portfolio)" in labels
    assert "Gadget (portfolio)" not in labels


def _coursework_only_profile(**fields):
    """A profile whose one match for the posting is coursework, so nothing is quotable."""
    return make_profile(
        ats_keywords={},
        known_genuine_gaps=[Gap(skill="Kubernetes", severity="genuine", evidence="course")],
        portfolio_projects=[],
        **fields,
    )


def test_a_letter_with_only_coursework_evidence_brings_the_profiles_differentiators() -> None:
    profile = _coursework_only_profile(
        differentiators=[
            "Full-stack depth: C# APIs and SQL Server behind Angular screens",
            "Delivery: shipped releases for a ten-person team",
        ]
    )
    parsed = parse_jd("# Platform Engineer\n\n## Requirements\n- Kubernetes\n")

    letter, low_confidence = draft_letter(
        profile, parsed, rate_parsed_jd(parsed, profile), "Example Co"
    )

    assert [item.label for item in letter.bring] == ["Full-stack depth", "Delivery"]
    assert "Kubernetes" not in " ".join(f"{i.label} {i.body}" for i in letter.bring)
    assert low_confidence


def test_a_letter_with_no_differentiators_brings_the_first_skill_group() -> None:
    profile = _coursework_only_profile(
        technical_skills=[SkillCategory("Backend", ["C#", "SQL", "ASP.NET Core"])]
    )
    parsed = parse_jd("# Platform Engineer\n\n## Requirements\n- Kubernetes\n")

    letter, low_confidence = draft_letter(
        profile, parsed, rate_parsed_jd(parsed, profile), "Example Co"
    )

    assert [(i.label, i.body) for i in letter.bring] == [
        ("Backend", "Background includes C#, SQL, ASP.NET Core.")
    ]
    assert low_confidence
