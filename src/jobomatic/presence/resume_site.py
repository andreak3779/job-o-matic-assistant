#!/usr/bin/env python3
"""Export the course list for the resume website (ADR 0040).

The website is a separate public repository. This writes the data it shows, ``courses.json``, and
the JSON Schema that describes it; the website owns the markup. A dry run unless ``apply`` is
given: it reports what the export holds, how it differs from the earlier one and what the privacy
check found. With ``site_dir`` the same files are copied into a checkout of the website, after
every file the website publishes has passed the same check. It never runs git.

The privacy check fails closed: one finding and nothing is written. Findings name the file, line
and kind, never the matched text.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from jobomatic import bootstrap, paths
from jobomatic.learning.model import Kind, LearningItem, Provider
from jobomatic.privacy.guard import scan_text
from jobomatic.privacy.scan import find_pii, load_terms
from jobomatic.profile import service
from jobomatic.profile.model import Identity
from jobomatic.results import CommandResult, Message, emit, failure, guarded, ok

SCHEMA_VERSION = 1
DATA_FILE = "courses.json"
SCHEMA_FILE = "courses.schema.json"
LINK_PREFIX = "https://app.pluralsight.com/"
OTHER_TOPIC = "Other"
TERMS_FILE = "pii-terms.json"
SHOWN = 12  # how many changed items to list before summarising
# Hands-on lab links end in one of these, and a run of its digits can look like a phone number.
_UUID = re.compile(r"(?<![0-9a-f])[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}(?![0-9a-f])", re.I)


@dataclass(frozen=True)
class CourseList:
    """What goes in ``courses.json``, and what was left out or rearranged on the way."""

    payload: dict[str, Any]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class Comparison:
    """How the new list differs from one already on disk (items are matched by link)."""

    path: Path
    found: bool
    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()
    identical: bool = False
    problem: str | None = None  # the earlier file exists but could not be compared


@dataclass(frozen=True)
class ExportData:
    topics: int
    courses: int
    labs: int
    comparisons: tuple[Comparison, ...]
    site_files_checked: int
    findings: tuple[str, ...]
    applied: bool


# -- building the list -------------------------------------------------------------------------


def _named(ids: list[str]) -> str:
    more = f" and {len(ids) - 5} more" if len(ids) > 5 else ""
    return ", ".join(ids[:5]) + more


def _unique_id(name: str, used: set[str]) -> str:
    base = paths.slug(name)
    candidate, number = base, 1
    while candidate in used:
        number += 1
        candidate = f"{base}-{number}"
    used.add(candidate)
    return candidate


def build_courses(items: Iterable[LearningItem]) -> CourseList:
    """The completed Pluralsight items grouped by topic: title, kind and link, nothing else.

    Raises ``ValueError`` for an item the website must not be given: a link that is not on
    Pluralsight, or a kind that is neither a course nor a lab.
    """
    mine = [i for i in items if i.provider is Provider.PLURALSIGHT]
    warnings: list[str] = []

    wrong_kind = sorted(i.id for i in mine if i.kind not in (Kind.COURSE, Kind.LAB))
    if wrong_kind:
        raise ValueError(f"only courses and labs can be exported; not: {_named(wrong_kind)}")
    untitled = sorted(i.id for i in mine if not i.title.strip())
    if untitled:
        raise ValueError(f"every item needs a title; check: {_named(untitled)}")
    unlinked = sorted(i.id for i in mine if not i.url)
    if unlinked:
        warnings.append(
            f"{len(unlinked)} item(s) have no link and were left out: {_named(unlinked)}"
        )
    foreign = sorted(i.id for i in mine if i.url and not i.url.startswith(LINK_PREFIX))
    if foreign:
        raise ValueError(f"a link must start with {LINK_PREFIX}; check: {_named(foreign)}")

    grouped: dict[str, list[dict[str, str]]] = {}
    no_topic: list[str] = []
    several: list[str] = []
    for item in mine:
        if not item.url:
            continue
        topic = item.topics[0].strip() if item.topics else ""
        if not topic:
            no_topic.append(item.id)
            topic = OTHER_TOPIC
        elif len(item.topics) > 1:
            several.append(item.id)
        grouped.setdefault(topic, []).append(
            {"title": item.title, "kind": item.kind.value, "url": item.url}
        )
    if no_topic:
        warnings.append(
            f"{len(no_topic)} item(s) have no topic and are listed under {OTHER_TOPIC!r}"
        )
    if several:
        warnings.append(
            f"{len(several)} item(s) have several topics; each is listed under its first"
        )

    used: set[str] = set()
    topics: list[dict[str, Any]] = [
        {
            "id": _unique_id(name, used),
            "name": name,
            "items": sorted(
                grouped[name], key=lambda i: (i["title"].casefold(), i["url"], i["kind"])
            ),
        }
        for name in sorted(grouped, key=lambda n: (n.casefold(), n))
    ]
    return CourseList({"schema_version": SCHEMA_VERSION, "topics": topics}, tuple(warnings))


def serialize(payload: Mapping[str, Any]) -> str:
    """The exact text of ``courses.json``: the same list always gives the same bytes."""
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def schema_text() -> str:
    return resources.files("jobomatic.presence").joinpath(SCHEMA_FILE).read_text(encoding="utf-8")


# -- comparing with an earlier export ----------------------------------------------------------


def _by_link(payload: Any) -> dict[str, tuple[str, str, str]]:
    return {
        item["url"]: (item["title"], item["kind"], topic["name"])
        for topic in payload["topics"]
        for item in topic["items"]
    }


def compare(path: Path, payload: Mapping[str, Any]) -> Comparison:
    """``payload`` against the file at ``path``, if there is one."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Comparison(path, found=False)
    except UnicodeDecodeError:
        return Comparison(path, found=True, problem="it is not UTF-8 text")
    try:
        old = _by_link(json.loads(text))
    except (ValueError, KeyError, TypeError):
        return Comparison(path, found=True, problem="it is not a course list")
    new = _by_link(payload)
    return Comparison(
        path,
        found=True,
        added=tuple(sorted(new[u][0] for u in new.keys() - old.keys())),
        removed=tuple(sorted(old[u][0] for u in old.keys() - new.keys())),
        changed=tuple(sorted(new[u][0] for u in new.keys() & old.keys() if new[u] != old[u])),
        identical=text == serialize(payload),
    )


# -- the privacy check -------------------------------------------------------------------------


def private_terms(
    identity: Identity, terms_file: Path
) -> tuple[dict[str, list[str]], tuple[str, ...]]:
    """What must never appear: contact values, and private names other than the current one."""
    warnings: list[str] = []
    listed: dict[str, list[str]] = {}
    if terms_file.is_file():
        listed = load_terms(terms_file)
    else:
        warnings.append(
            f"no private list at {terms_file}: only the profile's email and phone and the "
            "general patterns were checked"
        )
    current = identity.name.casefold()
    names = [n for n in listed.get("names", []) if n.casefold() not in current]
    unrelated = [n for n in names if not any(word in n.casefold() for word in current.split())]
    if listed and not unrelated:
        warnings.append(
            "every name in the private list contains part of the current name, "
            "so this check may not detect a different name"
        )
    terms = {
        "emails": [v for v in (identity.email, *listed.get("emails", [])) if v],
        "phones": [v for v in (identity.phone, *listed.get("phones", [])) if v],
        "names": names,
    }
    return terms, tuple(warnings)


def privacy_findings(
    files: Mapping[str, str], terms: Mapping[str, list[str]], own_linkedin: str
) -> tuple[str, ...]:
    """``path:line (kind)`` for everything private in ``files``.

    Two kinds of general-pattern match are let through: the candidate's own LinkedIn address,
    which is public, and one lying wholly inside a UUID. The private values themselves are
    searched for everywhere.
    """
    findings = set(find_pii(terms, files))
    allowed = {
        own_linkedin[hit["start"] : hit["end"]].casefold()
        for hit in scan_text(own_linkedin)
        if hit["type"] == "linkedin_url"
    }
    for path, text in files.items():
        ids = [found.span() for found in _UUID.finditer(text)]
        for hit in scan_text(text, source=path):
            if any(start <= hit["start"] and hit["end"] <= end for start, end in ids):
                continue
            matched = text[hit["start"] : hit["end"]].casefold()
            if hit["type"] == "linkedin_url" and matched in allowed:
                continue
            line = text.count("\n", 0, hit["start"]) + 1
            findings.add(f"{path}:{line} ({hit['type']})")
    return tuple(sorted(findings))


def read_site(site_dir: Path, replaced: Path) -> tuple[dict[str, str], tuple[str, ...]]:
    """The text of every file the website publishes, except the one this export replaces."""
    files: dict[str, str] = {}
    warnings: list[str] = []
    for path in sorted((site_dir / "site").rglob("*")):
        if not path.is_file() or path == replaced:
            continue
        name = path.relative_to(site_dir).as_posix()
        try:
            files[name] = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            warnings.append(f"{name} is not text, so it was not checked")
    return files, tuple(warnings)


# -- the command -------------------------------------------------------------------------------


def _write_changed(files: Mapping[Path, str]) -> tuple[Path, ...]:
    """Write each file whose content differs, whole: a temporary file, then a rename."""
    written: list[Path] = []
    for path, content in files.items():
        data = content.encode("utf-8")
        if path.is_file() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, path)
        written.append(path)
    return tuple(written)


def run(site_dir: Path | None = None, *, apply: bool = False) -> CommandResult[ExportData]:
    """Export the course list; write it only when ``apply`` is given and the check passes."""
    return guarded(lambda: _run(site_dir, apply))


def _run(site_dir: Path | None, apply: bool) -> CommandResult[ExportData]:
    if site_dir is not None and not (site_dir / "site" / "index.html").is_file():
        return failure(f"{site_dir} is not the resume website: it has no site/index.html")
    profile = bootstrap.load_profile()
    courses = build_courses(bootstrap.learning_store().load())
    topics = courses.payload["topics"]
    if not topics:
        return failure("there are no completed Pluralsight items to export; nothing was written")
    text = serialize(courses.payload)

    record = paths.output_dir("profiles", platform="resume-site") / DATA_FILE
    targets = [record]
    checked = {DATA_FILE: text}
    warnings = list(courses.warnings)
    site_files: dict[str, str] = {}
    if site_dir is not None:
        site_data = site_dir / "site" / "data" / DATA_FILE
        targets.append(site_data)
        site_files, unread = read_site(site_dir, replaced=site_data)
        checked.update(site_files)
        warnings.extend(unread)

    terms, notes = private_terms(profile.identity, paths.private_dir() / TERMS_FILE)
    warnings.extend(notes)
    findings = privacy_findings(checked, terms, service.presence_view(profile).linkedin)

    kinds = [item["kind"] for topic in topics for item in topic["items"]]
    data = ExportData(
        topics=len(topics),
        courses=kinds.count(Kind.COURSE.value),
        labs=kinds.count(Kind.LAB.value),
        comparisons=tuple(compare(path, courses.payload) for path in targets),
        site_files_checked=len(site_files),
        findings=findings,
        applied=apply and not findings,
    )
    messages = tuple(Message("warning", w) for w in warnings)
    if findings:
        reason = f"the privacy check found {len(findings)} problem(s); nothing was written"
        return CommandResult("refused", data, (*messages, Message("error", reason)))

    written: tuple[Path, ...] = ()
    if apply:
        files = {path: text for path in targets}
        if site_dir is not None:
            files[site_dir / "schemas" / SCHEMA_FILE] = schema_text()
        written = _write_changed(files)
    return ok(data, messages=messages, written=written)


def _listed(mark: str, titles: tuple[str, ...]) -> list[str]:
    lines = [f"  {mark} {title}" for title in titles[:SHOWN]]
    if len(titles) > SHOWN:
        lines.append(f"  {mark} ... and {len(titles) - SHOWN} more")
    return lines


def render(data: ExportData) -> str:
    """What the export holds, how it differs, what the check found and whether it was saved."""
    total = data.courses + data.labs
    lines = [
        f"Courses for the resume website: {total} in {data.topics} topic(s) "
        f"({data.courses} course(s), {data.labs} lab(s))"
    ]
    for found in data.comparisons:
        if not found.found:
            lines.append(f"\n{found.path}: no earlier export")
        elif found.problem:
            lines.append(f"\n{found.path}: could not be compared, {found.problem}")
        elif found.identical:
            lines.append(f"\n{found.path}: already up to date")
        else:
            lines.append(
                f"\n{found.path}: {len(found.added)} added, {len(found.removed)} removed, "
                f"{len(found.changed)} changed"
            )
            lines += _listed("+", found.added)
            lines += _listed("-", found.removed)
            lines += _listed("~", found.changed)
    scope = DATA_FILE
    if data.site_files_checked:
        scope += f" and {data.site_files_checked} website file(s)"
    if data.findings:
        lines.append(f"\nPrivacy check of {scope}:")
        lines += [f"  ! {finding}" for finding in data.findings]
    else:
        lines.append(f"\nPrivacy check of {scope}: nothing found")
        if not data.applied:
            lines.append("\nDry run: nothing was written. Run again with --apply to write.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="export-resume-site", description="Export the course list for the resume website"
    )
    parser.add_argument(
        "--apply", action="store_true", help="Write the files (without it, nothing is written)"
    )
    parser.add_argument(
        "--site-dir",
        type=Path,
        help="A checkout of the website: check its published files and copy the export into it",
    )
    args = parser.parse_args(argv)
    return emit(run(args.site_dir, apply=args.apply), render)


if __name__ == "__main__":
    raise SystemExit(main())
