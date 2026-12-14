"""Recompute recall at five from frozen BM25 candidates, with and without metadata."""

import json
import sys
from pathlib import Path


SHORTLISTS = Path(__file__).with_suffix(".jsonl")
VARIANTS = ("original", "revised")


def read_shortlists(fragment_ids, competencies):
    results = {}
    with SHORTLISTS.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            fid, rankings = row["fragment_id"], row["rankings"]
            if fid in results or set(rankings) != set(VARIANTS):
                raise ValueError(f"Duplicate passage or unexpected ranking condition: {fid}")
            for ids in rankings.values():
                if len(ids) != 5 or len(set(ids)) != 5 or not set(ids) <= competencies:
                    raise ValueError(f"Invalid passage-only candidates for {fid}")
            results[fid] = rankings
    if set(results) != set(fragment_ids):
        raise ValueError("Passage-only IDs differ from the university ledger.")
    return results


def compare(passages, parents):
    full = {row["fragment_id"]: row["rankings"] for row in passages}
    text = read_shortlists(full, set(parents))
    gold = {(row["fragment_id"], c) for row in passages for c in row["gold"]}
    if len(full) != 432 or len(gold) != 352:
        raise ValueError("Expected 432 university passages and 352 reference links.")

    print("\nBM25 recall@5 | original and revised ranking")
    for label, queries, expected in (
        ("With metadata", full, (205, 315, 112, 2)),
        ("Passage only", text, (208, 312, 107, 3)),
    ):
        original, revised = (
            {(fid, c) for fid, c in gold if c in queries[fid][variant][:5]}
            for variant in VARIANTS
        )
        a, b = len(original), len(revised)
        added, displaced = len(revised - original), len(original - revised)
        if (a, b, added, displaced) != expected:
            raise ValueError(f"{label}: different retrieval counts")
        n = len(gold)
        print(f"{label:13} {a}/{n} ({a/n:.1%}) to {b}/{n} ({b/n:.1%}), "
              f"{added} added, {displaced} displaced")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from university.experiments import load_data

    compare(*load_data())
