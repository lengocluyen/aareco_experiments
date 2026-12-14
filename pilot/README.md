# Moodle pilot

Run `python pilot/experiments.py` from the repository root with Python 3.11 or later. It uses the standard library, reads [pilot.json](pilot.json) and prints the Moodle results from Sections 5.1–5.3. A mismatch with the checked results raises an error.

## What the records contain

The two synthetic courses cover software engineering (`SW`) and data and intelligent systems (`DATA`). The 35 passages come from eight pages (`P`) and twelve quiz items (`Q`). The pilot uses 13 competencies. The `parents` object maps each child to its immediate parent.

Each passage records its reference labels, five BM25 candidates in rank order and the validated proposals of six models. Within each model, a proposed competency maps to the set of fields its quotations cover. Pages use an empty field list because Table 3 concerns quiz items only. An empty proposal object means that the model delivered no links.

## How to read the output

- **Selection.** On each passage, the matched BM25 comparison takes as many children in rank order as the model selected. The script then pools correct links across passages.
- **Lookup.** The script groups predictions by resource, removes all direct parent links and counts lost associations also present in the ancestor-expanded reference.
- **Table 3.** A proposal counts once even when it cites multiple spans. Fields are the item title, question stem, keyed answer (`key`) and incorrect options (`distractor`). Mistral's proposal for the primary-key question (`Q09`) matches the reference using only incorrect options.
- **Quotation ratings.** The script sums the two course totals for Gemini. These ratings concern individual quotations across both pages and quizzes. Table 3 counts proposed links across all six models.

## Provenance and scope

The references, ranked lists, course structure and original Gemini and Mistral selections come from the [pinned Moodle pilot](https://github.com/WailOuaret/moodle-competency-alignment-mvp/tree/a215426597790441aeb40490ee356550b347ed7f). Qwen3.5-4B, Nemotron 3.5 Super VL, Muse Ember 1.1 and Gemma 4 31B used the same archived shortlists. For each proposal, the field categories were derived by locating the quoted spans in the original quiz item and taking the union of the fields they overlapped. This package replays scoring from those categories and model selections. It omits question text, answer keys and raw responses.

One researcher reviewed the AI-assisted reference labels and rated the Gemini quotations. The keyed answer appeared first in every quiz item, so answer position and correctness cannot be separated in this pilot.
