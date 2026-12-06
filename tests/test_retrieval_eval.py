"""The recall floor: retrieval quality must not silently get worse.

Runs the labelled demo queries against the fictional demo vault with recorded embeddings, so it
needs no embedding service. The real-vault floor (hybrid recall@3 of 21/24) is checked by hand
with ``scripts/eval_retrieval.py`` because it needs Ollama and the private learning history.

The production-use floors run short skill terms over every kind of chunk. The demo vault is too
small to show the real vault's weaknesses, so they only catch a regression.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from jobomatic import bootstrap
from jobomatic.retrieval import service
from jobomatic.retrieval.adapters.sqlite_index import SqliteIndex
from tests.retrieval_recorded import ReplayEmbedder

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "retrieval"

# Measured when the demo vectors were recorded; raise it when retrieval improves, never lower it.
HYBRID_RECALL_AT_3_FLOOR = 18
# Production use on the demo vault, as measured: raise them when it improves, never lower them.
OWN_WORK_SHOWN_FLOOR = 13  # of 13 queries with work or portfolio evidence
# Re-measured when results were grouped (ADR 0047): 37 of 45 returned items, from 35 of 37. Each
# group fills its own places, so more relevant items show and the share of relevant ones is lower.
# Re-measured for the higher bar without a searched word (ADR 0048): 36 of 38. The one relevant
# item lost says "ASP.NET" for the query ".net".
RELEVANT_SHOWN_FLOOR = 36
RELEVANT_SHARE_FLOOR = 0.94
LEFT_EMPTY_FLOOR = 10  # of 10 queries that should return nothing


def _evaluate():
    spec = importlib.util.spec_from_file_location(
        "eval_retrieval", ROOT / "scripts" / "eval_retrieval.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def indexed(tmp_path):
    embedder = ReplayEmbedder(FIXTURES / "demo-vectors.json")
    store = SqliteIndex(tmp_path / "evidence.sqlite")
    service.build_index(bootstrap.retrieval_chunks(), embedder, store)
    return store, embedder


@pytest.fixture
def evaluated(indexed):
    store, embedder = indexed
    cases = _load("demo_eval_queries.json")["queries"]
    return _evaluate().evaluate(store, embedder, cases, 3), len(cases)


def test_hybrid_retrieval_meets_the_recall_floor(evaluated):
    results, total = evaluated
    assert results["hybrid"][1] >= HYBRID_RECALL_AT_3_FLOOR, (results, total)


def test_hybrid_is_no_worse_than_keywords_alone(evaluated):
    results, _ = evaluated
    assert results["hybrid"][1] >= results["keyword only"][1]
    assert results["hybrid"][1] >= results["semantic only"][1] - 1


def test_production_use_meets_the_floors(indexed):
    store, embedder = indexed
    result = _evaluate().evaluate_production(store, embedder, _load("demo_production_queries.json"))
    assert result["stale"] == [], "these labels match no demo chunk"
    assert result["unknown_exclusions"] == []
    assert result["shown"]["own"] >= OWN_WORK_SHOWN_FLOOR, result
    assert result["relevant_returned"] >= RELEVANT_SHOWN_FLOOR, result
    assert result["relevant_returned"] / result["returned"] >= RELEVANT_SHARE_FLOOR, result
    assert result["empty"] >= LEFT_EMPTY_FLOOR, result


def test_each_work_and_portfolio_item_is_counted(indexed):
    store, embedder = indexed
    module = _evaluate()
    labels = _load("demo_production_queries.json")
    items = module.evaluate_production(store, embedder, labels)["items"]
    assert {v["kind"] for v in items.values()} <= {"experience", "story", "project"}
    assert all(0 <= v["shown"] <= v["evidence_for"] for v in items.values())
    shown_never = module.summary(module.evaluate_production(store, embedder, labels))
    never = sum(not v["shown"] for v in items.values())
    assert shown_never["Work and portfolio items never shown"] == f"{never}/{len(items)}"


def test_a_changed_label_makes_the_baseline_incomparable():
    module = _evaluate()
    labels = _load("demo_production_queries.json")
    changed = {**labels, "expect_nothing": [*labels["expect_nothing"], "one more"]}
    assert module.fingerprint(labels) != module.fingerprint(changed)
    assert module.fingerprint(labels) == module.fingerprint({**labels, "_comment": "x"})


def test_a_label_that_matches_nothing_is_reported_not_scored(indexed):
    store, embedder = indexed
    labels = {"queries": [{"query": "angular", "terms": ["fortran"]}], "expect_nothing": []}
    result = _evaluate().evaluate_production(store, embedder, labels)
    assert result["stale"] == ["angular"]
    assert result["returned"] == 0


def test_an_excluded_chunk_does_not_count_as_evidence(indexed):
    store, _ = indexed
    module = _evaluate()
    case = {"query": "c#", "terms": ["c#"], "exclude": ["project:CookingTime"]}
    ids = {c.id for c in module.labelled(store.chunks(), case)}
    assert ids and "project:CookingTime" not in ids
    labels = {"queries": [{**case, "exclude": ["project:Renamed"]}], "expect_nothing": []}
    assert module.unknown_exclusions(store.chunks(), labels) == ["project:Renamed"]


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("Built it with Java and Spring", "java", True),
        ("Built it with JavaScript", "java", False),
        ("Designed REST APIs", "api", True),
        ("An ASP.NET Core service", ".net", False),  # name ASP.NET as its own term
        ("Written in C#.", "c#", True),
        ("Written in C++", "c", False),
        ("Release through CI/CD pipelines", "ci/cd", True),
    ],
)
def test_a_label_word_matches_whole_words_only(text, term, expected):
    assert _evaluate().mentions(text, [term]) is expected
