"""Pull technology/skill names out of sentence-style job-description bullets.

The fit engine (``src/jobomatic/fit/engine.py``) matches *short skill names* — "C#",
"Azure", "SQL Server" — against the profile. Many real postings instead write
requirements as full sentences ("Experience building Azure applications using
event-driven or microservice architectures"). Matched as one phrase, a sentence
never hits the profile, every such bullet reads as a genuine gap, and a
well-matched role rates ``Pass``.

``extract_skill_terms`` bridges that: it finds the vocabulary terms
(``src/jobomatic/fit/skill_vocabulary.json``) inside a sentence and returns them in the
posting's own spelling, so downstream matching and the fit table stay clean.
A sentence that contains no recognised term returns ``[]`` — the caller reports
it as *unscored* rather than guessing, so nothing is silently dropped.
"""

from __future__ import annotations

import functools
import json
import re
from pathlib import Path
from typing import Any

# "or comparable/similar/equivalent/other …" turns the preceding list into
# alternatives ("GitHub Copilot, Claude Code, Windsurf, or comparable platforms"):
# meeting any one satisfies the requirement, so it is scored as a single entry.
_ALTERNATIVES_RE = re.compile(r"\bor\s+(?:comparable|similar|equivalent|other)\b", re.IGNORECASE)
_CLAUSE_BREAK_RE = re.compile(r"\s+and\s+|[;:]")

# "tools such as A, B, or C" names examples of one category: any one of them meets the
# requirement, so the examples are scored as a single alternatives entry (ADR 0021). Unlike
# "or comparable", the list may end in "and" or "or", so the list stops at a sentence break
# at an "and" that starts a new requirement ("... Cursor, and experience with Docker") or at a
# "with" clause that adds one ("like Java or Kotlin, with a deep understanding of testing").
_EXAMPLES_RE = re.compile(
    r"\b(?:such as|for example|including|like)\b|\be\.g\.?(?![a-z0-9])|"
    # "any of the technologies the product runs on: Go, Typescript, React": any one will do, as
    # with "one or more of" and "at least one of"
    r"\b(?:any|one or more|at least one) of\b[^:;()\n]{0,80}:|"
    r"\b(?:any|one or more|at least one) of\b|\bone of the following\b[^:;()\n]{0,80}:?",
    re.IGNORECASE,
)
_PAREN_OPEN_RE = re.compile(r"\(")
_EXAMPLES_END_RE = re.compile(
    r"[;:)]|\.\s|\s+and\s+(?:experience|proficiency|knowledge|familiarity|ability|"
    r"understanding|expertise|strong|solid|a\s+good)\b|"
    r",?\s+with\s+(?:an?\s+)?(?:[\w-]+\s+){0,2}(?:experience|proficiency|knowledge|"
    r"familiarity|ability|understanding|expertise)\b",
    re.IGNORECASE,
)


def load_vocabulary(path: Path | None = None) -> tuple[str, ...]:
    """Load and validate the vocabulary; fail loudly on a malformed file (ADR 0007)."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    terms = data.get("terms")
    if not isinstance(terms, list) or not terms or not all(isinstance(t, str) for t in terms):
        raise ValueError("skill_vocabulary.json 'terms' must be a non-empty list of strings")
    cleaned = [t.strip().lower() for t in terms]
    if any(len(t) < 2 for t in cleaned):
        raise ValueError("skill_vocabulary.json terms must be at least 2 characters")
    return tuple(dict.fromkeys(cleaned))


def load_caps_only(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> frozenset[str]:
    """Terms that count only when the posting writes them in capitals; fail loudly if unknown."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("caps_only", [])
    if not isinstance(raw, list) or not all(isinstance(term, str) for term in raw):
        raise ValueError("skill_vocabulary.json 'caps_only' must be a list of strings")
    terms = frozenset(term.strip().lower() for term in raw)
    for term in sorted(terms - known):
        raise ValueError(f"caps_only term {term!r} is not in 'terms'")
    return terms


def load_category_terms(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> frozenset[str]:
    """Terms that name a kind of tool; fail loudly if one is not a vocabulary term."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("category_terms", [])
    if not isinstance(raw, list) or not all(isinstance(term, str) for term in raw):
        raise ValueError("skill_vocabulary.json 'category_terms' must be a list of strings")
    terms = frozenset(term.strip().lower() for term in raw)
    for term in sorted(terms - known):
        raise ValueError(f"category term {term!r} is not in 'terms'")
    return terms


def load_umbrella_terms(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> frozenset[str]:
    """Terms too broad to join their examples; fail loudly if unknown or also a category term."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("umbrella_terms", [])
    if not isinstance(raw, list) or not all(isinstance(term, str) for term in raw):
        raise ValueError("skill_vocabulary.json 'umbrella_terms' must be a list of strings")
    terms = frozenset(term.strip().lower() for term in raw)
    for term in sorted(terms - known):
        raise ValueError(f"umbrella term {term!r} is not in 'terms'")
    categories = load_category_terms(path, vocabulary=tuple(known))
    for term in sorted(terms & categories):
        raise ValueError(f"{term!r} is both an umbrella term and a category term")
    return terms


def load_phrase_expansions(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, tuple[str, ...]]:
    """``{phrase: terms it stands for}``; fail loudly on a term the vocabulary does not know."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("phrase_expansions", {})
    if not isinstance(raw, dict):
        raise ValueError("skill_vocabulary.json 'phrase_expansions' must be an object")
    out: dict[str, tuple[str, ...]] = {}
    for phrase, terms in raw.items():
        if not isinstance(terms, list) or not terms or not all(isinstance(t, str) for t in terms):
            raise ValueError(f"phrase expansion {phrase!r} needs a non-empty list of terms")
        cleaned = tuple(t.strip().lower() for t in terms)
        for term in cleaned:
            if term not in known:
                raise ValueError(f"phrase expansion {phrase!r}: {term!r} is not in 'terms'")
        out[str(phrase).strip().lower()] = cleaned
    return out


def load_satisfied_by(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, tuple[str, ...]]:
    """``{required term: terms whose evidence also meets it}``, one way only; fail loudly on a
    bad entry."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("satisfied_by", {})
    if not isinstance(raw, dict):
        raise ValueError("skill_vocabulary.json 'satisfied_by' must be an object")
    out: dict[str, tuple[str, ...]] = {}
    for name, parts in raw.items():
        key = str(name).strip().lower()
        if not isinstance(parts, list) or not parts or not all(isinstance(p, str) for p in parts):
            raise ValueError(f"satisfied_by {key!r} needs a non-empty list of terms")
        cleaned = tuple(p.strip().lower() for p in parts)
        for term in cleaned:
            if term not in known:
                raise ValueError(f"satisfied_by {key!r}: {term!r} is not in 'terms'")
        out[key] = cleaned
    return out


def load_umbrellas(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, tuple[str, ...]]:
    """``{umbrella term: its parts}`` from the vocabulary file; fail loudly on a bad entry."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    umbrella_terms = load_umbrella_terms(path, vocabulary=tuple(known))
    raw = data.get("umbrellas", {})
    if not isinstance(raw, dict):
        raise ValueError("skill_vocabulary.json 'umbrellas' must be an object")
    resolved: dict[str, tuple[str, ...]] = {}
    for name, parts in raw.items():
        key = str(name).strip().lower()
        if key not in umbrella_terms:
            raise ValueError(f"umbrella {key!r} is not an umbrella term")
        if isinstance(parts, str):
            continue  # resolved below
        if not isinstance(parts, list) or not parts or not all(isinstance(p, str) for p in parts):
            raise ValueError(f"umbrella {key!r} needs a non-empty list of parts")
        cleaned = tuple(dict.fromkeys(p.strip().lower() for p in parts))
        for part in cleaned:
            if part not in known:
                raise ValueError(f"umbrella {key!r}: part {part!r} is not in 'terms'")
            if part == key or part in raw:
                raise ValueError(f"umbrella {key!r}: part {part!r} is itself an umbrella")
        resolved[key] = cleaned
    for name, parts in raw.items():
        if isinstance(parts, str):
            key, target = str(name).strip().lower(), parts.strip().lower()
            if key not in umbrella_terms:
                raise ValueError(f"umbrella {key!r} is not an umbrella term")
            if target not in resolved:
                raise ValueError(f"umbrella {key!r} points at {target!r}, which has no parts")
            resolved[key] = resolved[target]
    return resolved


def umbrella_parts(skill: str) -> tuple[str, ...] | None:
    """The parts an umbrella skill is scored by ("AI" -> LLM, RAG, …), or ``None`` for a skill
    that is not an umbrella."""
    return _UMBRELLAS.get(skill.strip().lower())


def load_alternative_groups(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, str]:
    """``{term: group name}`` from the vocabulary file; fail loudly on a bad group (ADR 0007)."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    groups = data.get("alternative_groups", {})
    if not isinstance(groups, dict):
        raise ValueError("skill_vocabulary.json 'alternative_groups' must be an object")
    group_of: dict[str, str] = {}
    for name, members in groups.items():
        if not isinstance(members, list) or len(members) < 2:
            raise ValueError(f"alternative group {name!r} needs a list of at least two terms")
        for member in members:
            term = str(member).strip().lower()
            if term not in known:
                raise ValueError(f"alternative group {name!r}: {term!r} is not in 'terms'")
            if term in group_of:
                raise ValueError(
                    f"{term!r} is in two alternative groups: {group_of[term]!r}, {name!r}"
                )
            group_of[term] = name
    return group_of


def load_list_only(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> frozenset[str]:
    """Terms that count only as a capitalised word inside a list of terms; fail loudly if unknown."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("list_only", [])
    if not isinstance(raw, list) or not all(isinstance(term, str) for term in raw):
        raise ValueError("skill_vocabulary.json 'list_only' must be a list of strings")
    terms = frozenset(term.strip().lower() for term in raw)
    for term in sorted(terms - known):
        raise ValueError(f"list_only term {term!r} is not in 'terms'")
    return terms


def load_kind_nouns(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> frozenset[str]:
    """Terms that, right after a more specific term, only name its kind ("OAuth authentication")."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("kind_nouns", [])
    if not isinstance(raw, list) or not all(isinstance(term, str) for term in raw):
        raise ValueError("skill_vocabulary.json 'kind_nouns' must be a list of strings")
    terms = frozenset(term.strip().lower() for term in raw)
    for term in sorted(terms - known):
        raise ValueError(f"kind_nouns term {term!r} is not in 'terms'")
    return terms


def load_or_other(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, str]:
    """``{phrase: group name}`` for "or other <phrase>"; fail loudly on an unknown group."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = set(load_alternative_groups(path, vocabulary=vocabulary).values())
    raw = data.get("or_other", {})
    if not isinstance(raw, dict):
        raise ValueError("skill_vocabulary.json 'or_other' must be an object")
    phrase_group: dict[str, str] = {}
    for group, phrases in raw.items():
        if group not in groups:
            raise ValueError(f"or_other group {group!r} is not an alternative group")
        if not isinstance(phrases, list) or not all(isinstance(p, str) for p in phrases):
            raise ValueError(f"or_other group {group!r} needs a list of phrases")
        for phrase in phrases:
            key = phrase.strip().lower()
            if key in phrase_group:
                raise ValueError(f"or_other phrase {key!r} is listed twice")
            phrase_group[key] = group
    return phrase_group


def load_caps_only_quiet(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, str]:
    """Terms that count only in capitals and are never queried when written otherwise, with the
    skill each stands for ("rest" -> "REST API"); fail loudly if unknown."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("caps_only_quiet", {})
    if not isinstance(raw, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in raw.items()
    ):
        raise ValueError("skill_vocabulary.json 'caps_only_quiet' must map strings to strings")
    quiet = {k.strip().lower(): v.strip() for k, v in raw.items()}
    for term in sorted(set(quiet) - known):
        raise ValueError(f"caps_only_quiet term {term!r} is not in 'terms'")
    return quiet


def load_subsumed(
    path: Path | None = None, vocabulary: tuple[str, ...] | None = None
) -> dict[str, frozenset[str]]:
    """Terms that already name the terms inside them ("ruby on rails" -> ruby, rails)."""
    if path is None:
        path = Path(__file__).with_name("skill_vocabulary.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    known = set(vocabulary if vocabulary is not None else load_vocabulary(path))
    raw = data.get("subsumed", {})
    result: dict[str, frozenset[str]] = {}
    for key, parts in raw.items():
        names = {key.lower(), *(part.lower() for part in parts)}
        for name in sorted(names - known):
            raise ValueError(f"subsumed term {name!r} is not in 'terms'")
        result[key.lower()] = frozenset(part.lower() for part in parts)
    return result


# A slash that separates two names. The slash inside "PL/SQL", "PL/pgSQL" or "TCP/IP" is part of
# one name (ADR 0051).
NAME_SLASH = (
    r"(?!(?<=(?i:\bpl))/(?i:(?:pg)?sql\b))"
    r"(?!(?<=(?i:\btcp))/(?i:ip\b))/"
)
# The same for splitting a posting line, where "CI/CD" is also one name (ADR 0009). The engine
# still reads its two halves, so "CI/CD with GitHub Actions" keeps matching.
LINE_SLASH = r"(?<!(?i:\bci))" + NAME_SLASH + r"(?!(?i:cd\b))"


def strip_skill_punctuation(text: str) -> str:
    """``text`` without the spaces and punctuation around it, keeping the dot of ".NET".

    "Git." and ", SQL," lose their punctuation; ".NET Core" keeps its leading dot, because it is
    part of the name; "..." and ". " at the start still go."""
    text = re.sub(r"^[ ,/:;]+|[ ,./:;]+$", "", text)
    return re.sub(r"^\.+(?![A-Za-z0-9])\s*", "", text)


def satisfied_by(term: str) -> tuple[str, ...]:
    """The terms whose evidence also meets a requirement for ``term`` ("linux": "ubuntu")."""
    return _SATISFIED_BY.get(term, ())


# "Experience with some of what we work with: PHP, Drupal, AWS": a pool to know part of, not a
# checklist (ADR 0038). A colon, dash or bracket is required: "exposure to the following for some
# or all of that time" introduces no list.
_SOME_OF_RE = re.compile(
    r"(?:\b(?:some(?:\s+(?:or\s+all|combination|mix|subset))?|a\s+few|several)\s+of\b|"
    # "requirements vary, but the skillset may include:" names a pool in the same way
    r"\b(?:skill\s*sets?|skills)\s+(?:may|might|could)\s+include\b)"
    r"[^:;()\n.]{0,80}?(?::|\s[-–—]\s|(?P<bracket>\())",
    re.IGNORECASE,
)
# The list stops at a sentence break, or at a dash that adds a remark ("… AWS - we teach the rest")
_SOME_OF_END_RE = re.compile(r";|\s[-–—]\s|(?<=[A-Za-z0-9+#)])\.\s+(?=[A-Z])")
_SOME_OF_ETC_RE = re.compile(r"\(\s*etc\.?\s*\)", re.IGNORECASE)
# Commas outside brackets, and "and" / "or" between the last two names
_SOME_OF_SPLIT_RE = re.compile(r",(?![^()]*\))|\s+(?:and/or|and|or)\s+(?![^()]*\))")
_SOME_OF_FILLER = frozenset({"etc", "more", "other", "others", "similar", "so on", "the like"})
_SOME_OF_MIN_NAMES = 3
_SOME_OF_MIN_KNOWN = 2
_SOME_OF_NAME_MAX_WORDS = 4
SOME_OF_PREFIX = "some of: "


_BRACKETED_RE = re.compile(r"\s*\([^()]*\)")
_ITEM_VERSION_FLOOR_RE = re.compile(
    r"(?:\s+v?\d+(?:\.\d+)*[a-z]?(?:\s+r\d)?)?\s+or\s+(?:later|higher|newer|above|greater)\b",
    re.IGNORECASE,
)


def some_of_list(sentence: str) -> list[str] | None:
    """The names listed after "some of …" and a colon, dash or bracket, as the posting writes
    them, else ``None``.

    Every name is returned, known to the vocabulary or not, so none disappears. A list counts only
    with at least three short names, two of them known skills: "some of our benefits: …" is not one.
    """
    sentence = _SOME_OF_ETC_RE.sub("", sentence)
    found = _SOME_OF_RE.search(sentence)
    if not found:
        return None
    tail = sentence[found.end() :]
    if found["bracket"]:  # "some of our stack (A, B (C), D)": up to the bracket that closes it
        depth = 1
        for index, char in enumerate(tail):
            depth += {"(": 1, ")": -1}.get(char, 0)
            if depth == 0:
                tail = tail[:index]
                break
    end = _SOME_OF_END_RE.search(tail)
    tail = tail[: end.start() if end else len(tail)]
    names: list[str] = []
    for piece in _SOME_OF_SPLIT_RE.split(tail):
        name = re.sub(r"^(?:and/or|and|or)\s+", "", piece.strip(), flags=re.IGNORECASE)
        name = strip_skill_punctuation(name)
        if not name or name.lower() in _SOME_OF_FILLER:
            continue
        if len(name.split()) > _SOME_OF_NAME_MAX_WORDS:
            return None
        if name.lower() not in (n.lower() for n in names):
            names.append(name)
    known = sum(1 for name in names if _TERM_RE.search(name.lower()))
    if len(names) < _SOME_OF_MIN_NAMES or known < _SOME_OF_MIN_KNOWN:
        return None
    return names


# "You'll use some combination of", with its colon lost or never written
_SOME_OF_OPEN_END_RE = re.compile(
    r"\bsome\s+(?:combination|mix|subset)\s+of(?:\s+(?:the\s+following|these))?\s*$",
    re.IGNORECASE,
)


def introduces_some_of(line: str) -> bool:
    """True for a line that ends where its "some of" list should start: "some of these:", or "some
    combination of" with no colon."""
    if _SOME_OF_OPEN_END_RE.search(line):
        return True
    found = _SOME_OF_RE.search(line)
    if found is None or not line.rstrip().endswith(":"):
        return False
    return not line[found.end() :].strip()


def names_in_list_item(item: str) -> list[str]:
    """What one line under a "some of …:" introduction adds to the list: a short line is a name
    ("Drupal", "Strong SQL skills" gives "SQL"); a sentence gives the skills it names, those in
    brackets included ("Cloud AWS (ECS, SQS), Docker and CI/CD pipelines"). On a short line a
    bracket is detail on the name ("JavaScript (utilizing JSON)")."""
    item = _SOME_OF_ETC_RE.sub("", item)
    # "2008 or later" says how new, not which skill
    item = _ITEM_VERSION_FLOOR_RE.sub("", item)
    bare = strip_skill_punctuation(_BRACKETED_RE.sub("", item))
    if not bare or bare.lower() in _SOME_OF_FILLER:
        return []
    if len(bare.split()) <= _SOME_OF_NAME_MAX_WORDS:
        entries = reduce_to_terms(bare) or [bare.replace(" / ", "/")]
    else:
        entries = extract_skill_terms(item)
    return [name for entry in entries for name in entry.split(" / ")]


def some_of_item(names: list[str]) -> str:
    """The one rated item that stands for a "some of" list."""
    return SOME_OF_PREFIX + " / ".join(names)


def some_of_members(item: str) -> list[str] | None:
    """The names inside a ``some_of_item``, or ``None`` for any other requirement."""
    if not item.lower().startswith(SOME_OF_PREFIX):
        return None
    return item[len(SOME_OF_PREFIX) :].split(" / ")


def _compile(terms: tuple[str, ...]) -> re.Pattern[str]:
    # Longest first so "azure devops" wins over "azure" at the same position.
    alternation = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return re.compile(rf"(?<![a-z0-9])(?:{alternation})(?:e?s)?(?![a-z0-9])")


_VOCABULARY = load_vocabulary()
_TERM_RE = _compile(_VOCABULARY)
_GROUP_OF = load_alternative_groups(vocabulary=_VOCABULARY)
_CAPS_ONLY = load_caps_only(vocabulary=_VOCABULARY)
_CAPS_ONLY_QUIET = load_caps_only_quiet(vocabulary=_VOCABULARY)
_CATEGORY_TERMS = load_category_terms(vocabulary=_VOCABULARY)
_UMBRELLA_TERMS = load_umbrella_terms(vocabulary=_VOCABULARY)
_UMBRELLAS = load_umbrellas(vocabulary=_VOCABULARY)
_PHRASE_EXPANSIONS = load_phrase_expansions(vocabulary=_VOCABULARY)
_LIST_ONLY = load_list_only(vocabulary=_VOCABULARY)
_KIND_NOUNS = load_kind_nouns(vocabulary=_VOCABULARY)
_OR_OTHER = load_or_other(vocabulary=_VOCABULARY)
_SUBSUMED = load_subsumed(vocabulary=_VOCABULARY)
_SATISFIED_BY = load_satisfied_by(vocabulary=_VOCABULARY)
_MEMBERS_OF: dict[str, list[str]] = {}
for _term, _group in _GROUP_OF.items():
    _MEMBERS_OF.setdefault(_group, []).append(_term)
_OR_OTHER_RE = re.compile(
    r"\bor\s+(?:any\s+)?(?:other|similar)\s+("
    + "|".join(re.escape(p) for p in sorted(_OR_OTHER, key=len, reverse=True))
    + r")(?![a-z0-9])",
    re.IGNORECASE,
)
# What may sit between two terms of a list for a list-only term to count: ", " / "/" / " or ".
_LIST_LINK_RE = re.compile(r"\s*(?:,\s*(?:(?:or|and)\s+)?|/)\s*|\s+(?:or|and)\s+", re.IGNORECASE)

# What may sit between two terms of one run: "A/B", "A / B", "A or B", "A, B", "A, B, or C".
# "and" is not allowed, so "A and B" is two requirements. A run only counts as alternatives
# when at least one link is a "/" or an "or" (a bare comma list names nothing about choice).
# A vendor's name before the next term does not break the run: "AWS or Microsoft Azure".
_RUN_LINK_RE = re.compile(
    r"(?:\s*/\s*|\s*,\s*(?:or\s+)?|\s+(?:and/)?or\s+)(?:(?:amazon|microsoft|google)\s+)?",
    re.IGNORECASE,
)
_CHOICE_LINK_RE = re.compile(r"/|\bor\b", re.IGNORECASE)


def _group_of(term_text: str) -> str | None:
    """The alternatives group of a matched term (its plural 's'/'es' is ignored)."""
    key = term_text.lower()
    for candidate in (
        key,
        key[:-2] if key.endswith("es") else "",
        key[:-1] if key.endswith("s") else "",
    ):
        if candidate in _GROUP_OF:
            return _GROUP_OF[candidate]
    return None


def is_kind_term(text: str) -> bool:
    """True when ``text`` is a term that names a KIND of tool (NoSQL, monitoring, AI), whose
    list after a colon holds the real requirements ("Monitoring: Datadog, Splunk")."""
    key = text.strip().lower()
    stems = {key, key[:-2] if key.endswith("es") else "", key[:-1] if key.endswith("s") else ""}
    return bool(stems & (_CATEGORY_TERMS | _UMBRELLA_TERMS))


def phrase_expansion(sentence: str) -> list[str]:
    """The terms a phrase in ``sentence`` stands for ("AI-assisted automation" -> AI, workflow
    automation), in the posting's order, or ``[]`` when it holds no such phrase."""
    flat = re.sub(r"[-\s]+", " ", sentence.lower())
    found: list[str] = []
    for phrase, terms in _PHRASE_EXPANSIONS.items():
        if phrase in flat:
            found.extend(_display(t) for t in terms if _display(t) not in found)
    return found


def _display(term: str) -> str:
    """A vocabulary term written for display ("aws" -> "AWS", "ef core" -> "EF Core")."""
    if " " not in term and len(term) <= 4:
        return term.upper()
    return " ".join(w.upper() if len(w) <= 2 else w.capitalize() for w in term.split())


def _drop_kind_nouns(sentence: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """ "OAuth authentication" asks for OAuth: the kind word right after a specific term is dropped."""
    kept: list[tuple[int, int]] = []
    for index, span in enumerate(spans):
        if sentence[span[0] : span[1]].lower() in _KIND_NOUNS and index > 0:
            previous = spans[index - 1]
            if (
                sentence[previous[0] : previous[1]].lower() not in _KIND_NOUNS
                and not sentence[previous[1] : span[0]].strip()
                and sentence[previous[1] : span[0]]
            ):
                continue
        kept.append(span)
    return kept


_GO_LANGUAGE_BEFORE_RE = re.compile(
    r"\b(?:using|in|with|of|and|knowledge of|experience (?:in|with)|proficiency in|fluency in)\s+$",
    re.IGNORECASE,
)


# "Go on the backend": a role named after the word makes it the language ("Experience with Go" alone
# stays ambiguous).
_GO_LANGUAGE_AFTER_RE = re.compile(
    r"\s+(?:on|for|as)\s+the\s+(?:back-?end|server|api|services?)\b", re.IGNORECASE
)


def _drop_unlisted_list_only(sentence: str, spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Keep a list-only term ("Go") only when it is capitalised and sits in a list of terms."""
    others = [s for s in spans if sentence[s[0] : s[1]].lower() not in _LIST_ONLY]
    kept: list[tuple[int, int]] = []
    for span in spans:
        text = sentence[span[0] : span[1]]
        if text.lower() not in _LIST_ONLY:
            kept.append(span)
            continue
        if text != text.capitalize():
            continue
        # "using Go on the backend", "experience in Go": the language, not the verb
        if _GO_LANGUAGE_BEFORE_RE.search(
            sentence[max(0, span[0] - 30) : span[0]]
        ) and _GO_LANGUAGE_AFTER_RE.match(sentence[span[1] : span[1] + 40]):
            kept.append(span)
            continue
        before = [o for o in others if o[1] <= span[0]]
        after = [o for o in others if o[0] >= span[1]]
        joined_before = bool(before) and _LIST_LINK_RE.fullmatch(sentence[before[-1][1] : span[0]])
        joined_after = bool(after) and _LIST_LINK_RE.fullmatch(sentence[span[1] : after[0][0]])
        if joined_before or joined_after:
            kept.append(span)
    return kept


def _expand_or_other(sentence: str, out: list[str]) -> list[str]:
    """ "AWS, or other cloud platforms": the entry holding AWS grows to every cloud platform."""
    match = _OR_OTHER_RE.search(sentence)
    if not match:
        return out
    group = _OR_OTHER[match.group(1).lower()]
    for index, entry in enumerate(out):
        parts = entry.split(" / ")
        if _group_of(parts[0]) != group:
            continue
        have = {part.lower() for part in parts}
        extra = [_display(m) for m in _MEMBERS_OF[group] if m not in have]
        out[index] = " / ".join([*parts, *extra])
        # the kind named in the phrase ("CI/CD" in "or other CI/CD tools") is a label, not a skill
        label = match.group(1).lower()
        return [e for i, e in enumerate(out) if i == index or not label.startswith(e.lower())]
    return out


def _name(sentence: str, span: tuple[int, int], known: set[str]) -> str:
    """The skill as the posting spells it, but with a plural ending dropped when only the
    singular is a vocabulary term ("HTMLS" -> "HTML", "Web APis" -> "Web API"). The fit
    engine adds the plural when it searches the profile, so the singular finds both."""
    text = sentence[span[0] : span[1]]
    lower = text.lower()
    if lower in _CAPS_ONLY_QUIET:
        return _CAPS_ONLY_QUIET[lower]
    if lower in known:
        return text
    for suffix in ("es", "s"):
        if lower.endswith(suffix) and lower[: -len(suffix)] in known:
            return text[: -len(suffix)]
    return text


def _category_label(
    sentence: str, spans: list[tuple[int, int]], marker_start: int
) -> tuple[tuple[int, int], bool] | None:
    """The category or umbrella term just before "such as", and whether it joins the examples.

    ``("NoSQL", True)`` in "NoSQL databases such as MongoDB": a category term (a kind of tool)
    joins its examples. ``("AI", False)`` in "AI-assisted tools such as Copilot": an umbrella
    term is too broad to join (any AI project would meet it), so it is dropped and the examples
    carry the requirement. A product ("Python libraries such as Pandas") is neither, so it is
    left alone. The term must be at most four words before the marker with no comma or "and"
    between."""
    before = [span for span in spans if span[1] <= marker_start]
    if not before:
        return None
    label = before[-1]
    text = sentence[label[0] : label[1]].lower()
    stems = {
        text,
        text[:-2] if text.endswith("es") else "",
        text[:-1] if text.endswith("s") else "",
    }
    joins = bool(stems & _CATEGORY_TERMS)
    if not joins and not stems & _UMBRELLA_TERMS:
        return None
    between = sentence[label[1] : marker_start]
    if len(between.split()) > 4 or re.search(r"[,;:]|\band\b|\s[-–—]\s", between, re.IGNORECASE):
        return None
    return label, joins


def _alternative_runs(
    sentence: str, spans: list[tuple[int, int]], taken: set[tuple[int, int]]
) -> list[list[tuple[int, int]]]:
    """Runs of two or more same-group terms joined by "/" or "or" (never "and")."""
    runs: list[list[tuple[int, int]]] = []
    current: list[tuple[int, int]] = []
    group: str | None = None

    def close() -> None:
        links = [sentence[a[1] : b[0]] for a, b in zip(current, current[1:], strict=False)]
        if len(current) >= 2 and any(_CHOICE_LINK_RE.search(link) for link in links):
            runs.append(current)

    for span in spans:
        if span in taken:
            close()
            current, group = [], None
            continue
        this_group = _group_of(sentence[span[0] : span[1]])
        link = sentence[current[-1][1] : span[0]] if current else ""
        if current and this_group == group and _RUN_LINK_RE.fullmatch(link):
            current.append(span)
            continue
        close()
        current, group = ([span], this_group) if this_group else ([], None)
    close()
    return runs


# "Java/Spring/Hibernate or React/TypeScript": slash-joined stacks offered as a choice. The terms
# need not share a group (Java is a language, React a front-end framework): the "or" between the
# two "/" lists says any one stack will do, so the whole chain is one row met by its best term.
_CHAIN_LINK_RE = re.compile(r"\s*/\s*|\s*,\s*(?:or\s+)?|\s+or\s+", re.IGNORECASE)


def _choice_chains(
    sentence: str, spans: list[tuple[int, int]], taken: set[tuple[int, int]]
) -> list[list[tuple[int, int]]]:
    chains: list[list[tuple[int, int]]] = []
    current: list[tuple[int, int]] = []

    def close() -> None:
        links = [sentence[a[1] : b[0]] for a, b in zip(current, current[1:], strict=False)]
        # three terms, or two after a comma: "security data management, logging, or monitoring"
        if len(current) < 3 and not any(re.search(r",\s*or\s", link) for link in links):
            return
        # "A, B, or C" and "A/B or C" offer a choice whatever group the terms are in
        if any(re.search(r"\bor\b", link, re.IGNORECASE) for link in links):
            chains.append(list(current))

    for span in spans:
        if span in taken:
            close()
            current = []
            continue
        link = sentence[current[-1][1] : span[0]] if current else ""
        if current and _CHAIN_LINK_RE.fullmatch(link):
            current.append(span)
            continue
        close()
        current = [span]
    close()
    return chains


# "SQL and/or NoSQL", "Java or another object-oriented language": either one meets the requirement,
# whatever group the two terms are in, so they are one row met by the better evidence.
_EITHER_LINK_RE = re.compile(r"\s+(?:and/or|or\s+(?:another|any\s+other))\s+", re.IGNORECASE)
# "either Linux or macOS": the word "either" before the first name makes the plain "or" a choice.
_EITHER_WORD_RE = re.compile(r"\beither\s+(?:an?\s+)?$", re.IGNORECASE)
_PLAIN_OR_RE = re.compile(r"\s+or\s+(?:an?\s+)?", re.IGNORECASE)


def _either_runs(
    sentence: str, spans: list[tuple[int, int]], taken: set[tuple[int, int]]
) -> list[list[tuple[int, int]]]:
    runs: list[list[tuple[int, int]]] = []
    current: list[tuple[int, int]] = []

    def close() -> None:
        if len(current) >= 2:
            runs.append(list(current))

    for span in spans:
        if span in taken:
            close()
            current = []
            continue
        link = sentence[current[-1][1] : span[0]] if current else ""
        if current and (
            _EITHER_LINK_RE.fullmatch(link)
            or (_PLAIN_OR_RE.fullmatch(link) and _EITHER_WORD_RE.search(sentence[: current[0][0]]))
        ):
            current.append(span)
            continue
        close()
        current = [span]
    close()
    return runs


# "solid JavaScript" praises the language; "Solid CI/CD practices" stays a question for the user.
_ADJECTIVE_BEFORE_GROUPS = frozenset(
    {"server-side language", "javascript family", "front-end framework", "relational database"}
)
_NEGATED_BEFORE_RE = re.compile(
    r"\bwithout\s+(?:(?:the\s+)?(?:reliance|use|need)\s+(?:on|of)\s+)?$", re.IGNORECASE
)

# "including concepts like layout, specificity, and accessibility": the examples illustrate the
# skill named before them, they are not further requirements.
_CONCEPT_EXAMPLES_RE = re.compile(
    r"\b(?:including|such as|like|e\.g\.?)\s+(?:concepts|topics|areas|aspects|principles)\b|"
    r"\b(?:concepts|topics|areas|aspects)\s+(?:like|such as|including)\b",
    re.IGNORECASE,
)


# "web, backend, and mobile": mobile is a requirement of its own, met by iOS or Android work.
_MOBILE_LIST_RE = re.compile(
    r"\b(?:web|front-?end|back-?end|server-?side|desktop)\b[^.;:\n]{0,40}?"
    r"(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or)\s+|\s*/\s*)mobile"
    r"(?=\s*(?:[,.;:)]|$)|\s+(?:and|not|apps?|applications?|development|platforms?|clients?)\b)",
    re.IGNORECASE,
)
_MOBILE_TERMS = frozenset(
    {
        "mobile development",
        "mobile apps",
        "mobile app development",
        "android",
        "ios",
        "react native",
    }
)


def names_mobile_in_a_list(text: str) -> bool:
    """True for "across web, backend, and mobile": a list that asks for mobile development."""
    return _MOBILE_LIST_RE.search(text) is not None


# "modern web frameworks such as Next.js": the examples stand for any framework of that kind.
_FRAMEWORK_LABEL_RE = re.compile(
    r"(?:web |front-?end |frontend |modern |ui )*frameworks?\s*$", re.IGNORECASE
)


def _expand_framework_examples(
    sentence: str, examples: re.Match[str] | None, out: list[str]
) -> list[str]:
    if examples is None or not _FRAMEWORK_LABEL_RE.search(sentence[: examples.start()]):
        return out
    after = sentence.lower()[examples.end() :]
    for index, entry in enumerate(out):
        parts = entry.split(" / ")
        if all(_group_of(part) == "front-end framework" for part in parts) and any(
            part.lower() in after for part in parts
        ):
            have = {part.lower() for part in parts}
            extra = [_display(m) for m in _MEMBERS_OF["front-end framework"] if m not in have]
            out[index] = " / ".join([*parts, *extra])
            break
    return out


# Umbrellas that only stand for "any one of this kind"; naming members makes them redundant
_GENERAL_KIND_ROOTS = (
    "common languages",
    "various databases",
    "web frontend technology",
    "web frameworks",
)


def _drop_general_kind_beside_members(entry: str) -> str:
    """ "modern languages (C#, Go, or similar)": the examples are the choice, so the kind's own
    name is not one of the options."""
    parts = entry.split(" / ")
    others = {part.lower() for part in parts}
    kept = []
    for part in parts:
        members = umbrella_parts(part.lower())
        general = members is not None and any(
            members == umbrella_parts(root) for root in _GENERAL_KIND_ROOTS
        )
        if not (general and others & set(members or ())):
            kept.append(part)
    return " / ".join(kept)


# "front-end development with React" asks for React: the generic words are a requirement only
# when the sentence names none of the tools that make them up.
_GENERIC_WORK_TERMS = frozenset(
    f"{front} {work}"
    for front in ("front end", "front-end", "frontend")
    for work in ("application", "development")
)


def _drop_covered_umbrellas(terms: list[str]) -> list[str]:
    """ "AI" is not asked for separately when the same sentence names tools that make it up, or
    one of its parts that says its name ("AI agents … the impact AI can have")."""
    terms = [_drop_general_kind_beside_members(term) for term in terms]
    named_parts = {term.lower() for term in terms if umbrella_parts(term.lower()) is None}
    parts_present = {
        part.lower()
        for term in terms
        if " / " in term
        for part in term.split(" / ")
        if umbrella_parts(part.lower()) is None
    }
    kept = []
    for term in terms:
        parts = umbrella_parts(term.lower())
        if parts is not None and parts_present & set(parts):
            continue
        generic = term.lower().removesuffix("s") in _GENERIC_WORK_TERMS
        if generic and named_parts & set(parts or ()):
            continue
        word = re.compile(rf"(?<![a-z0-9]){re.escape(term.lower())}(?![a-z0-9])")
        if parts is not None and any(
            word.search(part) for part in named_parts & set(parts) if part != term.lower()
        ):
            continue
        kept.append(term)
    return kept


# "databases" alone is too common a word to be a skill, but listed with these it is asked for:
# "web frameworks, APIs, and databases"
_KINDS_THAT_LIST_DATABASES = frozenset({"web frameworks", "multiple programming languages"})
_BARE_DATABASES_RE = re.compile(r"(?:,\s*(?:and\s+)?|\band\s+)databases\b", re.IGNORECASE)
_DATABASE_MEMBERS = "various databases"


def _add_listed_databases(sentence: str, terms: list[str]) -> list[str]:
    lowered = {term.lower() for term in terms}
    if not (lowered & _KINDS_THAT_LIST_DATABASES and _BARE_DATABASES_RE.search(sentence)):
        return terms
    members = set(umbrella_parts(_DATABASE_MEMBERS) or ())
    named = {part for term in lowered for part in term.split(" / ")}
    return terms if named & (members | {_DATABASE_MEMBERS}) else [*terms, _DATABASE_MEMBERS]


def _drop_subsumed(terms: list[str]) -> list[str]:
    present = {term.lower() for term in terms}
    hidden = {part for key, parts in _SUBSUMED.items() if key in present for part in parts}
    return [term for term in terms if term.lower() not in hidden]


# "back-end (Node.js, Golang)", "tools (GitHub Copilot, Claude similar)": a bracket after a general
# noun lists examples of it, and any one of them meets the requirement.
_GENERAL_NOUN_BEFORE_PAREN_RE = re.compile(
    r"(?:back-?end|front-?end|databases?|tools?|technologies|platforms?|frameworks?|languages?|"
    r"infrastructure|services|stack|containerization|orchestration)\s*$",
    re.IGNORECASE,
)


def _bracket_example_runs(
    sentence: str, spans: list[tuple[int, int]], taken: set[tuple[int, int]]
) -> list[list[tuple[int, int]]]:
    runs: list[list[tuple[int, int]]] = []
    for open_paren in re.finditer(r"\(", sentence):
        close = sentence.find(")", open_paren.end())
        if close == -1 or not _GENERAL_NOUN_BEFORE_PAREN_RE.search(sentence[: open_paren.start()]):
            continue
        inner = sentence[open_paren.end() : close]
        if "/" in inner or re.search(r"\band\b|&", inner, re.IGNORECASE):
            # "(JavaScript/TypeScript, Vue/React)" has rows of its own; "(WSDL, SOAP, and XML)"
            # asks for all of them
            continue
        inside = [
            span
            for span in spans
            if open_paren.end() <= span[0] and span[1] <= close and span not in taken
        ]
        if len(inside) >= 2:
            runs.append(inside)
    return runs


# "Solid understanding of…" says the understanding is good; it is not SOLID, the design principles.
_SOLID_ADJECTIVE_RE = re.compile(
    r"\bsolid(?=\s+(?:understanding|experience|knowledge|grasp|foundations?|background|proficiency|"
    r"command|expertise|familiarity|hands[\s-]on)\b)",
    re.IGNORECASE,
)


def find_terms_to_confirm(sentence: str) -> list[str]:
    """Words that are also skills ("solid" / SOLID) but are written here in a form that reads as
    ordinary English. They are not scored; the caller asks the user which meaning is intended."""
    found: list[str] = []
    adjective = {m.start() for m in _SOLID_ADJECTIVE_RE.finditer(sentence)}
    lower = sentence.lower()
    for solid in re.finditer(r"\bsolid\s+", lower):  # "solid JavaScript": the adjective again
        following = lower[solid.end() :]
        named = _TERM_RE.match(following)
        if named and _group_of(named.group()) in _ADJECTIVE_BEFORE_GROUPS:
            adjective.add(solid.start())
    for match in _TERM_RE.finditer(sentence.lower()):
        if match.start() in adjective:
            continue
        word = match.group()
        term = word if word in _CAPS_ONLY else word[:-1] if word[:-1] in _CAPS_ONLY else ""
        if term and not sentence[match.start() : match.end()].isupper() and term not in found:
            found.append(term)
    return found


_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*")
# Both the word and the term must be this long. Shorter ones sit one letter from too many ordinary
# words ("sprint" and "spring", "signal" and "SignalR", "informs" and "WinForms"), and a flag that
# fires on every posting that mentions a sprint is worse than none.
_TYPO_MIN_LENGTH = 8


def _one_edit_apart(a: str, b: str) -> bool:
    """True when ``a`` becomes ``b`` by one insertion, deletion, substitution or swap."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diffs = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
        if len(diffs) == 1:
            return True
        i = diffs[0]
        return len(diffs) == 2 and diffs[1] == i + 1 and a[i] == b[i + 1] and a[i + 1] == b[i]
    short, long = (a, b) if len(a) < len(b) else (b, a)
    return any(short == long[:i] + long[i + 1 :] for i in range(len(long)))


_SINGLE_WORD_TERMS = tuple(t for t in _VOCABULARY if t.isalpha() and len(t) >= _TYPO_MIN_LENGTH)


def _is_known_form(lower: str, known: set[str]) -> bool:
    """A vocabulary term, its plural or singular, or a term with a version number ("python3")."""
    stem = lower.rstrip("0123456789")
    return any(
        form in known for form in (lower, stem, lower[:-1], lower[:-2], lower + "s", lower + "es")
    )


_NAME_SPLIT_RE = re.compile(r",|;|/|\s+or\s+|\s+and\s+", re.IGNORECASE)


def find_unknown_names(sentence: str) -> list[str]:
    """Capitalised names in a list of examples ("such as MuleSoft", "…, Foo, or similar") that
    are not in the vocabulary. They are not scored; the caller shows them so the user can see
    what the posting named that the skill list does not know."""
    segments: list[str] = []
    examples = _EXAMPLES_RE.search(sentence)
    if examples:
        tail = sentence[examples.end() :]
        end = _EXAMPLES_END_RE.search(tail)
        segments.append(tail[: end.start() if end else len(tail)])
    alt = _ALTERNATIVES_RE.search(sentence)
    if alt:
        before = sentence[: alt.start()]
        first_comma = before.find(",")
        if first_comma >= 0:  # the words before the first comma are the sentence, not a name
            segments.append(before[first_comma + 1 :])
    found: list[str] = []
    for segment in segments:
        for piece in _NAME_SPLIT_RE.split(segment):
            name = piece.strip(" :()").rstrip(". ")
            if not name or not name[0].isupper() or len(name.split()) > 3:
                continue
            # "Go" alone reads as the verb, but it is in the skill list, not an unknown name
            if name.lower() in _VOCABULARY or extract_skill_terms(name):
                continue
            if name.lower() in (n.lower() for n in found):
                continue
            found.append(name)
    return found


def find_possible_typos(sentence: str) -> list[tuple[str, str]]:
    """``(word, term)`` pairs: a word the vocabulary does not know that is one letter from a long
    vocabulary term ("Typscript" -> "typescript"). Reported for the user to check; never scored."""
    known = set(_VOCABULARY)
    found: list[tuple[str, str]] = []
    for match in _WORD_RE.finditer(sentence):
        word = match.group()
        lower = word.lower()
        if len(lower) < _TYPO_MIN_LENGTH or _is_known_form(lower, known):
            continue
        term = next((t for t in _SINGLE_WORD_TERMS if _one_edit_apart(lower, t)), None)
        if term and all(lower != w.lower() for w, _ in found):
            found.append((word, term))
    return found


def extract_skill_terms(sentence: str, vocabulary: tuple[str, ...] | None = None) -> list[str]:
    """The skill terms in ``sentence`` (see ``_extract_terms``), plus mobile development when the
    sentence asks for it in a list such as "web, backend, and mobile"."""
    found = _extract_terms(sentence, vocabulary)
    if (
        vocabulary is None
        and names_mobile_in_a_list(sentence)
        and not any(part.lower() in _MOBILE_TERMS for t in found for part in t.split(" / "))
    ):
        found = [*found, "mobile development"]
    return found


def _extract_terms(sentence: str, vocabulary: tuple[str, ...] | None = None) -> list[str]:
    """Return the skill terms found in ``sentence``, in its own spelling, de-duplicated.

    Terms joined by "or comparable/similar/…", and the examples listed after "such as" /
    "e.g." / "including" / "like", come back as ONE entry, ``"A / B / C"``, because the fit
    engine scores a ``/``-joined skill by its best evidence (any alternative suffices). So do
    two or more terms of one alternatives group (ORMs, cloud platforms, front-end frameworks,
    ...; see ``skill_vocabulary.json``) joined by "/" or "or", never by "and".
    """
    pattern = _TERM_RE if vocabulary is None else _compile(vocabulary)
    matches = list(pattern.finditer(sentence.lower()))
    if not matches:  # a phrase can name a skill with no vocabulary word in it
        return phrase_expansion(sentence) if vocabulary is None else []

    spans = [(m.start(), m.end()) for m in matches]
    if vocabulary is None:  # ordinary English words count only in capitals ("SOLID", not "Solid")
        spans = [
            (s, e)
            for s, e in spans
            if sentence[s:e].lower() not in _CAPS_ONLY or sentence[s:e].isupper()
        ]
        if not spans:
            return []
    if vocabulary is None:  # "REST" is the skill; "the rest of the team" is not
        spans = [
            (s, e)
            for s, e in spans
            if sentence[s:e].lower() not in _CAPS_ONLY_QUIET or sentence[s:e].isupper()
        ]
        if not spans:
            return []
    if vocabulary is None:
        spans = _drop_kind_nouns(sentence, _drop_unlisted_list_only(sentence, spans))
        if not spans:
            return []
    # "comfortable working directly with T-SQL without reliance on Entity Framework": not asked for
    spans = [
        (s, e) for s, e in spans if not _NEGATED_BEFORE_RE.search(sentence[max(0, s - 40) : s])
    ]
    if not spans:
        return []
    concept = _CONCEPT_EXAMPLES_RE.search(sentence)
    if concept and any(e <= concept.start() for _, e in spans):
        spans = [(s, e) for s, e in spans if e <= concept.start()]
    known = set(_VOCABULARY if vocabulary is None else vocabulary)
    alternatives: list[tuple[int, int]] = []
    dropped: set[tuple[int, int]] = set()  # umbrella labels, replaced by their examples
    alt = _ALTERNATIVES_RE.search(sentence)
    examples = _EXAMPLES_RE.search(sentence)
    if examples is None and vocabulary is None:
        # "the Power Platform ecosystem (Power Apps, Power BI, SharePoint)": a bracket after a
        # category term lists examples of it, exactly as "such as" would.
        for paren in _PAREN_OPEN_RE.finditer(sentence):
            label = _category_label(sentence, spans, paren.start())
            if label and label[1]:
                examples = paren
                break
    if alt:
        before = sentence[: alt.start()]
        breaks = list(_CLAUSE_BREAK_RE.finditer(before))
        clause_start = breaks[-1].end() if breaks else 0
        if examples and clause_start < examples.end() <= alt.start():
            clause_start = examples.end()  # the label before "such as" is not an alternative
        alternatives = [(s, e) for s, e in spans if clause_start <= s and e <= alt.start()]
        # "Generative AI, GitHub Copilot, or equivalent AI coding tools": the "AI" after the
        # marker names the kind of tool the alternatives are, not a further requirement.
        tail_end = _CLAUSE_BREAK_RE.search(sentence, alt.end())
        dropped.update(
            (s, e)
            for s, e in spans
            if s >= alt.end()
            and (tail_end is None or e <= tail_end.start())
            and sentence[s:e].lower() in _UMBRELLA_TERMS
        )
        found = _category_label(sentence, spans, examples.start()) if examples else None
        if found and alternatives and found[0] not in alternatives:
            if found[1]:
                alternatives = [found[0], *alternatives]
            else:
                dropped.add(found[0])
    elif examples:
        tail = sentence[examples.end() :]
        end = _EXAMPLES_END_RE.search(tail)
        stop = examples.end() + (end.start() if end else len(tail))
        alternatives = [(s, e) for s, e in spans if examples.end() <= s and e <= stop]
        found = _category_label(sentence, spans, examples.start())
        if found and alternatives:
            if found[1]:
                alternatives = [found[0], *alternatives]
            else:
                dropped.add(found[0])

    out: list[str] = []
    seen: set[str] = set()

    def add(text: str) -> None:
        key = text.lower()
        if key not in seen:
            seen.add(key)
            out.append(text)

    if len(alternatives) >= 2:
        add(" / ".join(_name(sentence, span, known) for span in alternatives))
    chains = _choice_chains(sentence, spans, set(alternatives))
    chained = {span for chain in chains for span in chain}
    either = _either_runs(sentence, spans, set(alternatives) | chained)
    either += _bracket_example_runs(
        sentence, spans, set(alternatives) | chained | {s for run in either for s in run}
    )
    eithered = {span for run in either for span in run}
    runs = _alternative_runs(sentence, spans, set(alternatives) | chained | eithered)
    runs = sorted([*runs, *chains, *either], key=lambda run: run[0])
    run_starting_at = {run[0]: run for run in runs}
    in_a_run = {span for run in runs for span in run}
    for span in spans:
        if span in dropped or (len(alternatives) >= 2 and span in alternatives):
            continue
        if span in run_starting_at:
            add(" / ".join(_name(sentence, run_span, known) for run_span in run_starting_at[span]))
        elif span not in in_a_run:
            add(_name(sentence, span, known))
    if vocabulary is not None:
        return out
    expanded = phrase_expansion(sentence)
    for term in expanded:
        if term.lower() not in {o.lower() for o in out}:
            out.append(term)
    out = _expand_framework_examples(sentence, examples, out)
    out = _add_listed_databases(sentence, _expand_or_other(sentence, out))
    return _drop_covered_umbrellas(_drop_subsumed(out))


# Words that frame a skill without adding to it: "Strong Postgresql skills", "Knowledge of Git".
_FILLER_WORDS = frozenset(
    "strong good solid excellent great working hands-on handson proven deep basic advanced "
    "practical demonstrated extensive proficient proficiency familiarity familiar knowledge "
    "framework frameworks library libraries language languages technology technologies tool tools "
    "platform platforms some firm awareness aware required mandatory essential desirable "
    "application applications database databases "
    "knowledgeable experience experienced skills skill understanding expertise background "
    "command ability with of in using the a an and or to development methodology professional "
    "methodologies practices pipeline pipelines work programming".split()
)
# "Full-stack software development experience" frames the term in two words. "software" alone is
# not filler, so only the pair is dropped, after the term itself has been taken out.
_VENDOR_WORDS = r"(?:microsoft|ms)"
_VENDOR_PREFIX_RE = re.compile(rf"{_VENDOR_WORDS}\s+(?=\S)")
_FRAMING_PHRASE_RE = re.compile(
    r"(?<![a-z0-9-])software\s+(?:development|engineering)(?![a-z0-9-])"
)


def reduce_to_terms(phrase: str) -> list[str] | None:
    """Return the skill terms of a short requirement that is only a term plus filler.

    "Strong Postgresql skills" gives ``["Postgresql"]``; "Good SQL knowledge" gives ``["SQL"]``.
    Returns ``None`` when the phrase holds no known term or more than one ("CD with GitHub
    Actions" stays whole; an "A / B" alternatives entry counts as one), holds no filler (nothing to strip), or
    holds any other word ("Azure fundamentals" keeps its "fundamentals"), so a meaningful word is
    never thrown away. Never scored here: this only decides what the engine is asked to find.
    """
    terms = extract_skill_terms(phrase)
    if len(terms) != 1:  # two terms joined by "with"/"and" are a different requirement
        return None
    rest = phrase.lower()
    for term in terms:
        for part in term.split(" / "):
            rest = re.sub(re.escape(part.lower()) + r"s?(?![a-z0-9])", " ", rest)
    rest, framed = _FRAMING_PHRASE_RE.subn(" ", rest)
    words = re.findall(r"[a-z0-9'-]+", rest)
    if not (words or framed) or any(w not in _FILLER_WORDS for w in words):
        return None
    return terms


def reduce_vendor_name(phrase: str) -> list[str] | None:
    """The term of a piece that is only a vendor in front of a known name: "Microsoft .NET" gives
    ``[".NET"]``. ``None`` when anything else is in the piece, so "Microsoft Teams" or a piece with
    two terms stays as written."""
    match = _VENDOR_PREFIX_RE.match(phrase.strip().lower())
    if not match:
        return None
    rest = phrase.strip()[match.end() :].rstrip(" .")
    terms = extract_skill_terms(rest)
    if len(terms) == 1 and terms[0].lower() == rest.lower():
        return terms
    return reduce_to_terms(rest)


_LANGUAGE_GROUPS = frozenset({"server-side language", "javascript family"})
# A tool, platform or data store is not a framework that runs inside a language: "Kubernetes in
# Java" and "SQL in Python" say where the first is used, so each stays one line.
_NOT_A_FRAMEWORK_GROUPS = frozenset(
    {
        "database kind",
        "relational database",
        "nosql database",
        "cloud platform",
        "message broker",
        "ci/cd platform",
        "infrastructure as code tool",
        "monitoring tool",
        "source control",
        "unix-like operating system",
        "browser test tool",
        "api client",
    }
)
_NOT_A_FRAMEWORK_TERMS = frozenset({"docker", "kubernetes", "k8s", "helm"})


def terms_in_terms(phrase: str) -> list[str] | None:
    """Both terms of a piece that is only "<term> in <term>": ".NET Framework in C#" gives
    ``[".NET Framework", "C#"]``. The posting names the framework and the language, so each is
    its own requirement. ``None`` for anything else (a third term, another word, no "in"), and
    when the second term is not a programming language or the first is a language, tool, platform
    or data store ("Python in Java" names two languages, not one inside the other): "Docker in Azure" and "Kubernetes in Java" only say where the first runs."""
    terms = extract_skill_terms(phrase)
    if len(terms) != 2 or any(" / " in term for term in terms):
        return None
    lower = phrase.lower().strip().rstrip(" .")
    for first, second in (terms, terms[::-1]):
        if _GROUP_OF.get(second.lower()) not in _LANGUAGE_GROUPS:
            continue
        if (
            _GROUP_OF.get(first.lower()) in _NOT_A_FRAMEWORK_GROUPS | _LANGUAGE_GROUPS
            or first.lower() in _NOT_A_FRAMEWORK_TERMS
        ):
            continue
        if re.fullmatch(
            rf"(?:{_VENDOR_WORDS}\s+)?{re.escape(first.lower())}\s+in\s+{re.escape(second.lower())}",
            lower,
        ):
            return terms
    return None


# Words that offer a choice or an example instead of listing requirements. A sentence holding one
# is left to the alternatives rules above ("A / B" entries) or rated whole.
_CHOICE_WORDS_RE = re.compile(
    r"\bor\b|/|\be\.g\.|\bsuch as\b|\blike\b|\bincluding\b|\bsimilar\b|\bcomparable\b|"
    r"\bequivalent\b|\bother\b|\beither\b|\bpreferably\b",
    re.IGNORECASE,
)


# What may sit between two terms of a plain list: ", " / ", and " / " and " / " & ".
_LIST_SEPARATOR_RE = re.compile(r"\s*(?:,\s*(?:and\s+)?|&\s*)|\s+and\s+", re.IGNORECASE)


def conjoined_terms(sentence: str) -> list[str] | None:
    """Return the terms of a requirement that is only a LIST of skills plus filler.

    "Experience with Azure and REST APIs" gives ``["Azure", "REST API"]``: the posting asks for
    both, so each is its own requirement and a missing one shows as a gap instead of hiding
    behind the other. Like ``reduce_to_terms`` it returns ``None`` whenever it would have to
    reinterpret the sentence:

    * fewer than two terms, or an alternatives entry ("A / B");
    * anything but a comma or "and" between two terms ("Monitoring and observability with Azure
      Monitor" and "xunit testing" are descriptions, not lists);
    * a parenthesis ("Accessibility (WCAG)" is one requirement explained, not two);
    * a choice or examples ("or", "such as", "e.g.");
    * a meaningful word before the first term or after the last ("Azure fundamentals").

    Never scored here: this only decides what the engine is asked to find.
    """
    terms = extract_skill_terms(sentence)
    if len(terms) < 2 or any(" / " in term for term in terms) or "(" in sentence:
        return None
    lower = sentence.lower()
    spans: list[tuple[int, int]] = []
    for term in terms:
        found = re.search(
            r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?:e?s)?(?![a-z0-9])", lower
        )
        if found is None:
            return None
        spans.append((found.start(), found.end()))
    spans.sort()
    for (_, end), (start, _) in zip(spans, spans[1:], strict=False):
        if not _LIST_SEPARATOR_RE.fullmatch(lower[end:start]):
            return None
    edges = lower[: spans[0][0]] + " " + lower[spans[-1][1] :]
    if _CHOICE_WORDS_RE.search(edges):
        return None
    if any(w not in _FILLER_WORDS for w in re.findall(r"[a-z0-9'-]+", edges)):
        return None
    return terms


def listed_names(sentence: str) -> list[str] | None:
    """Return the names of a sentence that is a list of three or more short items, one name each.

    "Microservices, application monitoring, logging, and observability" gives
    ``["Microservices", "monitoring", "logging", "observability"]``: the posting asks for all four,
    so each is its own requirement (ADR 0060). ``conjoined_terms`` cannot read it because
    "application" sits before "monitoring"; here an item may carry up to two other words, but only
    filler words ("application", "database"), so "Azure Data Factory" is never reduced to "Azure".

    Returns ``None`` whenever it would have to reinterpret the sentence: fewer than three items, a
    choice or example ("or", "such as", a slash), a bracket or a colon, an item with more than
    three words, or an item that is not exactly one name plus filler.
    """
    text = sentence.strip().rstrip(".")
    if ":" in text:
        return None
    return _one_name_each(text, minimum=3)


def _one_name_each(text: str, minimum: int) -> list[str] | None:
    """The names of ``text`` when it is a plain list whose every item is one name plus filler."""
    if "(" in text or _CHOICE_WORDS_RE.search(text):
        return None
    names = extract_skill_terms(text)
    if len(names) < minimum or any(" / " in name for name in names):
        return None
    items = [item.strip() for item in _LIST_SEPARATOR_RE.split(text) if item.strip()]
    if len(items) != len(names):
        return None
    for item, name in zip(items, names, strict=True):
        words = re.findall(r"[a-z0-9'.#+-]+", item.lower())
        if len(words) > 3:
            return None
        found = re.search(
            r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?:e?s)?(?![a-z0-9])", item.lower()
        )
        if found is None:
            return None
        around = item.lower()[: found.start()] + " " + item.lower()[found.end() :]
        if any(w not in _FILLER_WORDS for w in re.findall(r"[a-z0-9'-]+", around)):
            return None
    return names


def _vocabulary_data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        Path(__file__).with_name("skill_vocabulary.json").read_text(encoding="utf-8")
    )
    return data


@functools.lru_cache(maxsize=1)
def _descriptor_settings() -> tuple[tuple[str, ...], tuple[str, ...], dict[str, tuple[str, ...]]]:
    data = _vocabulary_data()
    for key in ("trailing_descriptors", "leading_descriptors"):
        raw = data.get(key, [])
        if not isinstance(raw, list) or not all(isinstance(w, str) for w in raw):
            raise ValueError(f"skill_vocabulary.json {key!r} must be a list of strings")
    both = data.get("rated_by_all", {})
    if not isinstance(both, dict) or not all(
        isinstance(v, list) and len(v) >= 2 and all(isinstance(n, str) for n in v)
        for v in both.values()
    ):
        raise ValueError(
            "skill_vocabulary.json 'rated_by_all' must map wording to two or more names"
        )
    return (
        tuple(w.strip().lower() for w in data.get("trailing_descriptors", [])),
        tuple(w.strip().lower() for w in data.get("leading_descriptors", [])),
        {k.strip().lower(): tuple(n.strip().lower() for n in v) for k, v in both.items()},
    )


@functools.lru_cache(maxsize=1)
def _framing_prefix() -> re.Pattern[str]:
    """ "[strong] [backend] experience with ": the lead-in of a line that only says how much of a
    skill, and on which side of the system, is wanted (ADR 0062)."""
    data = _vocabulary_data()
    words: dict[str, list[str]] = {}
    for key in ("lead_in_qualifiers", "side_words"):
        raw = data.get(key, [])
        if not isinstance(raw, list) or not all(isinstance(w, str) and w.strip() for w in raw):
            raise ValueError(f"skill_vocabulary.json {key!r} must be a list of non-empty strings")
        words[key] = sorted((w.strip().lower() for w in raw), key=len, reverse=True)

    def optional(key: str) -> str:
        names = "|".join(re.escape(w) for w in words[key])
        return rf"(?:(?:{names})\s+)?" if names else ""

    return re.compile(
        rf"^{optional('lead_in_qualifiers')}{optional('side_words')}"
        r"(?:experience|experienced)\s+(?:with|in|using|writing|building|developing)\s+"
    )


@functools.lru_cache(maxsize=1)
def bare_prose_words() -> frozenset[str]:
    """Words that name no skill when they stand alone as one phrase of a sentence (ADR 0063)."""
    raw = _vocabulary_data().get("bare_prose_words", [])
    if not isinstance(raw, list) or not all(isinstance(w, str) and w.strip() for w in raw):
        raise ValueError(
            "skill_vocabulary.json 'bare_prose_words' must be a list of non-empty strings"
        )
    return frozenset(w.strip().lower() for w in raw)


@functools.lru_cache(maxsize=1)
def no_plural_terms() -> frozenset[str]:
    """Terms that never take a plural ending when matched in the profile: "go" must not find "goes"."""
    raw = _vocabulary_data().get("no_plural_forms", [])
    if not isinstance(raw, list) or not all(isinstance(w, str) and w.strip() for w in raw):
        raise ValueError(
            "skill_vocabulary.json 'no_plural_forms' must be a list of non-empty strings"
        )
    terms = frozenset(w.strip().lower() for w in raw)
    for term in sorted(terms - set(load_vocabulary())):
        raise ValueError(f"no_plural_forms term {term!r} is not in 'terms'")
    return terms


# A word that is also the language ("go") counted in profile text only when its neighbours say so.
# The profile text is lower-case by the time it is searched, so the capital letter the posting
# parser relies on is gone; the neighbours stand in for it.
_LANGUAGE_PREVIOUS_RE = re.compile(r"(?:^|[,;/|(:\n\u2022]\s*|\b(?:using|in|with|and|or|of)\s+)$")
_LANGUAGE_NEXT_RE = re.compile(r"\s*(?:$|[,;/|).:\n\u2022])")


def counts_as_term(term: str, text: str, start: int, end: int) -> bool:
    """Whether the match of ``term`` at ``text[start:end]`` names the skill.

    Any term but a list-only one ("go") always does. A list-only term counts only as a member of
    a list of skills or after a word like "in" or "using", and only when what follows ends the
    list or the phrase: "services in go.", "python, go, sql" and "python go" count; "go live",
    "go-to-market" and "did not go to production" do not (the vocabulary notes that "go to
    market" is not the language).
    """
    if term not in _LIST_ONLY:
        return True
    before, after = text[:start], text[end:]
    previous_ok = bool(_LANGUAGE_PREVIOUS_RE.search(before)) or _ends_with_skill_term(before)
    next_ok = (
        bool(_LANGUAGE_NEXT_RE.match(after))
        or _GO_LANGUAGE_AFTER_RE.match(after) is not None
        or _starts_with_skill_term(after)
    )
    return previous_ok and next_ok


def _is_list_only_word(word: str) -> bool:
    return any(word == term or word in (term + "s", term + "es") for term in _LIST_ONLY)


def _ends_with_skill_term(before: str) -> bool:
    trimmed = before.rstrip()
    if not trimmed:
        return False
    for found in _TERM_RE.finditer(trimmed[-40:]):
        if found.end() == len(trimmed[-40:]) and not _is_list_only_word(found.group(0)):
            return True
    return False


def _starts_with_skill_term(after: str) -> bool:
    rest = re.sub(r"^\s+(?:(?:and|or)\s+)?", "", after)
    if rest == after:
        return False
    found = _TERM_RE.match(rest)
    return found is not None and not _is_list_only_word(found.group(0))


@functools.lru_cache(maxsize=2)
def _quality_list(key: str) -> frozenset[str]:
    raw = _vocabulary_data().get(key, [])
    if not isinstance(raw, list) or not all(isinstance(w, str) and w.strip() for w in raw):
        raise ValueError(f"skill_vocabulary.json: '{key}' must be a list of words")
    return frozenset(_spaced(w) for w in raw)


def _spaced(text: str) -> str:
    return " ".join(text.lower().replace("-", " ").split())


def is_quality_word(piece: str) -> bool:
    """True for a word that only describes code ("clean", "well-documented") (ADR 0073)."""
    return _spaced(piece) in _quality_list("quality_words")


def without_quality_words(piece: str) -> str:
    """ "reliable microservices" is microservices. The leading describing words are dropped only
    when what is left names a skill (ADR 0073)."""
    words = piece.split()
    while len(words) > 1 and is_quality_word(words[0]):
        words = words[1:]
    rest = " ".join(words)
    return rest if extract_skill_terms(rest) else piece


def names_only_code_quality(item: str) -> bool:
    """True for a line that says what the code should be like and names no skill, such as
    "Clean, maintainable code" or "Writing readable and testable software" (ADR 0073)."""
    if extract_skill_terms(item):
        return False
    text = _spaced(re.sub(r"[,;/&.]", " ", item))
    found = False
    # longest first, so "well documented" is taken before "documented"
    for word in sorted(_quality_list("quality_words"), key=len, reverse=True):
        text, count = re.subn(rf"\b{re.escape(word)}\b", " ", text)
        found = found or count > 0
    allowed = _quality_list("quality_nouns") | {"and", "write", "writing"}
    return found and all(word in allowed for word in text.split())


def reduced_wordings(normalized: str) -> list[str]:
    """The names a requirement's wording stands for once its describing words are dropped.

    "Kubernetes container orchestration" is Kubernetes, "Experience with OpenAPI specifications" is
    OpenAPI, "HTTP API design" is API design, "Microsoft Azure App Services" is Azure App Service.
    A line in ``rated_by_all`` gives every name it joins ("T-SQL stored procedures"): the caller
    rates the weakest. Returns ``[]`` when nothing could be dropped. Never scored here (ADR 0061).
    """
    trailing, leading, both = _descriptor_settings()
    text = _framing_prefix().sub("", normalized.strip())
    if text in both:
        return list(both[text])
    for word in leading:
        if text.startswith(word + " "):
            text = text[len(word) + 1 :]
    for word in trailing:
        if text.endswith(" " + word):
            text = text[: -len(word) - 1].strip()
    text = re.sub(r"^microsoft\s+(?=azure\b)", "", text)
    if text.endswith(" services"):
        text = text[:-1]  # the plural of a service name is still that service
    return [text] if text and text != normalized.strip() else []


@functools.lru_cache(maxsize=1)
def _database_settings() -> tuple[frozenset[str], frozenset[str]]:
    data = _vocabulary_data()
    for key in ("database_headings", "database_products"):
        raw = data.get(key, [])
        if not isinstance(raw, list) or not all(isinstance(w, str) for w in raw):
            raise ValueError(f"skill_vocabulary.json {key!r} must be a list of strings")
    known = set(load_vocabulary())
    products = frozenset(p.strip().lower() for p in data.get("database_products", []))
    for product in sorted(products - known):
        raise ValueError(f"database_products {product!r} is not in 'terms'")
    return frozenset(h.strip().lower() for h in data.get("database_headings", [])), products


def database_list(sentence: str) -> list[str] | None:
    """ "Relational databases: Postgres, SQL, MySQL" gives the heading and one name per product.

    The heading stays its own requirement. In a list of database products a bare "SQL" means SQL
    Server, so it is rated as SQL Server, not as the query language (ADR 0061). Returns ``None``
    unless the heading is a known database heading and every item is one name.
    """
    headings, products = _database_settings()
    head, colon, tail = sentence.strip().rstrip(".").partition(":")
    if not colon or head.strip().lower() not in headings:
        return None
    names = _one_name_each(tail.strip(), minimum=2)
    if names is None:
        return None
    others = [n for n in names if n.lower() in products]
    if not others:
        return None
    names = ["SQL Server" if n.lower() == "sql" and others else n for n in names]
    return [head.strip(), *dict.fromkeys(names)]
