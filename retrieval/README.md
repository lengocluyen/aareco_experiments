# Check the BM25 rankings

Run `python experiments.py` from the repository root to score the archived rankings. To recompute them from course text, the optional check below also requires the original university corpus ZIP. The archive is excluded from this review copy. The script verifies its SHA-256 digest and reads the 26 course files directly from the ZIP.

With Python 3.11 or later, substitute the path to your local archive.

```sh
python -m pip install rank-bm25==0.2.2 numpy python-dotenv
python retrieval/rebuild.py --corpus /path/to/corpus.zip
```

The [bundled implementation](../aareco/scaling_checks.py) uses the [22 competency profiles](../aareco/data/processed/competencies_catalogue.jsonl), passage text, section titles and course identifiers. The four conditions use the original ranking, stop-word filtering, French and English aliases, or both changes. Filtering applies to both queries and profiles.

The check compares 432 ordered lists of ten candidates per condition against the [archived rankings](../university/passages.jsonl). Each selector received the first five candidates. The check runs locally without model calls or reference labels for ranking. The original run used NumPy 2.5.3.
