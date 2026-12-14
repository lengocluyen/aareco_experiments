# University corpus

From the repository root, run `python university/experiments.py` with Python 3.11 or later. This standard-library replay prints recall at each rank, passage scores and resource-level comparisons. It raises an error if they differ from the study's archived results. It starts from recorded rankings and decisions, so it requires no model weights, API keys or network connection.

## Inputs

- [passages.jsonl](passages.jsonl) contains one row per passage. Each row has a course-qualified `fragment_id`, a `course_id`, a course-local `resource_id`, direct reference IDs in `gold`, ranked IDs in `rankings` and delivered IDs in `predictions`. Group resources by **both course and resource ID**. The 432 passages span 430 resources in 26 courses. The 85 passages with empty reference sets remain in the precision denominator whenever a method returns a link.
- [parents.json](parents.json) maps the 17 child IDs to their five top-level objectives. A null value denotes a root.
- [expected.json](expected.json) records the archived reference values for verification. The coverage arrays give correct retrieval counts for ranks 1–10. Each passage array gives the true-positive count and three prediction totals in policy order. Each resource row records direct F1, expanded F1, lost pairs supported by the expanded reference and lost pairs absent from it.

The course references and hierarchy come from the [pinned university corpus](https://github.com/lengocluyen/competency-tagging/tree/ac08c5ab1b3ffcd00c7a445c24d1b2eace568023). The extraction checked the 26 reference file hashes against the study manifest and repaired trailing commas in 16 AI14 records. Only identifiers and outcome status are included here. The original course text, responses and quoted evidence are outside this replay.

## Reading the results

**BM25 retrieval.** Each ranking retains ten BM25 candidates. `stop_only` and `alias_only` isolate the two changes. `revised` combines them. Recall at each rank is computed over 352 passage–competency reference pairs. The original and revised top five cover 205 and 315 pairs, respectively.

**Table 2.** All selection methods use the first five candidates. The `first_child` baseline abstains if none is a child. The `qwen_count` control takes as many top-ranked labels as Qwen selected on each passage. The `qwen_children` and `ember_children` controls match only the number of child selections, taking children in rank order. These comparisons condition on each model's count.

The original and revised selections use Qwen3.5-4B and Muse Ember 1.1. Gemma 4 31B and Nemotron 3.5 Super VL use revised retrieval. A model's empty list contributes zero delivered links. The optional `validation_failed` field identifies runs that exhausted validation attempts: 23 original and 19 revised Qwen outcomes, 3 Gemma and 16 Nemotron. The other empty predictions are abstentions.

**Resource availability.** For passage scores, apply each policy separately to each passage. For resource scores, first pool direct links by resource. Retain all links, remove a parent paired with its own child, or remove all parents. Expand the resulting assignments and the reference sets with their ancestors. A lost pair is a resource and objective present before editing but absent after editing. A resource disappears completely if it loses every listing.

With revised Muse Ember predictions, removing every parent loses 53 pairs across 52 resources. Of those resources, 32 disappear from all lists. The paper's 29 of 45 concerns the subset endorsed by instructors. The scoring data have no instructor ratings.

**Worked example.** For `AI09:F004` (*Graph Basics*), the revised ranking places `GI_C5` (Mathematical modeling) second and `GI_C5_3` (Combinatorics and optimization) fifth. Muse Ember selects only the parent. The sole reference is the child. Removing that parent eliminates the resource's only listing.
