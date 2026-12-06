"""How skill names relate: one list, read by the fit rating and by evidence search (ADR 0053).

The list is ``skill_links.json``. This module belongs to neither side, so that the fit and
retrieval modules can share it without depending on each other.
"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path

_PATH = Path(__file__).with_name("skill_links.json")


def _names(value: object, where: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        raise ValueError(f"skill_links.json {where} needs a non-empty list of names")
    return [v.strip().lower() for v in value]


_Names = dict[str, list[str]]


@cache
def load(path: Path = _PATH) -> tuple[dict[str, frozenset[str]], _Names, _Names, _Names]:
    """``(same, shows, never, never_inside)``; fails loudly on a bad entry."""
    data = json.loads(path.read_text(encoding="utf-8"))
    same: dict[str, frozenset[str]] = {}
    for group in data.get("same", []):
        names = frozenset(_names(group, "'same'"))
        if names & set(same):
            raise ValueError(f"skill_links.json 'same' names {sorted(names & set(same))} twice")
        same.update(dict.fromkeys(names, names))
    sections: list[_Names] = []
    for section in ("shows", "never", "never_inside"):
        raw = data.get(section, {})
        if not isinstance(raw, dict):
            raise ValueError(f"skill_links.json {section!r} must be an object")
        sections.append({k.strip().lower(): _names(v, f"{section} {k!r}") for k, v in raw.items()})
    shows, never, never_inside = sections
    return same, shows, never, never_inside


def same_as(name: str) -> frozenset[str]:
    """``name`` and every other name for the same thing."""
    return load()[0].get(name, frozenset({name}))


def _follow(name: str, edges: dict[str, set[str]]) -> set[str]:
    """Every name reached from ``name`` by ``edges``, counting each name's other spellings."""
    found = set(same_as(name))
    waiting = list(found)
    while waiting:
        for other in edges.get(waiting.pop(), ()):
            new = set(same_as(other)) - found
            found |= new
            waiting.extend(new)
    return found


@cache
def _edges(reverse: bool) -> dict[str, set[str]]:
    edges: dict[str, set[str]] = {}
    for shower, shown in load()[1].items():
        for name in shown:
            source, target = (name, shower) if reverse else (shower, name)
            edges.setdefault(source, set()).add(target)
    return edges


def met_by(requirement: str) -> list[str]:
    """The names whose evidence meets a requirement for ``requirement``, itself included."""
    return sorted(_follow(requirement, _edges(reverse=True)))


def never_met_by(requirement: str) -> frozenset[str]:
    """The wordings that never meet a requirement for ``requirement``."""
    never = load()[2]
    return frozenset(word for name in same_as(requirement) for word in never.get(name, []))


def without_longer_names(term: str, text: str) -> str:
    """``text`` less the longer names that hold ``term`` but are something else."""
    never_inside = load()[3]
    for name in same_as(term):
        for longer in never_inside.get(name, ()):
            text = text.replace(longer, " ")
    return text


def _mentions(name: str, text: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(name)}(?:e?s)?(?![a-z0-9])", text) is not None


def _known_names() -> set[str]:
    same, shows, *_ = load()
    return set(same) | set(shows) | {name for shown in shows.values() for name in shown}


def names_asked(query: str) -> set[str]:
    """The listed names a lower-case ``query`` asks for. A name inside a longer one that is also
    asked for does not count: "sql server" does not ask for "sql"."""
    found = {name for name in _known_names() if _mentions(name, query)}
    return {n for n in found if not any(n != other and _mentions(n, other) for other in found)}


def names_also_held(text: str) -> set[str]:
    """For lower-case ``text``: the other names and broader names of the skills it mentions."""
    held: set[str] = set()
    for name in _known_names():
        if _mentions(name, text):
            held |= _follow(name, _edges(reverse=False))
    return held
