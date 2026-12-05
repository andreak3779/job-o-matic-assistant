#!/usr/bin/env python3
"""Evaluate evidence retrieval on a hand-labelled query set: keyword, semantic and hybrid.

Two evaluations are printed. The first scores ranking on long phrases over courses, labs and
modules. The second ("production use") asks what the ``evidence`` command asks: short skill
terms, with results grouped by source at the default cutoff, plus queries that should return
nothing. ``--k`` applies to the first evaluation only.

Usage:
  python scripts/eval_retrieval.py                 # your real vault (needs Ollama running)
  python scripts/eval_retrieval.py --demo          # the fictional demo vault (needs Ollama)
  python scripts/eval_retrieval.py --demo --record # also (re)write the recorded demo vectors
  python scripts/eval_retrieval.py --show-labels   # what the labels count as work or portfolio
  python scripts/eval_retrieval.py --details       # also list each query that went wrong
  python scripts/eval_retrieval.py --save-baseline # keep these production-use results

A saved baseline (``eval/retrieval-baseline.json`` in your vault) is shown beside the results of
later runs on that vault.

The recorded vectors (tests/fixtures/retrieval/demo-vectors.json) let CI re-run the demo
evaluation without an embedding service (tests/test_retrieval_eval.py). Re-record them when the
demo vault, its queries or the embedding model change.

The production-use labels give each query the words that mark a chunk as real evidence for it
(whole words, any case, a trailing "s" allowed), and list the queries that should return nothing.
A query may also ``exclude`` chunk ids that use the words without being evidence for it.
They are in ``tests/fixtures/retrieval/demo_production_queries.json`` for the demo vault and in
``eval/retrieval-labels.json`` in your own vault. A word rule is easy to check but only
approximate: it counts a mention as evidence, and the keyword part of the score sees the same
words.

For each method of the first evaluation the table shows recall@1 and recall@k: the share of queries whose correct
evidence is the top result, or among the top k. A cutoff sweep for the hybrid method follows,
so the default ``min_score`` can be chosen from data (ADR 0012).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

DEMO = ROOT / "demo-vault"
DEMO_QUERIES = ROOT / "tests" / "fixtures" / "retrieval" / "demo_eval_queries.json"
REAL_QUERIES = ROOT / "tests" / "fixtures" / "evidence_eval_queries.json"
DEMO_PRODUCTION = ROOT / "tests" / "fixtures" / "retrieval" / "demo_production_queries.json"
RECORDED = ROOT / "tests" / "fixtures" / "retrieval" / "demo-vectors.json"


# The labelled queries name courses, labs and modules, so only those are scored. Resume bullets
# and projects are in the index too, but nothing labels them, so a good match there would count
# as a miss. This also keeps the numbers comparable with the baseline in ADR 0012.
LEARNING_KINDS = frozenset({"course", "lab", "module", "learning_path"})


# Where a piece of evidence comes from, strongest first.
GROUPS = {
    "work": frozenset({"experience", "story"}),
    "portfolio": frozenset({"project"}),
    "learning": LEARNING_KINDS,
}


def correct(title: str, expected: list[str]) -> bool:
    return any(e.lower() in title.lower() for e in expected)


def evaluate(store, embedder, cases, k: int = 3) -> dict[str, tuple[int, int]]:
    """``{method: (recall@1, recall@k)}`` over ``cases`` for keyword, semantic and hybrid."""
    from jobomatic.retrieval import service

    methods = {
        "keyword only": dict(semantic=False, keyword_weight=0.0, min_score=1e-9),
        "semantic only": dict(keyword_weight=0.0, min_score=-1.0),
        "hybrid": dict(min_score=-1.0),
    }
    out: dict[str, tuple[int, int]] = {}
    for name, kw in methods.items():
        r1 = rk = 0
        for case in cases:
            hits = service.search(store, case["query"], embedder, k=k, kinds=LEARNING_KINDS, **kw)
            r1 += bool(hits) and correct(hits[0].chunk.title, case["expected"])
            rk += any(correct(h.chunk.title, case["expected"]) for h in hits)
        out[name] = (r1, rk)
    return out


def mentions(text: str, terms: list[str]) -> bool:
    """True when ``text`` holds one of ``terms`` as whole words, so "java" is not "JavaScript"."""
    return any(
        re.search(rf"(?<![a-z0-9]){re.escape(t.lower())}s?(?![a-z0-9#+])", text.lower())
        for t in terms
    )


def labelled(chunks, case: dict) -> list:
    """The chunks that count as evidence for ``case``."""
    excluded = set(case.get("exclude", []))
    return [c for c in chunks if c.id not in excluded and mentions(c.text, case["terms"])]


def unknown_exclusions(chunks, labels: dict) -> list[str]:
    """Excluded ids that no chunk has, for example after a project was renamed."""
    ids = {c.id for c in chunks}
    return [i for case in labels["queries"] for i in case.get("exclude", []) if i not in ids]


def production_hits(store, query: str, embedder, per_group: int, min_score: float | None):
    """What the ``evidence`` command shows for ``query``. Change this when the command changes."""
    from jobomatic.retrieval import service

    cutoff = {} if min_score is None else {"min_score": min_score}
    return service.search_groups(store, query, embedder, per_group=per_group, **cutoff)


def evaluate_production(store, embedder, labels: dict, k: int = 2, min_score=None) -> dict:
    """How the results for short skill terms look to the person reading them.

    ``shown`` and ``available`` count, per group, the queries that have relevant evidence in that
    group and those for which at least one such chunk is in the results. ``own`` is work or
    portfolio together. ``stale`` lists queries whose terms match no chunk: their labels are
    wrong or out of date, and they are not scored.
    """
    chunks = store.chunks()
    shown = {name: 0 for name in (*GROUPS, "own")}
    available = dict(shown)
    returned = relevant_returned = 0
    own_kinds = GROUPS["work"] | GROUPS["portfolio"]
    # Per work or portfolio item: how many queries it is evidence for, and how often it showed.
    items: dict[str, dict] = {}
    buried: list[str] = []
    stale: list[str] = []
    for case in labels["queries"]:
        relevant = {c.id: c.kind for c in labelled(chunks, case)}
        if not relevant:
            stale.append(case["query"])
            continue
        hits = production_hits(store, case["query"], embedder, k, min_score)
        shown_ids = {h.chunk.id for h in hits}
        for chunk_id, kind in relevant.items():
            if kind in own_kinds:
                item = items.setdefault(chunk_id, {"kind": kind, "evidence_for": 0, "shown": 0})
                item["evidence_for"] += 1
                item["shown"] += chunk_id in shown_ids
        returned += len(hits)
        found = [h.chunk.kind for h in hits if h.chunk.id in relevant]
        relevant_returned += len(found)
        groups = dict(GROUPS, own=own_kinds)
        for name, kinds in groups.items():
            if any(kind in kinds for kind in relevant.values()):
                available[name] += 1
                if any(kind in kinds for kind in found):
                    shown[name] += 1
                elif name == "own":
                    buried.append(case["query"])
    wrongly_answered = {}
    for query in labels["expect_nothing"]:
        hits = production_hits(store, query, embedder, k, min_score)
        if hits:
            wrongly_answered[query] = [f"{h.chunk.title} ({h.score:.2f})" for h in hits]
    return {
        "shown": shown,
        "available": available,
        "returned": returned,
        "relevant_returned": relevant_returned,
        "empty": len(labels["expect_nothing"]) - len(wrongly_answered),
        "expect_nothing": len(labels["expect_nothing"]),
        "items": items,
        "buried": buried,
        "wrongly_answered": wrongly_answered,
        "stale": stale,
        "unknown_exclusions": unknown_exclusions(chunks, labels),
    }


def show_labels(chunks, labels: dict) -> None:
    """Print what each query counts as evidence, for the person who owns the record to check."""
    for case in labels["queries"]:
        matched = labelled(chunks, case)
        learning = sum(c.kind in LEARNING_KINDS for c in matched)
        print(f"\n## {case['query']}\n\nWords: {', '.join(case['terms'])}\n")
        if case.get("exclude"):
            print(f"Excluded: {', '.join(case['exclude'])}\n")
        for c in matched:
            if c.kind in GROUPS["work"] | GROUPS["portfolio"]:
                text = c.title if c.kind != "experience" else f"{c.title}: {c.text}"
                print(f"- {c.kind}: {text[:150]}")
        print(f"- plus {learning} courses, labs, modules or paths")
    print("\n## Should return nothing\n")
    for query in labels["expect_nothing"]:
        print(f"- {query}")


def summary(result: dict) -> dict[str, str]:
    """The headline measures as they are printed and saved."""
    groups = {
        "work": "Work evidence shown, when there is some",
        "portfolio": "Portfolio evidence shown, when there is some",
        "own": "Work or portfolio shown, when there is some",
        "learning": "Coursework shown, when there is some",
    }
    rows = {
        label: f"{result['shown'][name]}/{result['available'][name]}"
        for name, label in groups.items()
    }
    rows["Returned items that are relevant"] = f"{result['relevant_returned']}/{result['returned']}"
    rows["Should-be-empty queries left empty"] = f"{result['empty']}/{result['expect_nothing']}"
    never = sum(not item["shown"] for item in result["items"].values())
    rows["Work and portfolio items never shown"] = f"{never}/{len(result['items'])}"
    return rows


def fingerprint(labels: dict) -> str:
    """Changes when the queries, words or exclusions do, so results stop being comparable.

    How many results are shown is part of what is being measured, so it is not included."""
    scored = {"queries": labels["queries"], "expect_nothing": labels["expect_nothing"]}
    return hashlib.sha256(json.dumps(scored, sort_keys=True).encode()).hexdigest()[:12]


def print_production(
    store, embedder, labels: dict, details: bool, baseline: dict | None = None
) -> dict:
    """Print the production-use results and return them in the form a baseline is saved in."""
    from jobomatic.retrieval.service import PER_GROUP

    result = evaluate_production(store, embedder, labels, PER_GROUP)
    now = {"fingerprint": fingerprint(labels), "measures": summary(result)}
    print(f"\nProduction use (short terms, default cutoff, {PER_GROUP} results per group)")
    if baseline is None:
        print("| Measure | Result |")
        print("| --- | --- |")
        for label, value in now["measures"].items():
            print(f"| {label} | {value} |")
    else:
        print("| Measure | Baseline | Now |")
        print("| --- | --- | --- |")
        for label, value in now["measures"].items():
            print(f"| {label} | {baseline['measures'].get(label, '-')} | {value} |")
        if baseline["fingerprint"] != now["fingerprint"]:
            print("\nThe labels changed since the baseline, so the columns do not compare.")

    projects = {i: v for i, v in result["items"].items() if v["kind"] == "project"}
    if projects:
        print("\n| Project | Queries it is evidence for | Times shown |")
        print("| --- | --- | --- |")
        for chunk_id, item in sorted(projects.items()):
            name = chunk_id.removeprefix("project:")
            print(f"| {name} | {item['evidence_for']} | {item['shown']} |")

    if result["stale"]:
        print(f"\nNot scored, no chunk mentions their words: {', '.join(result['stale'])}")
    if result["unknown_exclusions"]:
        print(f"\nExcluded ids that no chunk has: {', '.join(result['unknown_exclusions'])}")

    print("\nCutoff sweep (production use)")
    print("| Cutoff | Work or portfolio shown | Relevant returned | Left empty |")
    print("| --- | --- | --- | --- |")
    for cutoff in (0.55, 0.60, 0.65, 0.70):
        r = evaluate_production(store, embedder, labels, PER_GROUP, cutoff)
        print(
            f"| {cutoff:.2f} | {r['shown']['own']}/{r['available']['own']} | "
            f"{r['relevant_returned']}/{r['returned']} | {r['empty']}/{r['expect_nothing']} |"
        )

    if details:
        print(f"\nNo work or portfolio shown for: {', '.join(result['buried']) or 'none'}")
        never = [(i, v["evidence_for"]) for i, v in result["items"].items() if not v["shown"]]
        print("\nWork and portfolio items never shown (queries each is evidence for):")
        for chunk_id, count in sorted(never, key=lambda pair: (-pair[1], pair[0])):
            print(f"- {chunk_id}: {count}")
        print("\nShould have been empty:")
        for query, hits in result["wrongly_answered"].items():
            print(f"- {query}: {'; '.join(hits)}")
    return now


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--demo", action="store_true", help="use the fictional demo vault")
    parser.add_argument("--record", action="store_true", help="with --demo: write the vectors")
    parser.add_argument("--show-labels", action="store_true", help="what the labels match")
    parser.add_argument("--details", action="store_true", help="list the queries that went wrong")
    parser.add_argument(
        "--save-baseline", action="store_true", help="keep the production-use results"
    )
    args = parser.parse_args(argv)
    if args.save_baseline and args.demo:
        parser.error("--save-baseline is for your own vault; the demo floors are in the tests")

    scratch = None
    if args.demo:
        os.environ["JOBOMATIC_VAULT"] = str(DEMO)
        cases_file = DEMO_QUERIES
        labels_file = DEMO_PRODUCTION
        scratch = tempfile.TemporaryDirectory()
        index_path = Path(scratch.name) / "evidence.sqlite"
    else:
        cases_file = REAL_QUERIES
        index_path = None
        labels_file = None

    from jobomatic import bootstrap, paths
    from jobomatic.retrieval import service
    from jobomatic.retrieval.adapters.sqlite_index import SqliteIndex

    labels_file = labels_file or paths.retrieval_labels_path()
    labels = json.loads(labels_file.read_text(encoding="utf-8")) if labels_file.is_file() else None
    if args.show_labels:
        if labels is None:
            print(f"No labels at {labels_file}", file=sys.stderr)
            return 1
        show_labels(bootstrap.retrieval_chunks(), labels)
        return 0
    cases = json.loads(cases_file.read_text(encoding="utf-8"))["queries"]
    embedder = bootstrap.retrieval_embedder()
    if args.record:
        from tests.retrieval_recorded import RecordingEmbedder

        embedder = RecordingEmbedder(embedder)
    store = SqliteIndex(index_path) if index_path else bootstrap.retrieval_index()
    chunks = bootstrap.retrieval_chunks()
    report = service.build_index(chunks, embedder, store)
    print(f"{report.total} chunks, {len(cases)} labelled queries, k={args.k}\n")
    if args.record:
        queries = [case["query"] for case in cases]
        if labels:
            queries += [case["query"] for case in labels["queries"]] + labels["expect_nothing"]
        for query in queries:  # the queries too, before any scoring
            embedder.embed([query], query=True)
        embedder.save(RECORDED)  # type: ignore[attr-defined]
        print(f"Recorded vectors written to {RECORDED.relative_to(ROOT)}\n")

    results = evaluate(store, embedder, cases, args.k)
    print(f"| Method | Recall@1 | Recall@{args.k} |")
    print("| --- | --- | --- |")
    for name, (r1, rk) in results.items():
        print(f"| {name} | {r1}/{len(cases)} | {rk}/{len(cases)} |")

    print("\nHybrid cutoff sweep (queries answered; share of returned items that are correct)")
    print(f"| Cutoff | Queries answered | Precision of returned items | Recall@{args.k} |")
    print("| --- | --- | --- | --- |")
    for cutoff in (0.50, 0.55, 0.60, 0.65, 0.70):
        answered = returned = right = rk = 0
        for case in cases:
            hits = service.search(
                store, case["query"], embedder, k=args.k, min_score=cutoff, kinds=LEARNING_KINDS
            )
            answered += bool(hits)
            returned += len(hits)
            ok = [correct(h.chunk.title, case["expected"]) for h in hits]
            right += sum(ok)
            rk += any(ok)
        precision = f"{right}/{returned}" if returned else "n/a"
        print(f"| {cutoff:.2f} | {answered}/{len(cases)} | {precision} | {rk}/{len(cases)} |")
    if labels is None:
        print(f"\nProduction use not scored: no labels at {labels_file}")
    else:
        saved = None if args.demo else paths.retrieval_baseline_path()
        baseline = None
        if saved is not None and saved.is_file():
            baseline = json.loads(saved.read_text(encoding="utf-8"))
        now = print_production(store, embedder, labels, args.details, baseline)
        if args.save_baseline:
            saved.write_text(json.dumps(now, indent=2) + "\n", encoding="utf-8")
            print(f"\nBaseline saved to {saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
