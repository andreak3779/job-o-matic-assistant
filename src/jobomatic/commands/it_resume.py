"""The general IT resume: built from the current profile, written over the one DOCX.

Everything comes from the profile at the time of the run. The ``it_`` fields hold the wording
chosen for this resume; where one is empty, the part comes from the platform resume instead. The
course, lab and module counts can be written as placeholders and are filled from the imported
learning data. There is no posting, so no gate runs and nothing is logged. The command line and
the MCP server both call ``run`` (ADR 0068).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from jobomatic import bootstrap, paths
from jobomatic.commands.resume import platform_content, project_link, project_subtitle
from jobomatic.commands.support import (
    DocumentData,
    bootstrap_load_profile,
    finish_document,
    vault_write_lock,
)
from jobomatic.documents import service
from jobomatic.documents.model import ITResume
from jobomatic.documents.service import DocumentError
from jobomatic.learning.model import Kind, LearningItem, Provider
from jobomatic.results import CommandResult, Message, guarded, ok

_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


def default_path(name: str) -> Path:
    """``outputs/it_resumes/general/Firstname_Lastname_IT_Resume.docx``: the same file every time."""
    stem = re.sub(r"[^\w-]+", "_", name).strip("_")
    return paths.output_dir("it-resume") / f"{stem}_IT_Resume.docx"


def _counts(items: list[LearningItem]) -> dict[str, int]:
    def count(provider: Provider, kind: Kind) -> int:
        return sum(i.provider is provider and i.kind is kind for i in items)

    return {
        "pluralsight_courses": count(Provider.PLURALSIGHT, Kind.COURSE),
        "pluralsight_labs": count(Provider.PLURALSIGHT, Kind.LAB),
        "learn_modules": count(Provider.MSLEARN, Kind.MODULE),
    }


def _fill(text: str, counts: dict[str, int]) -> str:
    def value(match: re.Match[str]) -> str:
        name = match[1]
        if name not in counts:
            raise DocumentError(f"unknown placeholder {{{name}}}; known: {', '.join(counts)}")
        if not counts[name]:
            raise DocumentError(f"{{{name}}}: the imported learning data has none")
        return str(counts[name])

    return _PLACEHOLDER.sub(value, text)


def _education_line(entry: Any) -> str:
    institution = entry.institution.replace(" — ", ", ")
    return ", ".join(part for part in (entry.credential, institution, entry.dates) if part)


def content(profile: Any, items: list[LearningItem]) -> ITResume:
    """The resume the profile describes now."""
    counts = _counts(items)
    ident = profile.identity
    data = platform_content(profile).model_dump()
    if ident.it_headline:
        data["tagline"] = ident.it_headline
    if ident.it_summary:
        data["summary"] = [_fill(line, counts) for line in ident.it_summary]
    if profile.skills.it_lines:
        data["skills"] = [line.model_dump() for line in profile.skills.it_lines]
    chosen = [p for p in profile.projects if p.it_bullets]
    if chosen:
        data["projects"] = [
            {
                "name": p.name,
                "subtitle": p.it_subtitle or project_subtitle(p.stack),
                "link": project_link(p),
                "bullets": p.it_bullets,
            }
            for p in sorted(chosen, key=lambda p: not p.resume_pin)  # pinned first, stable
        ]
    for job, role in zip(data["experience"], profile.resume_roles, strict=True):
        if role.it_bullets:
            job["bullets"] = [_fill(bullet, counts) for bullet in role.it_bullets]
    data["education"] = [_education_line(e) for e in profile.education if e.it_resume]
    built: ITResume = service.parse_as(ITResume, "IT resume", json.dumps(data), "the profile")
    return built


def run(
    *, out: Path | None = None, check_pages: bool = False, pdf: bool = True
) -> CommandResult[DocumentData]:
    """Write the DOCX from the profile, replacing the last one, and a PDF beside it (ADR 0072)."""

    def body() -> CommandResult[DocumentData]:
        profile = bootstrap_load_profile()
        resume = content(profile, bootstrap.learning_store().load())
        written = service.render_document(
            resume, bootstrap.document_renderer("resume"), out or default_path(resume.contact.name)
        )
        notes: list[Message] = []
        extra = finish_document("resume", written, notes, pdf=pdf, check_pages=check_pages)
        return ok(DocumentData(written, None), messages=tuple(notes), written=(written, *extra))

    with vault_write_lock():
        return guarded(body)
