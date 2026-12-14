# University corpus

From the repository root, run `python university/experiments.py` with Python 3.11 or later. This standard-library replay prints recall at each rank, passage scores and resource-level comparisons. It raises an error if they differ from the study's archived results. It starts from recorded rankings and decisions, so it requires no model weights, API keys or network connection.

## Inputs

- [passages.jsonl](passages.jsonl) contains one row per passage. Each row has a course-qualified `fragment_id`, a `course_id`, a course-local `resource_id`, direct reference IDs in `gold`, ranked IDs in `rankings` and delivered IDs in `predictions`. Group resources by **both course and resource ID**. The 432 passages span 430 resources in 26 courses. The 85 passages with empty reference sets remain in the precision denominator whenever a method returns a link.
- [parents.json](parents.json) maps the 17 child IDs to their five top-level objectives. A null value denotes a root.
- [expected.json](expected.json) records retrieval counts for ranks 1–10 and lexical baseline counts. Each baseline array gives the true-positive count and prediction totals for retaining all links, removing paired parents and removing all parents, in that order.

The course references and hierarchy come from the original university corpus. The extraction checked the 26 reference file hashes against the study manifest and repaired trailing commas in 16 AI14 records. Only identifiers and outcome status are included here. The original course text, responses and quoted evidence are outside this replay.

## Result tables

Run `python experiments.py` from the repository root to verify the five tables, including the paired intervals. The replay scores all 432 passages in each of the eight runs.

| File | Contents |
|---|---|
| [Table 2](table2.csv) | All 16 passage-level comparisons in manuscript order, with paired 95% confidence intervals for the differences |
| [Passage scores](passage_metrics.csv) | Direct micro-precision, recall, F1, selection rates and validation outcomes |
| [Resource scores](resource_metrics.csv) | Direct and ancestor-expanded scores, lost pairs and resources absent from all lists |
| [Original vs revised BM25](original_vs_revised.csv) | Change in passage F1, paired 95% intervals and sources of changes in true positives |
| [Matched child selections](matched_children.csv) | Each model compared with BM25 selecting the same number of children per passage |

`retain` keeps all links, `drop_paired` removes a parent assigned alongside its own child and `drop_all` removes every parent.

## Reproduce Table 2

Run `python -m university.bootstrap` from the repository root to recompute the 16 rows and check them against [table2.csv](table2.csv). To generate the same CSV directly from [passages.jsonl](passages.jsonl) and [parents.json](parents.json) without reading the saved scores, choose a new output filename.

```sh
python -m university.bootstrap --output table2_recomputed.csv
```

| Panel | Rows | Baseline | Method |
|---|---:|---|---|
| (a) Ranking | 8 | Original BM25 | Revised BM25 with the same selection rule, retaining all links |
| (b) First child | 4 | Highest-ranked child on the revised shortlist | All links selected by the LLM on that shortlist |
| (c) Matched child counts | 4 | First *n* children in revised BM25 order | The *n* children selected by the LLM on the same passage |

In (c), *n* varies by model and passage. If the model selects no child, both sides return an empty set. All passages contribute to the pooled counts.

Each row reports direct micro-F1 for the baseline and the method. We compute `delta_f1` as method minus baseline before rounding to three decimals. The interval bounds `lower_95` and `upper_95` apply to this difference.

The [bootstrap script](bootstrap.py) sorts the 26 course IDs and uses Python's `Random(2027)` to draw 26 courses with replacement 10,000 times. All methods use the same draw. Each occurrence of a course contributes all of its passages. For each method we divide twice the pooled true positives by the sum of predicted and reference link counts. The interval uses the 2.5th and 97.5th percentiles of the paired differences, with linear interpolation at `(N - 1) * p`.

## Reading the results

**BM25 retrieval.** Each ranking retains ten BM25 candidates. `stop_only` and `alias_only` isolate the two changes. `revised` combines them. The original and revised top five cover 205 and 315 of 352 reference pairs. The revised ranking adds 112 reference pairs and displaces two. Gemma selected 98 of these newly available pairs, Muse Ember 87, Nemotron 81 and Qwen 41. The [passage-only experiment](../retrieval/README.md) separately tests the effect of excluding section titles and course IDs from queries.

**Competency selection.** All selectors see the same five candidates for a given passage and ranking. The `first_child` baseline abstains if none is a child. The `qwen_count` control takes as many top-ranked labels as Qwen selected. Each `*_children` control takes the first children in rank order, matching the corresponding model's child count on that passage.

**Model outcomes.** All four selectors used both rankings. Gemma and Nemotron used the same recorded provider routes and prompt template across rankings, with temperature 0, seed 42, JSON responses, reasoning disabled and a 2,048-token output limit. Each passage contributes one final outcome per run. The optional `validation_failed` list identifies runs that exhausted their validation attempts. Other empty predictions are abstentions. Both yield zero links. The response counts in the passage table precede parent removal.

**Resource availability.** Passage scores apply each policy separately to each passage. Resource scores first pool direct links by resource. We expand both the retained assignments and the references with their ancestors. A lost pair is a resource and objective present before editing but absent afterward. The column `in_expanded_reference` counts lost pairs supported by the expanded reference. The column `off_every_list` counts distinct resources that lose every listing.

With revised Muse Ember predictions, removing every parent loses 53 pairs across 52 resources. Of those resources, 32 disappear from all lists. The paper's 29 of 45 concerns the subset endorsed by instructors. The scoring data have no instructor ratings.

**Worked example.** For `AI09:F004` (*Graph Basics*), the revised ranking places `GI_C5` (Mathematical modeling) second and `GI_C5_3` (Combinatorics and optimization) fifth. Muse Ember selects only the parent. The sole reference is the child. Removing that parent eliminates the resource's only listing.
