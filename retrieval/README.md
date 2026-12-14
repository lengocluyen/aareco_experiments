# Check the BM25 rankings

## Recall with and without metadata

From the repository root, run `python retrieval/passage_only.py` with Python 3.11 or later. This offline comparison uses the [university rankings](../university/passages.jsonl) and the [passage-only shortlists](passage_only.jsonl). It needs no course text, API key or third-party packages.

Recall at five counts the reference passage–competency pairs among the first five candidates for each passage. The denominator is 352 reference links across 432 passages.

| Query | Original BM25 | Revised BM25 | Links added | Links displaced |
|---|---:|---:|---:|---:|
| Passage, section title and course ID | 205 (58.2%) | 315 (89.5%) | 112 | 2 |
| Passage only | 208 (59.1%) | 312 (88.6%) | 107 | 3 |

Each row compares revised BM25 with original BM25 for the same query fields. Revised BM25 filters stop words in queries and competency profiles and adds French and English aliases to the profiles. All LLMs received shortlists built with metadata. The passage-only comparison measures retrieval alone.

## Optional rebuild from course text

The original university corpus ZIP is excluded from this review copy. If you have it, supply its path below. The script verifies its SHA-256 digest and reads the 26 course files directly from the ZIP.

```sh
python -m pip install rank-bm25==0.2.2 numpy python-dotenv
python retrieval/rebuild.py --corpus /path/to/corpus.zip
```

The [bundled implementation](../aareco/scaling_checks.py) ranks the same [22 competency profiles](../aareco/data/processed/competencies_catalogue.jsonl) without using reference labels. It checks all four ordered top-ten rankings with metadata (original, stop-word filtering, aliases and both changes), then clears section titles and course identifiers and checks the original and revised top five. The original run used NumPy 2.5.3.

If `passage_only.jsonl` is missing, add `--write-passage-only` to the rebuild command to create it. The file contains only passage IDs and ordered competency IDs. The flag never overwrites an existing file.
