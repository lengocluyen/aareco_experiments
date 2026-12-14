# Rebuild the BM25 rankings

This optional check reconstructs the inputs to Figure 3 from two public snapshots. Download the [Moodle pilot ZIP](https://codeload.github.com/WailOuaret/moodle-competency-alignment-mvp/zip/a215426597790441aeb40490ee356550b347ed7f) and [university corpus ZIP](https://codeload.github.com/lengocluyen/competency-tagging/zip/ac08c5ab1b3ffcd00c7a445c24d1b2eace568023). Keep the original ZIPs outside the repository. The script verifies both SHA-256 digests before importing the pilot's retrieval code.

Use Python 3.11 or later. From the repository root, substitute the local paths to the archives.

```sh
python -m pip install rank-bm25==0.2.2 numpy python-dotenv
python retrieval/rebuild.py --pilot /path/to/pilot.zip --corpus /path/to/corpus.zip
```

The corpus supplies the passage text, section title and course identifier. The pilot supplies 22 profiles, the tokenizer and the bilingual stop-word list. The alias condition adds the catalogue's `aliases_fr` and `aliases_en` fields to each profile. Filtering removes stop words from profiles and queries. The revised condition combines both changes.

Each condition must reproduce all 432 ordered top-ten lists in [the university ledger](../university/passages.jsonl). The first five candidates were offered to the selectors. The check runs locally, reads no reference labels for ranking and makes no model calls. The original run used NumPy 2.5.3.
