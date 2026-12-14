# AARECO · Competency tagging and resource availability

**[AARECO implementation](aareco/)** · [Setup and demo guide](aareco/GUIDE.md) · [Reproduce the results](#reproduce-the-results)

AARECO proposes competency links for Moodle resources and shows teachers the passages supporting each proposal. The implementation includes the alignment code and the teacher review interface.

This repository contains the [evaluation data and scripts](#study-data-and-methods) for *Which Competencies Does a Learning Resource Address? Combining Retrieval and Large Language Models to Tag Course Content*. We examine how competency selection affects which resources teachers can find under each learning objective.

In *Graph Basics*, the selector proposed **Mathematical modeling**. The reference identifies its child, **Combinatorics and optimization**. Both assignments make the resource visible under the broader objective. Deleting the sole proposed link removes a false positive in direct scoring and leaves the resource off the list.

## Reproduce the results

Use Python 3.11 or later. Run the following command at the repository root. The default analysis runs offline with the Python standard library and archived model decisions.

```sh
python experiments.py
```

The script prints the scores and confidence intervals, checks them against the paper's results and exits with an error on a discrepancy. A successful run ends with `All offline checks passed.` You can also [rerun the BM25 rankings](retrieval/README.md) with the bundled implementation and a local university corpus archive.

To reproduce **Table 2** alone, run `python -m university.bootstrap`. This checks [all 16 comparisons](university/table2.csv) in manuscript order, including both micro-F1 scores, the signed difference and its paired 95% confidence interval. The [reproduction guide](university/README.md#reproduce-table-2) explains each panel and how to export the results from the passage records.

## Main findings

Across 432 passages from 26 university courses, revised BM25 retrieved 315 of 352 reference links in the top five, up from 205. With [passage text alone](retrieval/README.md), recall@5 rose from 208/352 (59.1%) to 312/352 (88.6%). The passage-only experiment evaluated retrieval. All four university selectors received candidates retrieved with section titles and course IDs.

| Selector | Original BM25 F1 | Revised BM25 F1 | Change in F1 (95% CI) | Reference-supported pairs lost, original → revised |
|---|---:|---:|---:|---:|
| Muse Ember 1.1 | 0.383 | 0.575 | +0.192 [0.135, 0.252] | 66 → 18 |
| Gemma 4 31B | 0.347 | 0.499 | +0.152 [0.103, 0.203] | 61 → 8 |
| Nemotron 3.5 Super VL | 0.383 | 0.550 | +0.167 [0.127, 0.213] | 38 → 13 |
| Qwen3.5-4B | 0.286 | 0.344 | +0.058 [−0.004, 0.118] | 71 → 43 |

F1 measures direct passage tagging **before editing**. The last column counts resource–objective pairs supported by the expanded reference that disappear **after removing every parent** in each run. The [full results](university/README.md#result-tables) cover all three editing policies.

| Muse Ember 1.1 with revised BM25 | Direct precision | Recall | Direct F1 | Lost resource–objective pairs |
|---|---:|---:|---:|---:|
| Retain all links | 0.469 | 0.741 | 0.575 | 0 |
| Remove a parent paired with its child | 0.508 | 0.741 | 0.603 | 0 |
| Remove all parents | 0.566 | 0.741 | 0.642 | 53 |

Direct scores use passage–competency pairs. Lookup uses resource–objective pairs after pooling passages and adding ancestors. All direct university reference labels are children, so removing parents raises precision without recovering a missed child.

Of the 53 lost pairs for revised Muse Ember, 18 were supported by the expanded reference. At least two of three instructors said they would use the resource for the objective in 45 of the 53 pairs. **29 of those 45 distinct resources disappeared from every reconstructed competency list.** Instructors saw suggested ratings. The study measured intended use and list membership. It did not observe teachers searching for the resources in Moodle.

## Study data and methods

| Experiment | Evidence and code |
|---|---|
| Worked example | [Graph Basics record](university/README.md) and [alignment workflow](aareco/README.md#overview) |
| Retrieval with and without metadata | [BM25 comparison](retrieval/README.md) with both sets of passage-only shortlists |
| Competency selection and resource availability | [University data and scoring](university/README.md) with full top-ten rankings, reference IDs and validated predictions |
| Table 2 and confidence intervals | [Paired course bootstrap](university/bootstrap.py) using 10,000 resamples of 26 courses, seed 2027 |
| Instructor judgments | [Instructor evaluation](instructors/README.md) with aggregate counts and replacement choices |
| Quotation analysis | [Moodle pilot](pilot/README.md) with 35 passages in two synthetic courses and the quoted fields for 78 quiz proposals |

The course materials informed retrieval development. Within 24 of 26 courses the labeled passages shared a reference set. The comparisons describe this corpus. The university replay pools counts for each bootstrap draw and uses identical draws across methods. Matching the number of children per passage evaluates which children each method selects, conditional on the model's count.

### Recorded model runs

| Selector | Recorded version or route | University rankings | Moodle |
|---|---|---|---|
| Muse Ember 1.1 | `meta/muse-ember-1.1:free` on Meta | Original and revised | Yes |
| Qwen3.5-4B | Q4_K_M via llama.cpp b13081 | Original and revised | Yes |
| Gemma 4 31B IT | `google/gemma-4-31b-it` on Chutes FP4 | Original and revised | Yes |
| Nemotron 3.5 Super VL | `nvidia/nemotron-3.5-super-vl:free` on NVIDIA | Original and revised | Yes |
| Gemini 3.5 Flash | `gemini-3.5-flash` | — | Yes |
| Mistral | Ollama `mistral:latest`, exact checkpoint unavailable | — | Yes |

The model receives the five highest-ranked candidates and may abstain or propose up to three links. The original validator checks the candidate IDs and verbatim quotations. This package scores the recorded outputs. It makes no new model requests.

### Implementation and data

The [AARECO source code](aareco/src/moodle_competency/) includes retrieval, competency selection, quotation checks and hierarchical review. The [setup guide](aareco/GUIDE.md) explains how to open the two-course Moodle demonstration. It uses stored predictions and runs without an API key.

This review copy omits author names, affiliations and external repository links. It includes the [competency catalogue](aareco/data/processed/competencies_catalogue.jsonl), [Moodle pilot](aareco/data/processed/) and the [university evaluation records](university/README.md). The original university course text is excluded. It is only needed to reconstruct the BM25 rankings from scratch.
