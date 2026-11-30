"""``jobo export-resume-site``: the course list for the resume website (ADR 0040)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from jobomatic import bootstrap, paths
from jobomatic.interfaces.cli.main import main as cli_main
from jobomatic.learning.model import Kind, LearningItem, Provider
from jobomatic.presence import resume_site
from jobomatic.presence.resume_site import build_courses, serialize

GOLDEN = Path(__file__).resolve().parent / "golden" / "resume-site" / "courses.json"
LINK = "https://app.pluralsight.com/library/courses/"


def _item(slug: str, *topics: str, **changes: object) -> LearningItem:
    values: dict[str, object] = {
        "id": f"pluralsight:{slug}",
        "provider": Provider.PLURALSIGHT,
        "kind": Kind.COURSE,
        "title": slug.replace("-", " ").title(),
        "url": LINK + slug,
        "topics": list(topics),
    }
    values.update(changes)
    return LearningItem.model_validate(values)


def _record() -> Path:
    return paths.output_dir("profiles", platform="resume-site") / "courses.json"


def _terms(**terms: list[str]) -> None:
    paths.private_dir().mkdir(parents=True, exist_ok=True)
    (paths.private_dir() / "pii-terms.json").write_text(json.dumps(terms), encoding="utf-8")


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A minimal checkout of the website, with the demo person's public name and links."""
    profile = bootstrap.load_profile().identity
    root = tmp_path / "website"
    (root / "site").mkdir(parents=True)
    (root / "site" / "index.html").write_text(
        f"<h1>{profile.name}</h1>\n<a href='{profile.linkedin}'>LinkedIn</a>\n", encoding="utf-8"
    )
    return root


def _add_to_page(site: Path, text: str) -> None:
    page = site / "site" / "index.html"
    page.write_text(page.read_text(encoding="utf-8") + text + "\n", encoding="utf-8")


def _nothing_written(site: Path) -> bool:
    return not (
        _record().exists() or (site / "site" / "data").exists() or (site / "schemas").exists()
    )


# -- the list ----------------------------------------------------------------------------------


def test_items_are_grouped_by_topic_in_a_fixed_order() -> None:
    items = [
        _item("zebra", "testing"),
        _item("apple", "testing"),
        _item("lab-one", "Angular", kind=Kind.LAB),
    ]
    topics = build_courses(items).payload["topics"]
    assert [t["name"] for t in topics] == ["Angular", "testing"]
    assert [i["title"] for i in topics[1]["items"]] == ["Apple", "Zebra"]
    assert topics[0]["items"] == [{"title": "Lab One", "kind": "lab", "url": LINK + "lab-one"}]


def test_the_order_of_the_stored_items_does_not_change_the_bytes() -> None:
    items = [
        _item("one", "B"),
        _item("two", "A"),
        _item("same-a", "A", title="Same"),
        _item("same-b", "A", title="Same"),
    ]
    assert serialize(build_courses(items).payload) == serialize(build_courses(items[::-1]).payload)


def test_only_pluralsight_items_are_exported() -> None:
    learn = _item("module", "A", id="mslearn:x", provider=Provider.MSLEARN, kind=Kind.MODULE)
    topics = build_courses([_item("kept", "A"), learn]).payload["topics"]
    assert [i["title"] for t in topics for i in t["items"]] == ["Kept"]


def test_only_the_title_kind_and_link_leave_the_vault() -> None:
    item = _item("kept", "A", summary="a private note", source="export.html", duration_minutes=5)
    (exported,) = build_courses([item]).payload["topics"][0]["items"]
    assert set(exported) == {"title", "kind", "url"}


def test_topic_ids_are_safe_and_unique() -> None:
    names = ["C# & .NET", "C .NET", "(C) NET", "!!!"]
    items = [_item(f"c{n}", name) for n, name in enumerate(names)]
    ids = [t["id"] for t in build_courses(items).payload["topics"]]
    assert len(set(ids)) == len(names)
    schema = json.loads(resume_site.schema_text())
    jsonschema.validate(build_courses(items).payload, schema)


def test_missing_topics_and_links_are_reported_not_hidden() -> None:
    built = build_courses(
        [_item("no-topic"), _item("two", "B", "A"), _item("no-link", "A", url=None)]
    )
    assert [t["name"] for t in built.payload["topics"]] == ["B", "Other"]
    warnings = "\n".join(built.warnings)
    assert "no link" in warnings and "pluralsight:no-link" in warnings
    assert "no topic" in warnings
    assert "several topics" in warnings


@pytest.mark.parametrize(
    "link",
    [
        "https://example.com/course",
        "http://app.pluralsight.com/x",
        "https://app.pluralsight.com.example.com/x",
        "javascript:alert(1)",
    ],
)
def test_a_link_off_pluralsight_is_an_error(link: str) -> None:
    with pytest.raises(ValueError, match="pluralsight:bad"):
        build_courses([_item("bad", "A", url=link)])
    schema = json.loads(resume_site.schema_text())
    payload = build_courses([_item("good", "A")]).payload
    payload["topics"][0]["items"][0]["url"] = link
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, schema)


def test_a_pluralsight_item_that_is_not_a_course_or_lab_is_an_error() -> None:
    with pytest.raises(ValueError, match="only courses and labs"):
        build_courses([_item("path", "A", kind=Kind.LEARNING_PATH)])


def test_an_item_without_a_title_is_an_error() -> None:
    with pytest.raises(ValueError, match="pluralsight:blank"):
        build_courses([_item("blank", "A", title=" ")])


def test_an_empty_topic_counts_as_no_topic() -> None:
    built = build_courses([_item("blank-topic", "")])
    assert [t["name"] for t in built.payload["topics"]] == ["Other"]
    assert any("no topic" in w for w in built.warnings)


# -- the command -------------------------------------------------------------------------------


def test_the_demo_vault_matches_the_golden_file() -> None:
    result = resume_site.run(apply=True)
    assert result.status == "ok", result.messages
    text = _record().read_text(encoding="utf-8")
    assert text == GOLDEN.read_text(encoding="utf-8")
    jsonschema.validate(json.loads(text), json.loads(resume_site.schema_text()))
    assert result.data is not None
    assert result.data.courses + result.data.labs == 23


def test_a_dry_run_writes_nothing(site: Path) -> None:
    result = resume_site.run(site)
    assert result.status == "ok", result.messages
    assert result.written == ()
    assert _nothing_written(site)
    assert "Dry run: nothing was written" in resume_site.render(result.data)


def test_apply_with_a_site_writes_the_record_the_data_and_the_schema(site: Path) -> None:
    result = resume_site.run(site, apply=True)
    expected = set()
    for name in ("courses", "resume"):
        record = _record().with_name(f"{name}.json")
        data = site / "site" / "data" / f"{name}.json"
        schema = site / "schemas" / f"{name}.schema.json"
        assert data.read_bytes() == record.read_bytes()
        assert schema.read_text(encoding="utf-8") == resume_site.schema_text(schema.name)
        expected |= {record, data, schema}
    assert set(result.written) == expected
    assert not list(site.rglob("*.tmp"))


def test_a_second_run_changes_nothing(site: Path) -> None:
    resume_site.run(site, apply=True)
    first = _record().read_bytes()
    again = resume_site.run(site, apply=True)
    assert again.written == ()
    assert _record().read_bytes() == first
    assert again.data is not None
    assert all(c.identical for c in again.data.comparisons)


def test_the_comparison_names_what_was_added_removed_and_changed() -> None:
    old = build_courses([_item("stays", "A"), _item("goes", "A"), _item("moves", "A")]).payload
    new = build_courses([_item("stays", "A"), _item("arrives", "A"), _item("moves", "B")]).payload
    _record().parent.mkdir(parents=True)
    _record().write_text(serialize(old), encoding="utf-8")
    found = resume_site.compare(_record(), new)
    assert (found.added, found.removed, found.changed) == (("Arrives",), ("Goes",), ("Moves",))
    assert not found.identical


@pytest.mark.parametrize("content", [b"not json", b'{"topics": 3}', b"[]", b"\xff\xfe"])
def test_an_earlier_file_that_cannot_be_compared_is_said_so(content: bytes) -> None:
    _record().parent.mkdir(parents=True)
    _record().write_bytes(content)
    result = resume_site.run()
    assert result.data is not None
    assert result.data.comparisons[0].problem
    assert "could not be compared" in resume_site.render(result.data)


def test_a_folder_that_is_not_the_website_is_refused(tmp_path: Path) -> None:
    result = resume_site.run(tmp_path, apply=True)
    assert result.status == "error"
    assert "site/index.html" in result.messages[-1].text
    assert not _record().exists()


def test_empty_learning_data_cannot_blank_the_website(site: Path) -> None:
    store = bootstrap.learning_store()
    store.save([])
    result = resume_site.run(site, apply=True)
    assert result.status == "error"
    assert _nothing_written(site)


# -- the privacy check -------------------------------------------------------------------------


def _refused(site: Path, kind: str) -> str:
    result = resume_site.run(site, apply=True)
    assert result.status == "refused", result.messages
    assert result.exit_code == 2
    assert _nothing_written(site)
    assert result.data is not None and not result.data.applied
    findings = "\n".join(result.data.findings)
    assert kind in findings, findings
    return resume_site.render(result.data) + "\n".join(m.text for m in result.messages)


def test_the_profile_email_on_the_website_stops_the_export(site: Path) -> None:
    email = bootstrap.load_profile().identity.email
    _add_to_page(site, f"<a href='mailto:{email}'>write</a>")
    said = _refused(site, "(email)")
    assert email not in said


def test_the_profile_phone_in_another_format_stops_the_export(site: Path) -> None:
    _add_to_page(site, "tel: 410.555.0142")
    assert "410" not in _refused(site, "(phones)").split("Privacy check")[1]


def test_any_published_file_is_checked(site: Path) -> None:
    (site / "site" / "scripts").mkdir()
    (site / "site" / "scripts" / "index.js").write_text(
        "// someone@example.org\n", encoding="utf-8"
    )
    _refused(site, "site/scripts/index.js:1 (email)")


def test_another_linkedin_address_stops_the_export_but_the_own_one_does_not(site: Path) -> None:
    assert resume_site.run(site).status == "ok"
    _add_to_page(site, "https://www.linkedin.com/in/somebody-else")
    _refused(site, "(linkedin_url)")


def test_a_listed_name_stops_the_export_but_the_current_name_does_not(site: Path) -> None:
    name = bootstrap.load_profile().identity.name
    _terms(names=[name, name.split()[0], "Quillfeather"])
    assert resume_site.run(site).status == "ok"
    _add_to_page(site, "<!-- quillfeather -->")
    said = _refused(site, "(names)")
    assert "quillfeather" not in said.casefold()


def test_a_private_value_in_a_course_title_stops_the_export(site: Path) -> None:
    _terms(names=["Quillfeather"])
    store = bootstrap.learning_store()
    store.save([*store.load(), _item("sneaky", "A", title="Notes by Quillfeather")])
    _refused(site, "courses.json:")


def test_the_file_being_replaced_does_not_block_its_own_replacement(site: Path) -> None:
    data = site / "site" / "data" / "courses.json"
    data.parent.mkdir()
    data.write_text('{"note": "someone@example.org"}', encoding="utf-8")
    result = resume_site.run(site, apply=True)
    assert result.status == "ok", result.messages
    assert "someone@example.org" not in data.read_text(encoding="utf-8")


def test_a_missing_private_list_is_a_warning() -> None:
    result = resume_site.run()
    assert any("no private list" in m.text for m in result.messages)


@pytest.mark.parametrize("extra", [[], ["{surname}1999"]])
def test_a_private_list_with_only_the_current_name_is_a_warning(extra: list[str]) -> None:
    name = bootstrap.load_profile().identity.name
    _terms(names=[name, *(e.format(surname=name.split()[-1]) for e in extra)])
    result = resume_site.run()
    assert any("may not detect a different name" in m.text for m in result.messages)


def test_a_private_list_with_a_different_name_gives_no_name_warning() -> None:
    _terms(names=["Quillfeather"])
    result = resume_site.run()
    assert not any("different name" in m.text for m in result.messages)


def test_a_broken_private_list_stops_the_export() -> None:
    _terms()
    (paths.private_dir() / "pii-terms.json").write_text('{"nicknames": []}', encoding="utf-8")
    result = resume_site.run(apply=True)
    assert result.status == "error"
    assert not _record().exists()


def test_a_file_that_is_not_text_is_named(site: Path) -> None:
    (site / "site" / "photo.png").write_bytes(b"\x89PNG\xff\xfe")
    result = resume_site.run(site)
    assert any("site/photo.png" in m.text for m in result.messages)


LAB = "https://app.pluralsight.com/hands-on/labs/0a1b2c3d-1111-4222-8333-9b"


def _add_lab(link: str) -> None:
    store = bootstrap.learning_store()
    store.save([*store.load(), _item("lab", "A", kind=Kind.LAB, url=link)])


def test_digits_inside_a_lab_id_are_not_a_phone_number() -> None:
    _add_lab(LAB + "5550100199")
    result = resume_site.run(apply=True)
    assert result.status == "ok", result.messages


def test_the_own_phone_number_is_found_even_inside_a_lab_id(site: Path) -> None:
    _add_lab(LAB + "4105550142")
    _refused(site, "(phones)")


def test_a_number_beside_a_lab_id_is_still_checked(site: Path) -> None:
    _add_to_page(site, LAB + "5550100199 call 303-555-0100")
    _refused(site, "(phone)")


# -- the command line --------------------------------------------------------------------------


def test_the_command_line_runs_a_dry_run_then_applies(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_main(["export-resume-site"]) == 0
    assert "Dry run" in capsys.readouterr().out
    assert not _record().exists()
    assert cli_main(["export-resume-site", "--apply"]) == 0
    assert f"Wrote {_record()}" in capsys.readouterr().out


def test_the_command_line_exit_status_for_a_finding_is_2(
    site: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _add_to_page(site, "someone@example.org")
    assert cli_main(["export-resume-site", "--apply", "--site-dir", str(site)]) == 2
    assert "REFUSED" in capsys.readouterr().err
