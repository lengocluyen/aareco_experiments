"""Rebuild Figure 3's four BM25 rankings using the pinned upstream archives."""

import argparse
import hashlib
import json
import sys
import zipfile
from importlib.metadata import version
from pathlib import Path


PILOT = "moodle-competency-alignment-mvp-a215426597790441aeb40490ee356550b347ed7f"
CORPUS = "competency-tagging-ac08c5ab1b3ffcd00c7a445c24d1b2eace568023"
PILOT_HASH = "bd036da690ed2541d4b43961acd79481b4f7449e008597b3939d1e3a59eebb78"
CORPUS_HASH = "d89c87de73f75106c7cea7fd01f9421a8345990ca0209e459921119cb6d1bb03"
LEDGER = Path(__file__).resolve().parents[1] / "university" / "passages.jsonl"


def verify_archive(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: expected SHA-256 {expected}, found {actual}")


def read_queries(archive, loader):
    directory = zipfile.Path(archive, f"{CORPUS}/data/resources_fragments/")
    queries = []
    for path in sorted(directory.iterdir(), key=lambda item: item.name):
        if not path.name.endswith("_fragments.jsonl"):
            continue
        rows, _ = loader(path)
        for row in rows:
            course = row.get("uv_id") or path.name.split("_")[0]
            body = row.get("text") or ""
            queries.append({
                "fragment_id": f"{course}:{row['fragment_id']}",
                "course_fullname": course,
                "title": row.get("section_title") or "",
                "search_text": body,
                "text": body,
            })
    return queries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True, help="Moodle pilot ZIP")
    parser.add_argument("--corpus", type=Path, required=True, help="University corpus ZIP")
    args = parser.parse_args()
    verify_archive(args.pilot, PILOT_HASH)
    verify_archive(args.corpus, CORPUS_HASH)
    if version("rank-bm25") != "0.2.2":
        raise ValueError("Install rank-bm25==0.2.2 to reproduce the archived rankings.")

    # Import the original profile adapter, tokenizer and ranker only after checking both ZIPs.
    root = args.pilot.resolve() / PILOT
    sys.path[:0] = [str(root), str(root / "src")]
    import scaling_checks as native

    with zipfile.ZipFile(args.pilot) as pilot, zipfile.ZipFile(args.corpus) as corpus:
        records = pilot.read(f"{PILOT}/data/processed/competencies_utc.jsonl")
        catalogue = [json.loads(line) for line in records.splitlines() if line.strip()]
        queries = read_queries(corpus, native.load_jsonl_lenient)

    with LEDGER.open(encoding="utf-8") as stream:
        expected = {row["fragment_id"]: row["rankings"] for row in map(json.loads, stream)}
    if len(queries) != 432 or len(expected) != 432 or len(catalogue) != 22:
        raise ValueError("Expected 432 passages and 22 competency profiles.")
    if {query["fragment_id"] for query in queries} != set(expected):
        raise ValueError("Passage IDs differ from the replication ledger.")

    for condition in ("original", "stop_only", "alias_only", "revised"):
        aliases = condition in ("alias_only", "revised")
        profiles = native.framework_from_utc(catalogue, include_aliases=aliases)
        inputs = queries
        if condition in ("stop_only", "revised"):
            profiles, inputs = native.apply_stopwords(profiles, queries, native.DIAGNOSTIC_STOPWORDS)
        ranker = native.BM25CompetencyRetriever(profiles)
        for query in inputs:
            fid = query["fragment_id"]
            candidates = ranker.retrieve(query, top_k=10)["candidates"]
            actual = [candidate["idnumber"] for candidate in candidates]
            if actual != expected[fid][condition]:
                raise ValueError(f"{condition} {fid}: different top ten, found {actual}")
        print(f"{condition}: verified all {len(inputs)} ordered top-ten lists")


if __name__ == "__main__":
    main()
