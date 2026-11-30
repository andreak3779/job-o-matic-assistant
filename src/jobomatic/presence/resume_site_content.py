"""What goes in ``resume.json``: the public profile, as ``profile/resume-site.yaml`` chooses (ADR 0040).

The curation file picks what the website shows and holds the text written only for it. It selects
from the public view and can never add a private field: the builder is not given the rest of the
profile. A pick that matches nothing, or more than one thing, is an error.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from jobomatic import yamlio
from jobomatic.profile.model import CertStatus, PresenceView, Project, Role

CURATION_FILE = "resume-site.yaml"
SCHEMA_VERSION = 1
MANY_BULLETS = 8  # a role with more than this and no picks gets a warning

# A parenthesis saying how a skill was learned must stay with the skill.
_LEVEL = re.compile(r"level|course|learning|\blabs?\b", re.IGNORECASE)
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)
_ITALIC = re.compile(r"(?<![\w*])\*(?![\s*])([^*\n]+?)(?<![\s*])\*(?![\w*])")
_CODE = re.compile(r"`([^`\n]+)`")
_RULE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$", re.MULTILINE)
# A template's stand-in that was never filled in.
_STAND_IN = re.compile(r"\{[a-z_]+\}|<[a-z]+(?:-[a-z]+)+>")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Sections(_Strict):
    highlights: bool = True
    cards: bool = True
    skills: bool = True
    certifications: bool = True
    roles: bool = True
    projects: bool = True


class Card(_Strict):
    label: str = Field(min_length=1)
    value: str = Field(min_length=1)
    text: str = Field(min_length=1)


class SkillPick(_Strict):
    category: str = Field(min_length=1)
    items: list[str] = Field(min_length=1)


class RolePick(_Strict):
    title: str = Field(min_length=1)
    company: str | None = None  # needed only when two public roles share the title
    show: bool = True
    # The beginnings of the bullets to show, in this order. Absent: every bullet.
    bullets: list[str] | None = None


class ProjectPick(_Strict):
    name: str = Field(min_length=1)
    description: str | None = None  # text for the website; absent: the first sentence


class CourseChoices(_Strict):
    exclude: list[str] = Field(default_factory=list)  # learning item ids
    topic_names: dict[str, str] = Field(default_factory=dict)  # stored name -> shown name


class Curation(_Strict):
    version: Literal[1] = 1
    sections: Sections = Field(default_factory=Sections)
    tagline: str = ""
    highlights: list[str] = Field(default_factory=list)
    cards: list[Card] = Field(default_factory=list)
    # A verification link can hold the account name it was issued to, so it is off until asked for.
    certification_links: bool = False
    skills: list[SkillPick] = Field(default_factory=list)
    roles: list[RolePick] = Field(default_factory=list)
    projects: list[ProjectPick] | None = None  # absent: every project with a public repository
    courses: CourseChoices = Field(default_factory=CourseChoices)


@dataclass(frozen=True)
class Resume:
    payload: dict[str, Any]
    report: tuple[str, ...]  # what is included and left out, for the dry run
    warnings: tuple[str, ...]
    chosen_links: tuple[str, ...] = ()  # certification links the curation file asked to publish


def load_curation(path: Path) -> Curation | None:
    """The curation file, or ``None`` when there is none. Anything wrong with it is an error."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        data = yamlio.load(text)
    except yamlio.YamlError as exc:
        raise ValueError(f"{path}: not valid YAML: {exc}") from exc
    try:
        return Curation.model_validate(data if data is not None else {})
    except ValidationError as exc:
        lines = [f"{path}: invalid"]
        for error in exc.errors():
            where = ".".join(str(part) for part in error["loc"]) or "(file)"
            lines.append(f"  {where}: {error['msg']}")
        raise ValueError("\n".join(lines)) from exc


# -- text and links ----------------------------------------------------------------------------


def plain_text(text: str) -> str:
    """The text without its markdown: the website sets it as text, never as markup."""
    text = _RULE.sub("", _LINK.sub(r"\1", text))
    for pattern in (_BOLD, _ITALIC, _CODE):
        text = pattern.sub(r"\1", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _web_address(value: str, what: str) -> str:
    if not value:
        return ""
    address = value if "://" in value else f"https://{value}"
    if not address.startswith("https://") or any(c.isspace() for c in address):
        raise ValueError(f"{what}: {value!r} is not an https address")
    return address


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [s for item in value.values() for s in _strings(item)]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    return []


# -- the sections ------------------------------------------------------------------------------


def _skills(view: PresenceView, picks: list[SkillPick]) -> list[dict[str, Any]]:
    known = list(dict.fromkeys(s for group in view.skill_groups for s in group.skills))
    chosen: set[str] = set()
    groups = []
    for pick in picks:
        for item in pick.items:
            if item in chosen:
                raise ValueError(f"skill {item!r} is chosen twice")
            chosen.add(item)
            if item in known:
                continue
            # The name alone is enough when what follows in parentheses is only detail.
            longer = [s for s in known if s.startswith(f"{item} (")]
            if len(longer) == 1 and not _LEVEL.search(longer[0][len(item) :]):
                continue
            close = [s for s in known if item.casefold() in s.casefold()][:5]
            hint = f"; write it as in the profile: {close}" if close else ""
            raise ValueError(f"skill {item!r} is not a public skill in the profile{hint}")
        groups.append({"category": pick.category, "items": list(pick.items)})
    return groups


def _shown_title(role: Role) -> str:
    return role.display_title or role.title


def _label(role: Role) -> str:
    return f"{_shown_title(role)}, {role.company}" if role.company else _shown_title(role)


def _match_roles(roles: list[Role], picks: list[RolePick]) -> dict[int, RolePick]:
    matched: dict[int, RolePick] = {}
    for pick in picks:
        found = [
            index
            for index, role in enumerate(roles)
            if pick.title in (role.title, role.display_title)
            and (pick.company is None or pick.company == role.company)
        ]
        name = f"{pick.title!r}" + (f" at {pick.company!r}" if pick.company else "")
        if not found:
            raise ValueError(f"no public role is titled {name}")
        if len(found) > 1:
            raise ValueError(f"more than one public role is titled {name}; add its company")
        if found[0] in matched:
            raise ValueError(f"the role {name} is chosen twice")
        matched[found[0]] = pick
    return matched


def _bullets(role: Role, pick: RolePick | None) -> list[str]:
    texts = [plain_text(b) for b in role.bullets]
    if pick is None or pick.bullets is None:
        return texts
    chosen: list[str] = []
    for start in pick.bullets:
        found = [t for t in texts if t.startswith(plain_text(start))] if start.strip() else []
        if len(found) != 1:
            problem = "no bullet" if not found else "more than one bullet"
            raise ValueError(f"role {_label(role)!r}: {problem} begins {start!r}")
        if found[0] in chosen:
            raise ValueError(f"role {_label(role)!r}: the bullet {start!r} is chosen twice")
        chosen.append(found[0])
    return chosen


def _roles(
    view: PresenceView, picks: list[RolePick], report: list[str], warnings: list[str]
) -> list[dict[str, Any]]:
    matched = _match_roles(view.roles, picks)
    shown = []
    for index, role in enumerate(view.roles):
        pick = matched.get(index)
        if pick is not None and not pick.show:
            report.append(f"Role {_label(role)}: left out by {CURATION_FILE}")
            continue
        bullets = _bullets(role, pick)
        report.append(f"Role {_label(role)}: {len(bullets)} of {len(role.bullets)} bullet(s)")
        if (pick is None or pick.bullets is None) and len(bullets) > MANY_BULLETS:
            warnings.append(
                f"role {_label(role)!r} shows all {len(bullets)} bullets; "
                f"pick some in {CURATION_FILE}"
            )
        shown.append(
            {
                "title": _shown_title(role),
                "company": role.company,
                "location": role.location or "",
                "dates": role.dates or "",
                "bullets": bullets,
            }
        )
    return shown


def _certifications(view: PresenceView, links: bool, report: list[str]) -> list[dict[str, str]]:
    certified = [c for c in view.certifications if c.status is CertStatus.CERTIFIED]
    report.append(f"Certifications: {', '.join(c.code for c in certified) or 'none'}")
    if not links and any(c.credential_url for c in certified):
        report.append("  without verification links (certification_links is off)")
    left_out = [f"{c.code} ({c.status.value})" for c in view.certifications if c not in certified]
    if left_out:
        report.append(f"  left out, not certified: {', '.join(left_out)}")
    return [
        {
            "code": c.code,
            "date": c.date.isoformat() if c.date else "",
            "url": _web_address(
                (c.credential_url or "") if links else "", f"certification {c.code}"
            ),
        }
        for c in certified
    ]


def _project(project: Project, description: str | None) -> dict[str, str]:
    if description is None:
        description = _SENTENCE_END.split(plain_text(project.description), maxsplit=1)[0]
    return {
        "name": project.name,
        "url": _web_address(project.url, f"project {project.name}"),
        "description": description.strip(),
    }


def _projects(
    view: PresenceView, picks: list[ProjectPick] | None, report: list[str]
) -> list[dict[str, str]]:
    known = {p.name: p for p in view.projects}
    chosen: list[tuple[Project, str | None]] = []
    if picks is None:
        chosen = [(p, None) for p in view.projects if not p.repo_private]
    else:
        for pick in picks:
            project = known.get(pick.name)
            if project is None:
                raise ValueError(f"no public project is named {pick.name!r}")
            if project.repo_private:
                raise ValueError(f"project {pick.name!r} has a private repository")
            if any(p is project for p, _ in chosen):
                raise ValueError(f"project {pick.name!r} is chosen twice")
            chosen.append((project, pick.description))
    names = [p.name for p, _ in chosen]
    report.append(f"Projects: {', '.join(names) or 'none'}")
    left_out = [
        f"{p.name} ({'private repository' if p.repo_private else 'not chosen'})"
        for p in view.projects
        if p.name not in names
    ]
    if left_out:
        report.append(f"  left out: {', '.join(left_out)}")
    return [_project(p, description) for p, description in chosen]


def build_resume(view: PresenceView, curation: Curation) -> Resume:
    """The resume the website is given. Reads the public view only."""
    report: list[str] = []
    warnings: list[str] = []
    on = curation.sections

    skills = _skills(view, curation.skills) if on.skills else []
    if on.skills:
        total = len({s for group in view.skill_groups for s in group.skills})
        count = sum(len(g["items"]) for g in skills)
        report.append(f"Skills: {count} of {total}, in {len(skills)} categories")
        if not skills:
            warnings.append(f"no skills are chosen in {CURATION_FILE}")
    certifications = (
        _certifications(view, curation.certification_links, report) if on.certifications else []
    )
    roles = _roles(view, curation.roles, report, warnings) if on.roles else []
    projects = _projects(view, curation.projects, report) if on.projects else []
    highlights = [h.strip() for h in curation.highlights] if on.highlights else []
    cards = [c.model_dump() for c in curation.cards] if on.cards else []
    report.append(f"Written for the website: {len(highlights)} highlight(s), {len(cards)} card(s)")
    off = [name for name, shown in on.model_dump().items() if not shown]
    if off:
        report.append(f"Sections turned off: {', '.join(off)}")

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "name": view.name,
        "tagline": curation.tagline.strip(),
        "headline": plain_text(view.headline),
        "summary": plain_text(view.summary),
        "highlights": highlights,
        "cards": cards,
        "links": {
            "linkedin": _web_address(view.linkedin, "LinkedIn link"),
            "github": _web_address(view.github, "GitHub link"),
            "pluralsight": _web_address(view.pluralsight, "Pluralsight link"),
        },
        "skills": skills,
        "certifications": certifications,
        "roles": roles,
        "projects": projects,
    }
    unfilled = sorted({m.group(0) for s in _strings(payload) for m in _STAND_IN.finditer(s)})
    if unfilled:
        raise ValueError(f"unfilled placeholder(s) in the resume text: {', '.join(unfilled)}")
    chosen = tuple(c["url"] for c in certifications if c["url"])
    return Resume(payload, tuple(report), tuple(warnings), chosen)
