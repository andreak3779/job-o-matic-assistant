"""Results grouped by source, with what the profile will not let them show (ADR 0047)."""

from __future__ import annotations

import pytest

from jobomatic import bootstrap
from jobomatic.commands import search as search_command
from jobomatic.fit.engine import evidence_limits
from jobomatic.profile.model import EvidenceLevel, Gap, GapSeverity, ProductionUse
from jobomatic.retrieval import service
from jobomatic.retrieval.adapters.sqlite_index import SqliteIndex
from jobomatic.retrieval.model import Chunk, Hit, SkillEvidence
from tests.retrieval_fakes import FakeEmbedder


def _chunk(number: int, kind: str, text: str = "redis caching", **extra) -> Chunk:
    return Chunk(id=f"{kind}:{number}", kind=kind, title=f"{kind} {number}", text=text, **extra)


@pytest.fixture
def store(tmp_path):
    chunks = [_chunk(n, "course") for n in range(5)]
    chunks += [_chunk(0, "experience", "kept a redis cache", local_only=True)]
    chunks += [_chunk(0, "project", "a project with a redis cache")]
    index = SqliteIndex(tmp_path / "evidence.sqlite")
    service.build_index(chunks, FakeEmbedder(), index)
    return index


def test_many_courses_cannot_push_work_or_a_project_out(store):
    hits = service.search_groups(store, "redis caching", FakeEmbedder(), min_score=0.0)
    assert [h.chunk.kind for h in hits] == ["experience", "project", "course", "course"]


def test_the_query_is_embedded_once(store):
    embedder = FakeEmbedder()
    service.search_groups(store, "redis", embedder, min_score=0.0)
    assert len(embedder.calls) == 1


def test_the_cutoff_applies_to_every_group(store):
    assert service.search_groups(store, "redis", FakeEmbedder(), min_score=2.0) == []


def _hit(kind: str, number: int = 0, **extra) -> Hit:
    return Hit(chunk=_chunk(number, kind, **extra), score=0.9, semantic=0.9, keyword=0.0)


def test_the_groups_are_headed_and_numbered_through():
    item = SkillEvidence("redis", hits=[_hit("experience"), _hit("course"), _hit("course", 1)])
    text = service.render_markdown([item])
    assert text.index("### Work") < text.index("### Portfolio") < text.index("### Coursework")
    assert "1. experience 0" in text and "2. course 0" in text and "3. course 1" in text
    assert "### Portfolio\n\nNothing above the score cutoff." in text


def test_a_source_that_was_not_searched_is_not_called_empty():
    item = SkillEvidence("redis", hits=[_hit("course")], kinds=frozenset({"course", "project"}))
    text = service.render_markdown([item])
    assert "### Work" not in text
    assert "Not searched: work." in text


def test_a_citation_is_the_number_the_reader_sees():
    seen: list[str] = []
    hits = [_hit("experience", local_only=True), _hit("course")]

    def chat(prompt: str) -> str:
        seen.append(prompt)
        return "A course covers it [2]."

    rationale, note = service.explain("redis", hits, chat, lambda _t: [])
    assert (rationale, note) == ("A course covers it [2].", None)
    assert "[2] (course)" in seen[0] and "[1]" not in seen[0]


def test_a_citation_of_an_unsent_item_is_discarded():
    hits = [_hit("experience", local_only=True), _hit("course")]
    rationale, note = service.explain("redis", hits, lambda _p: "Work shows it [1].", lambda _t: [])
    assert rationale is None and "not provided" in note


# -- what the profile will not let the evidence show ------------------------------------------


@pytest.fixture
def profile():
    loaded = bootstrap.load_profile()
    gaps = [
        Gap(skill="Scala / Clojure", severity=GapSeverity.GENUINE, evidence=EvidenceLevel.OVERVIEW),
        Gap(
            skill="perl — scripts only",
            severity=GapSeverity.GENUINE,
            evidence=EvidenceLevel.PORTFOLIO,
            production_use=ProductionUse.RUDIMENTARY,
        ),
        Gap(skill="terraform", severity=GapSeverity.GENUINE, evidence=EvidenceLevel.COURSE),
    ]
    return loaded.model_copy(update={"skills": loaded.skills.model_copy(update={"gaps": gaps})})


@pytest.mark.parametrize(
    ("requirement", "expected"),
    [
        ("scala", [("Scala / Clojure", "overview")]),
        ("Scala development", [("Scala / Clojure", "overview")]),
        ("ScalaTest", []),
        ("perl", [("perl", "rudimentary")]),
        ("perl / clojure", [("Scala / Clojure", "overview"), ("perl", "rudimentary")]),
        ("terraform", []),
    ],
)
def test_the_limits_name_the_marked_gaps(profile, requirement, expected):
    assert evidence_limits(profile, requirement) == expected


def test_a_search_says_what_the_profile_marks(profile, monkeypatch):
    monkeypatch.setattr(bootstrap, "load_profile", lambda: profile)
    items = [SkillEvidence("scala"), SkillEvidence("perl"), SkillEvidence("terraform")]
    search_command.add_profile_notes(items)
    assert "overview only" in items[0].notes[0]
    assert "rudimentary" in items[1].notes[0]
    assert items[2].notes == []
    assert "> Your profile marks Scala / Clojure" in service.render_markdown(items[:1])
