"""``resume.json``: what the curation file chooses, and what can never appear (ADR 0040)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from jobomatic import bootstrap, paths
from jobomatic.interfaces.cli.main import main as cli_main
from jobomatic.learning.model import Kind, LearningItem, Provider
from jobomatic.presence import resume_site
from jobomatic.presence.resume_site import build_courses
from jobomatic.presence.resume_site_content import (
    CourseChoices,
    Curation,
    build_resume,
    load_curation,
    plain_text,
)
from jobomatic.profile import service
from jobomatic.profile.model import PresenceView, Project, Role, SkillGroup

GOLDEN = Path(__file__).resolve().parent / "golden" / "resume-site" / "resume.json"


def _curation_file() -> Path:
    return paths.profile_dir() / "resume-site.yaml"


def _record(name: str = "resume.json") -> Path:
    return paths.output_dir("profiles", platform="resume-site") / name


def _view(**changes: Any) -> PresenceView:
    values: dict[str, Any] = {
        "name": "Ada Example",
        "headline": "**Developer**",
        "summary": "Builds things.\n\n---",
    }
    values.update(changes)
    return PresenceView.model_validate(values)


def _build(view: PresenceView, **choices: Any) -> dict[str, Any]:
    return build_resume(view, Curation.model_validate(choices)).payload


def _role(title: str = "Developer", company: str = "Acme", *bullets: str) -> Role:
    return Role(title=title, company=company, bullets=list(bullets))


def _project(name: str, **changes: Any) -> Project:
    values: dict[str, Any] = {
        "name": name,
        "url": f"https://example.com/{name}",
        "description": "First sentence. Second sentence.",
    }
    values.update(changes)
    return Project.model_validate(values)


def _exported() -> dict[str, Any]:
    result = resume_site.run(apply=True)
    assert result.status == "ok", result.messages
    return json.loads(_record().read_text(encoding="utf-8"))


@pytest.fixture
def site(tmp_path: Path) -> Path:
    root = tmp_path / "website"
    (root / "site").mkdir(parents=True)
    (root / "site" / "index.html").write_text("<h1>Resume</h1>\n", encoding="utf-8")
    return root


# -- the demo vault ----------------------------------------------------------------------------


def test_the_demo_resume_matches_the_golden_file_and_its_schema() -> None:
    payload = _exported()
    assert _record().read_text(encoding="utf-8") == GOLDEN.read_text(encoding="utf-8")
    jsonschema.validate(payload, json.loads(resume_site.schema_text("resume.schema.json")))


def test_the_dry_run_lists_what_is_included_and_left_out(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cli_main(["export-resume-site"]) == 0
    said = capsys.readouterr().out
    assert "Role Senior Full-Stack Developer, Meridian Benefits Group: 2 of 5 bullet(s)" in said
    assert "Skills: 5 of" in said
    assert "left out, not certified: AI-200 (in_progress)" in said
    assert "Never exported: contact details, education" in said
    assert "role(s) not shown publicly" in said
    assert not _record().exists()


def test_without_a_curation_file_only_the_courses_are_exported() -> None:
    _curation_file().unlink()
    result = resume_site.run(apply=True)
    assert result.status == "ok", result.messages
    assert [p.name for p in result.written] == ["courses.json"]
    assert any("only the course list" in m.text and m.level == "note" for m in result.messages)
    assert result.data is not None and result.data.resume == ()


def test_the_comparison_names_the_parts_of_the_resume_that_changed() -> None:
    _exported()
    old = json.loads(_record().read_text(encoding="utf-8"))
    new = {**old, "tagline": "Another", "roles": []}
    found = resume_site.compare_resume(_record(), new)
    assert found.changed == ("roles", "tagline")
    assert resume_site.compare_resume(_record(), old).identical


@pytest.mark.parametrize("content", [b"not json", b"[]", b"\xff\xfe"])
def test_an_earlier_resume_that_cannot_be_compared_is_said_so(content: bytes) -> None:
    _record().parent.mkdir(parents=True)
    _record().write_bytes(content)
    assert resume_site.compare_resume(_record(), {}).problem


# -- what can never appear ---------------------------------------------------------------------


def test_legacy_roles_contact_fields_education_and_notes_are_not_exported() -> None:
    profile = bootstrap.load_profile()
    text = json.dumps(_exported())
    hidden = [r for r in profile.roles if r.effective_visibility().value == "private"]
    assert hidden and profile.education and profile.identity.differentiators
    for value in (
        profile.identity.email,
        profile.identity.phone,
        profile.identity.location + '"',
        *(r.company for r in hidden),
        *(b for r in hidden for b in r.bullets),
        *(e.credential for e in profile.education),
        *(e.institution for e in profile.education),
        *profile.identity.differentiators,
    ):
        assert value not in text, value


def test_a_hidden_role_cannot_be_picked() -> None:
    profile = bootstrap.load_profile()
    hidden = next(r for r in profile.roles if r.effective_visibility().value == "private")
    curation = Curation.model_validate({"roles": [{"title": hidden.title}]})
    with pytest.raises(ValueError, match="no public role"):
        build_resume(service.presence_view(profile), curation)


def _hidden_employer() -> str:
    profile = bootstrap.load_profile()
    return next(r.company for r in profile.roles if r.effective_visibility().value == "private")


def _refused(site: Path, kind: str) -> None:
    result = resume_site.run(site, apply=True)
    assert result.status == "refused", result.messages
    assert result.data is not None
    assert any(kind in f for f in result.data.findings), result.data.findings
    assert not _record().exists() and not _record("courses.json").exists()
    assert not (site / "site" / "data").exists() and not (site / "schemas").exists()


def _write_for_the_site(highlight: str) -> None:
    _curation_file().write_text(f"highlights:\n  - {json.dumps(highlight)}\n", encoding="utf-8")


def test_a_hidden_employer_in_text_written_for_the_site_stops_everything(site: Path) -> None:
    _write_for_the_site(f"Years at {_hidden_employer()} taught me a lot")
    _refused(site, "(an employer not shown publicly)")


def test_a_hidden_employer_typed_into_the_page_stops_the_export(site: Path) -> None:
    page = site / "site" / "index.html"
    page.write_text(f"<p>{_hidden_employer()}</p>\n", encoding="utf-8")
    _refused(site, "site/index.html:1 (an employer not shown publicly)")


def test_a_school_is_found_without_its_town(site: Path) -> None:
    education = paths.profile_dir() / "education.yaml"
    education.write_text(
        "education:\n- institution: Quillfeather College, Springfield\n"
        "  credential: Diploma\n  level: diploma\n",
        encoding="utf-8",
    )
    _write_for_the_site("Trained at Quillfeather College")
    _refused(site, "(a school)")


def test_a_training_site_listed_as_education_is_not_a_school(site: Path) -> None:
    education = paths.profile_dir() / "education.yaml"
    education.write_text(
        "education:\n- institution: Pluralsight\n  credential: Courses\n", encoding="utf-8"
    )
    _write_for_the_site("Learning on Pluralsight")
    assert resume_site.run(site).status == "ok"


def test_the_transcript_share_id_stops_the_export(site: Path) -> None:
    paths.private_dir().mkdir(parents=True, exist_ok=True)
    (paths.private_dir() / "sources.yaml").write_text(
        "mslearn_share_id: zq9share7id\n", encoding="utf-8"
    )
    _write_for_the_site("Transcript zq9share7id")
    _refused(site, "(the Microsoft Learn share id)")


def test_the_profile_email_in_text_written_for_the_site_stops_the_export(site: Path) -> None:
    _write_for_the_site(f"Write to {bootstrap.load_profile().identity.email}")
    _refused(site, "resume.json:")


# -- the curation file -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("taglin: typo\n", "taglin"),
        ("roles:\n- title: A\n  bulets: []\n", "bulets"),
        ("sections:\n  education: true\n", "education"),
        ("skills:\n- category: A\n  items: []\n", "skills.0.items"),
        ("tagline: [unclosed\n", "not valid YAML"),
        ("tagline: a\ntagline: b\n", "duplicate key"),
        ("version: 2\n", "version"),
    ],
)
def test_a_wrong_curation_file_is_an_error_that_says_where(text: str, said: str) -> None:
    _curation_file().write_text(text, encoding="utf-8")
    result = resume_site.run(apply=True)
    assert result.status == "error"
    assert said in result.messages[-1].text
    assert not _record("courses.json").exists()


def test_an_empty_curation_file_takes_the_defaults() -> None:
    _curation_file().write_text("", encoding="utf-8")
    assert load_curation(_curation_file()) == Curation()


def test_a_section_turned_off_is_empty() -> None:
    view = _view(roles=[_role()], projects=[_project("a")])
    payload = _build(view, sections={"roles": False, "projects": False}, highlights=["x"])
    assert (payload["roles"], payload["projects"], payload["highlights"]) == ([], [], ["x"])


# -- roles -------------------------------------------------------------------------------------


def test_bullets_are_picked_by_how_they_begin_in_the_order_given() -> None:
    view = _view(roles=[_role("Developer", "Acme", "**Built** one", "Tested two", "Ran three")])
    payload = _build(view, roles=[{"title": "Developer", "bullets": ["Ran", "Built one"]}])
    assert payload["roles"][0]["bullets"] == ["Ran three", "Built one"]


@pytest.mark.parametrize(
    ("picks", "said"),
    [
        (["Missing"], "no bullet begins"),
        ([""], "no bullet begins"),
        (["Built"], "more than one bullet begins"),
        (["Built one", "Built one"], "chosen twice"),
    ],
)
def test_a_bullet_pick_must_match_exactly_one(picks: list[str], said: str) -> None:
    view = _view(roles=[_role("Developer", "Acme", "Built one", "Built two")])
    with pytest.raises(ValueError, match=said):
        _build(view, roles=[{"title": "Developer", "bullets": picks}])


def test_two_roles_with_one_title_need_their_company() -> None:
    view = _view(roles=[_role("Developer", "Acme", "a"), _role("Developer", "Globex", "b")])
    with pytest.raises(ValueError, match="add its company"):
        _build(view, roles=[{"title": "Developer"}])
    payload = _build(view, roles=[{"title": "Developer", "company": "Globex", "show": False}])
    assert [r["company"] for r in payload["roles"]] == ["Acme"]


def test_the_same_role_cannot_be_chosen_twice() -> None:
    view = _view(roles=[_role()])
    picks = [{"title": "Developer"}, {"title": "Developer", "company": "Acme"}]
    with pytest.raises(ValueError, match="chosen twice"):
        _build(view, roles=picks)


def test_a_long_role_with_no_picks_is_warned_about() -> None:
    view = _view(roles=[_role("Developer", "Acme", *(f"Did {n}" for n in range(9)))])
    assert any("all 9 bullets" in w for w in build_resume(view, Curation()).warnings)
    picked = Curation.model_validate({"roles": [{"title": "Developer", "bullets": ["Did 1"]}]})
    assert not any("bullets" in w for w in build_resume(view, picked).warnings)


# -- skills, certifications and projects -------------------------------------------------------


SKILLS = [
    "C# (generics, delegates)",
    "GraphQL (course-level)",
    "Virtual Machines (lab-level)",
    "Angular (12 in production, newer coursework)",
    "Docker",
    "Python (tooling)",
    "Python (web)",
]


def _skills_view() -> PresenceView:
    return _view(skill_groups=[SkillGroup(category="All", skills=SKILLS)])


def _pick(*items: str) -> list[dict[str, Any]]:
    return [{"category": "Chosen", "items": list(items)}]


def test_a_skill_is_published_as_written_and_detail_may_be_dropped() -> None:
    payload = _build(_skills_view(), skills=_pick("C#", "Docker", "GraphQL (course-level)"))
    assert payload["skills"][0]["items"] == ["C#", "Docker", "GraphQL (course-level)"]


@pytest.mark.parametrize("short", ["GraphQL", "Virtual Machines", "Angular", "Python"])
def test_a_level_cannot_be_dropped_and_a_shared_name_is_not_guessed(short: str) -> None:
    with pytest.raises(ValueError, match="write it as in the profile"):
        _build(_skills_view(), skills=_pick(short))


@pytest.mark.parametrize("items", [("Rust",), ("docker",), ("Docker", "Docker")])
def test_a_skill_must_be_in_the_profile_and_chosen_once(items: tuple[str, ...]) -> None:
    with pytest.raises(ValueError, match="not a public skill|chosen twice"):
        _build(_skills_view(), skills=_pick(*items))


def test_only_certified_certifications_are_exported() -> None:
    payload = _exported()
    assert [c["code"] for c in payload["certifications"]] == ["AZ-900"]
    assert set(payload["certifications"][0]) == {"code", "date", "url"}


def test_private_repositories_are_left_out_and_cannot_be_picked() -> None:
    view = _view(projects=[_project("open"), _project("closed", repo_private=True)])
    assert [p["name"] for p in _build(view)["projects"]] == ["open"]
    with pytest.raises(ValueError, match="private repository"):
        _build(view, projects=[{"name": "closed"}])
    with pytest.raises(ValueError, match="no public project"):
        _build(view, projects=[{"name": "gone"}])


def test_a_project_shows_its_first_sentence_or_the_text_written_for_the_site() -> None:
    view = _view(projects=[_project("a"), _project("b")])
    picks = [{"name": "b"}, {"name": "a", "description": "Written here."}]
    shown = _build(view, projects=picks)["projects"]
    assert [p["description"] for p in shown] == ["First sentence.", "Written here."]


CREDENTIAL = "https://learn.microsoft.com/api/credentials/share/en-ca/SarahQuill-1/x"


def _certify(url: str = CREDENTIAL) -> None:
    (paths.profile_dir() / "certifications.yaml").write_text(
        "certifications:\n- visibility: public\n  code: AZ-900\n  status: certified\n  date: 2026-04-18\n"
        f"  credential_url: {url}\n",
        encoding="utf-8",
    )
    paths.private_dir().mkdir(parents=True, exist_ok=True)
    (paths.private_dir() / "pii-terms.json").write_text(
        json.dumps({"names": ["SarahQuill"]}), encoding="utf-8"
    )


def test_a_verification_link_is_left_out_unless_asked_for(site: Path) -> None:
    _certify()
    _curation_file().write_text("", encoding="utf-8")
    result = resume_site.run(site, apply=True)
    assert result.status == "ok", result.messages
    assert "SarahQuill" not in _record().read_text(encoding="utf-8")
    assert "without verification links" in resume_site.render(result.data)


def test_a_link_asked_for_may_hold_a_listed_name_there_and_nowhere_else(site: Path) -> None:
    _certify()
    _curation_file().write_text("certification_links: true\n", encoding="utf-8")
    page = site / "site" / "index.html"
    page.write_text(f"<a href='{CREDENTIAL}'>verify</a>\n", encoding="utf-8")
    result = resume_site.run(site)
    assert result.status == "ok", result.messages
    page.write_text(f"<a href='{CREDENTIAL}'>SarahQuill</a>\n", encoding="utf-8")
    _refused(site, "site/index.html:1 (names)")


def test_an_email_inside_a_chosen_link_still_stops_the_export(site: Path) -> None:
    email = bootstrap.load_profile().identity.email
    _certify(f"{CREDENTIAL}?by={email}")
    _curation_file().write_text("certification_links: true\n", encoding="utf-8")
    _refused(site, "(emails)")


# -- text and links ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("marked", "plain"),
    [
        ("**Azure:** Cosmos DB", "Azure: Cosmos DB"),
        ("see [the ADR](docs/adr.md) here", "see the ADR here"),
        ("*(completed)* and `code`", "(completed) and code"),
        ("One.\n\n---", "One."),
        ("C#, 2 * 3 * 4, __init__ and snake_case", "C#, 2 * 3 * 4, __init__ and snake_case"),
    ],
)
def test_markdown_is_removed_and_ordinary_text_is_kept(marked: str, plain: str) -> None:
    assert plain_text(marked) == plain


def test_links_are_given_a_scheme() -> None:
    payload = _build(_view(pluralsight="app.pluralsight.com/profile/ada"))
    assert payload["links"]["pluralsight"] == "https://app.pluralsight.com/profile/ada"
    assert payload["links"]["github"] == ""


@pytest.mark.parametrize("link", ["http://example.com", "javascript://x", "a b.example.com"])
def test_a_link_that_is_not_https_is_an_error(link: str) -> None:
    with pytest.raises(ValueError, match="not an https address"):
        _build(_view(github=link))


@pytest.mark.parametrize("text", ["{course_count} courses", "see <github-user>"])
def test_an_unfilled_placeholder_is_an_error(text: str) -> None:
    with pytest.raises(ValueError, match="unfilled placeholder"):
        _build(_view(summary=text))


# -- course choices ----------------------------------------------------------------------------


def _item(slug: str, topic: str) -> LearningItem:
    return LearningItem(
        id=f"pluralsight:{slug}",
        provider=Provider.PLURALSIGHT,
        kind=Kind.COURSE,
        title=slug,
        url=f"https://app.pluralsight.com/{slug}",
        topics=[topic],
    )


def test_courses_can_be_left_out_and_topics_renamed() -> None:
    choices = CourseChoices(exclude=["pluralsight:b"], topic_names={"Old": "New"})
    built = build_courses([_item("a", "Old"), _item("b", "Old")], choices)
    assert built.excluded == 1
    (topic,) = built.payload["topics"]
    assert (topic["id"], topic["name"], len(topic["items"])) == ("new", "New", 1)


@pytest.mark.parametrize(
    ("choices", "said"),
    [
        (CourseChoices(exclude=["pluralsight:gone"]), "do not exist"),
        (CourseChoices(topic_names={"Gone": "New"}), "do not exist"),
        (CourseChoices(topic_names={"A": "B"}), "two topics one name"),
        (CourseChoices(topic_names={"A": " "}), "empty name"),
    ],
)
def test_a_course_choice_that_cannot_be_applied_is_an_error(
    choices: CourseChoices, said: str
) -> None:
    with pytest.raises(ValueError, match=said):
        build_courses([_item("a", "A"), _item("b", "B")], choices)
