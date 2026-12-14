"""Check BM25 rankings with and without metadata against a local university archive."""

import argparse
import hashlib
import json
import sys
import zipfile
from importlib.metadata import version
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATION = ROOT / "aareco"
CATALOGUE = IMPLEMENTATION / "data" / "processed" / "competencies_catalogue.jsonl"
LEDGER = ROOT / "university" / "passages.jsonl"
CORPUS_HASH = "d89c87de73f75106c7cea7fd01f9421a8345990ca0209e459921119cb6d1bb03"


def verify_archive(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: expected SHA-256 {expected}, found {actual}")


def read_queries(archive, loader):
    fragments = sorted(
        member for member in archive.namelist()
        if ("/" + member).rpartition("/")[0].endswith("/data/resources_fragments")
        and member.endswith("_fragments.jsonl")
    )
    if len(fragments) != 26:
        raise ValueError("Expected 26 course fragment files in the university archive.")
    queries = []
    for member in fragments:
        path = zipfile.Path(archive, member)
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


def rankings(native, catalogue, queries, condition):
    profiles = native.framework_from_catalogue(
        catalogue, include_aliases=condition in ("alias_only", "revised")
    )
    if condition in ("stop_only", "revised"):
        profiles, queries = native.apply_stopwords(profiles, queries, native.DIAGNOSTIC_STOPWORDS)
    ranker = native.BM25CompetencyRetriever(profiles)
    for query in queries:
        candidates = ranker.retrieve(query, top_k=10)["candidates"]
        yield query["fragment_id"], [candidate["idnumber"] for candidate in candidates]


def main():
    sys.path.insert(0, str(ROOT))
    from retrieval.passage_only import SHORTLISTS, VARIANTS, read_shortlists

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True, help="University corpus ZIP")
    parser.add_argument("--write-passage-only", action="store_true",
                        help="Create the missing passage-only ledger instead of checking it.")
    args = parser.parse_args()
    verify_archive(args.corpus, CORPUS_HASH)
    if version("rank-bm25") != "0.2.2":
        raise ValueError("Install rank-bm25==0.2.2 to reproduce the archived rankings.")

    sys.path[:0] = [str(IMPLEMENTATION), str(IMPLEMENTATION / "src")]
    import scaling_checks as native

    catalogue = native.load_jsonl(CATALOGUE)
    with zipfile.ZipFile(args.corpus) as corpus:
        queries = read_queries(corpus, native.load_jsonl_lenient)

    with LEDGER.open(encoding="utf-8") as stream:
        expected = {row["fragment_id"]: row["rankings"] for row in map(json.loads, stream)}
    if len(queries) != 432 or len(expected) != 432 or len(catalogue) != 22:
        raise ValueError("Expected 432 passages and 22 competency profiles.")
    if {query["fragment_id"] for query in queries} != set(expected):
        raise ValueError("Passage IDs differ from the replication ledger.")

    for condition in ("original", "stop_only", "alias_only", "revised"):
        for fid, actual in rankings(native, catalogue, queries, condition):
            if actual != expected[fid][condition]:
                raise ValueError(f"{condition} {fid}: different top ten, found {actual}")
        print(f"{condition}: verified all {len(queries)} ordered top-ten lists")

    text_only = [dict(q, title="", course_fullname="") for q in queries]
    rebuilt = {fid: {} for fid in expected}
    for condition in VARIANTS:
        for fid, ordered in rankings(native, catalogue, text_only, condition):
            rebuilt[fid][condition] = ordered[:5]
    if args.write_passage_only:
        with SHORTLISTS.open("x", encoding="utf-8", newline="\n") as out:
            for fid in sorted(rebuilt):
                row = {"fragment_id": fid, "rankings": rebuilt[fid]}
                print(json.dumps(row, separators=(",", ":")), file=out)

    saved = read_shortlists(expected, {c["competency_id"] for c in catalogue})
    for fid, pair in rebuilt.items():
        if pair != saved[fid]:
            raise ValueError(f"Different passage-only shortlist for {fid}")
    print(f"Passage only: verified both ordered top-five lists for all {len(rebuilt)} passages")


if __name__ == "__main__":
    main()
