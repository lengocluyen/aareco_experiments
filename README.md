# AARECO · Competency tagging and resource availability

**[AARECO implementation by Wail Ouaret](https://github.com/WailOuaret/moodle-competency-alignment-mvp)** · [Setup and demo guide](https://github.com/WailOuaret/moodle-competency-alignment-mvp/blob/main/GUIDE.md) · [Reproduce the results](#reproduce-the-results)

AARECO proposes competency links for Moodle resources and shows teachers the passages supporting each proposal. Wail Ouaret's repository contains the alignment code and review interface.

This repository contains the [evaluation data and scripts](#study-data-and-methods) for *Which Competencies Does a Learning Resource Address? Combining Retrieval and Large Language Models to Tag Course Content*. We examine how competency selection affects which resources teachers can find under each learning objective.

In *Graph Basics*, the selector proposed **Mathematical modeling**. The reference identifies its child, **Combinatorics and optimization**. Both assignments make the resource visible under the broader objective. Deleting the sole proposed link removes a false positive in direct scoring and leaves the resource off the list.

## Reproduce the results

Use Python 3.11 or later. Run the following command at the repository root. The default analysis runs offline with the Python standard library and archived model decisions.

```sh
python reproduce.py
```

The script prints the scores and confidence intervals, checks them against the paper's results and exits with an error on a discrepancy. A successful run ends with `All offline checks passed.` You can also [rerun the BM25 rankings](retrieval/README.md) from the two pinned source archives.

## Main findings

Across 432 passages from 26 university courses, the revised BM25 ranking retrieved 315 of 352 reference links among the top five candidates, up from 205. Muse Ember selected 87 of the 112 newly retrieved reference links.

| Muse Ember 1.1 with revised BM25 | Direct precision | Recall | Direct F1 | Lost resource–objective pairs |
|---|---:|---:|---:|---:|
| Retain all links | 0.469 | 0.741 | 0.575 | 0 |
| Remove a parent paired with its child | 0.508 | 0.741 | 0.603 | 0 |
| Remove all parents | 0.566 | 0.741 | 0.642 | 53 |

Direct scores use passage–competency pairs. Lookup uses resource–objective pairs after pooling passages and adding ancestors. All direct university reference labels are children, so removing parents raises precision without recovering a missed child.

At least two of three instructors said they would use the resource for the objective in 45 of the 53 lost pairs. **29 of those 45 distinct resources disappeared from every reconstructed competency list.** Instructors saw suggested ratings. The study measured intended use and list membership. It did not observe teachers searching for the resources in Moodle.

## Study data and methods

| Paper | Evidence and code |
|---|---|
| Figures 1–2 | [Graph Basics record](university/README.md) and [alignment workflow](https://github.com/WailOuaret/moodle-competency-alignment-mvp#overview) |
| Table 2 and Figures 3–4 | [University data and scoring](university/README.md) with full top-ten rankings, reference IDs and validated predictions |
| Sections 5.1–5.2 | [Paired course bootstrap](university/bootstrap.py) using 10,000 resamples of 26 courses, seed 2027 |
| Section 5.2 | [Instructor evaluation](instructors/README.md) with aggregate counts and replacement choices |
| Table 3 and Section 5.3 | [Moodle pilot](pilot/README.md) with 35 passages in two synthetic courses and the quoted fields for 78 quiz proposals |

The course materials informed retrieval development. Within 24 of 26 courses the labeled passages shared a reference set. The comparisons describe this corpus. The university replay pools counts for each bootstrap draw and uses identical draws across methods. Matching the number of children per passage evaluates which children each method selects, conditional on the model's count.

### Recorded model runs

| Selector | Recorded version or route | University rankings | Moodle |
|---|---|---|---|
| Muse Ember 1.1 | `meta/muse-ember-1.1:free` on Meta | Original and revised | Yes |
| Qwen3.5-4B | Q4_K_M via llama.cpp b13081 | Original and revised | Yes |
| Gemma 4 31B IT | `google/gemma-4-31b-it` on Chutes FP4 | Revised | Yes |
| Nemotron 3.5 Super VL | `nvidia/nemotron-3.5-super-vl:free` on NVIDIA | Revised | Yes |
| Gemini 3.5 Flash | `gemini-3.5-flash` | — | Yes |
| Mistral | Ollama `mistral:latest`, exact checkpoint unavailable | — | Yes |

The model receives the five highest-ranked candidates and may abstain or propose up to three links. The original validator checks the candidate IDs and verbatim quotations. This package scores the recorded outputs. It makes no new model requests.

The [university corpus](https://github.com/lengocluyen/competency-tagging/tree/ac08c5ab1b3ffcd00c7a445c24d1b2eace568023) supplies the course passages and reference labels. For reproducibility, we used [this version of Wail Ouaret's implementation](https://github.com/WailOuaret/moodle-competency-alignment-mvp/tree/a215426597790441aeb40490ee356550b347ed7f) for the competency profiles, prompts, validation logic and pilot data. The [earlier AIED 2026 study](https://doi.org/10.1007/978-3-032-29744-0_41) describes the underlying alignment approach.
