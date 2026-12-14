"""Recompute the university results from frozen rankings and selected IDs."""

import json
from collections import defaultdict
from math import isclose
from pathlib import Path


HERE = Path(__file__).resolve().parent
POLICIES = ("retain", "drop_paired", "drop_all")
MODELS = {"original": ("qwen", "ember"), "revised": ("qwen", "gemma", "nemotron", "ember")}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load_data():
    parents = json.loads((HERE / "parents.json").read_text(encoding="utf-8"))
    with (HERE / "passages.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    roots = {label for label, parent in parents.items() if parent is None}
    check(len(parents) == 22 and len(roots) == 5, "Unexpected framework size")
    check(set(parents.values()) == roots | {None}, "Expected a two-level hierarchy")
    check(len(rows) == len({row["fragment_id"] for row in rows}) == 432, "Passage IDs")
    check(len({row["course_id"] for row in rows}) == 26, "Course count")
    check(sum(not row["gold"] for row in rows) == 85, "Unlabeled passage count")
    check(sum(len(row["gold"]) for row in rows) == 352, "Reference link count")
    reference_sets = defaultdict(set)
    for row in rows:
        passage = row["fragment_id"]
        gold = set(row["gold"])
        check(gold <= parents.keys() - roots and len(gold) == len(row["gold"]), passage)
        if gold:
            reference_sets[row["course_id"]].add(frozenset(gold))
        for ranking in row["rankings"].values():
            check(len(ranking) == len(set(ranking)) == 10 and set(ranking) <= parents.keys(), passage)
        for condition, models in MODELS.items():
            shortlist = set(row["rankings"][condition][:5])
            for model in models:
                run = f"{model}_{condition}"
                links = row["predictions"][run]
                check(len(set(links)) == len(links) <= 3 and set(links) <= shortlist, passage)
                if run in row.get("validation_failed", []):
                    check(not links, f"Failed validation delivered links for {passage}")
    check(sum(len(sets) == 1 for sets in reference_sets.values()) == 24, "Course label patterns")
    return rows, parents


def selectors(row, condition, parents):
    """Make each lexical comparison on the same passage and five candidates."""
    shortlist = row["rankings"][condition][:5]
    children = [label for label in shortlist if parents[label] is not None]
    chosen = {
        "first": set(shortlist[:1]),
        "first_three": set(shortlist[:3]),
        "first_child": set(children[:1]),
    }
    for model in MODELS[condition]:
        labels = set(row["predictions"][f"{model}_{condition}"])
        if model == "qwen":
            chosen["qwen_count"] = set(shortlist[:len(labels)])
        if model in ("qwen", "ember"):
            count = sum(parents[label] is not None for label in labels)
            chosen[f"{model}_children"] = set(children[:count])
        chosen[model] = labels
    return chosen


def apply_policy(ids, policy, parents):
    labels = set(ids)
    if policy == "retain":
        return labels
    if policy == "drop_paired":
        return labels - {parents[label] for label in labels}
    if policy == "drop_all":
        return {label for label in labels if parents[label] is not None}
    raise ValueError(f"Unknown policy: {policy}")


def expand(labels, parents):
    # All children in the university framework have one top-level parent.
    return labels | {parents[label] for label in labels if parents[label] is not None}


def coverage(rows, expected):
    print("BM25 retrieval | Reference links retrieved at ranks 1 through 10 (out of 352)")
    for condition in ("original", "stop_only", "alias_only", "revised"):
        counts = [
            sum(len(set(row["gold"]).intersection(row["rankings"][condition][:k])) for row in rows)
            for k in range(1, 11)
        ]
        check(counts == expected[condition], f"Rank coverage: {condition}")
        print(f"{condition:12}", *counts, f"  recall@5 = {counts[4] / 352:.1%}")


def compare_recovery(rows, parents):
    """Track single reference links, including both labels of multi-label passages."""
    offered = {condition: set() for condition in MODELS}
    recovered = {condition: set() for condition in MODELS}
    missed = no_child = 0
    for row in rows:
        for condition in MODELS:
            shortlist = row["rankings"][condition][:5]
            selected = row["predictions"][f"ember_{condition}"]
            for label in row["gold"]:
                link = (row["fragment_id"], label)
                if label in shortlist:
                    offered[condition].add(link)
                if label in selected:
                    recovered[condition].add(link)
        revised = selectors(row, "revised", parents)
        only_first_child = (revised["first_child"] - revised["qwen"]).intersection(row["gold"])
        missed += len(only_first_child)
        if not apply_policy(revised["qwen"], "drop_all", parents):
            no_child += len(only_first_child)

    added = offered["revised"] - offered["original"]
    displaced = offered["original"] - offered["revised"]
    gain = len(recovered["revised"]) - len(recovered["original"])
    new_matches = len(added & recovered["revised"])
    check((len(added), len(displaced), gain, new_matches) == (112, 2, 89, 87), "Retrieval changes")
    check((missed, no_child) == (112, 103), "First-child comparison with Qwen")
    print(f"Revised top five: {len(added)} links added, {len(displaced)} displaced.")
    print(f"Muse Ember: {new_matches} newly offered matches, {gain} net additional matches.")
    print(f"First-child hits missed by Qwen: {missed}, including {no_child} with no child selected.")


def passage_scores(rows, parents, expected):
    print("\nTable 2 | TP, recall, then precision/F1 for retain, drop paired and drop all")
    print(f"{'Ranking':10} {'Selector':16} {'TP':>3}     R      P    F1      P    F1      P    F1")
    references = sum(len(row["gold"]) for row in rows)
    for condition in MODELS:
        outputs = [selectors(row, condition, parents) for row in rows]
        check(outputs[0].keys() == expected[condition].keys(), f"Missing selector: {condition}")
        for name in outputs[0]:
            expected_tp, *expected_totals = expected[condition][name]
            rates = []
            for policy, total in zip(POLICIES, expected_totals, strict=True):
                proposed = tp = 0
                for row, output in zip(rows, outputs):
                    selected = apply_policy(output[name], policy, parents)
                    proposed += len(selected)
                    tp += len(selected.intersection(row["gold"]))
                check((tp, proposed) == (expected_tp, total), f"{condition}/{name}/{policy}")
                precision = tp / proposed if proposed else 0
                rates.append(f"{precision:.3f} {2 * tp / (proposed + references):.3f}")
            print(f"{condition:10} {name:16} {tp:3} {tp / references:.3f}  " + "  ".join(rates))


def resource_pairs(assignments, policy, parents):
    direct, expanded = set(), set()
    for resource, labels in assignments.items():
        retained = apply_policy(labels, policy, parents)
        direct.update((resource, label) for label in retained)
        expanded.update((resource, label) for label in expand(retained, parents))
    return direct, expanded


def f1(predicted, reference):
    return 2 * len(predicted & reference) / (len(predicted) + len(reference))


def resource_scores(rows, parents, expected):
    print("\nResource availability | Resource-level F1 and lost resource-objective pairs")
    print(f"{'Run':18} {'Policy':12} Direct Expanded  Supported Other  Resources off all lists")
    gold = defaultdict(set)
    runs = {run: defaultdict(set) for run in rows[0]["predictions"]}
    for row in rows:
        key = (row["course_id"], row["resource_id"])
        gold[key].update(row["gold"])
        for run in runs:
            runs[run][key].update(row["predictions"][run])
    check(len(gold) == 430 and runs.keys() == expected.keys(), "Resource or run count")
    reference, reference_lists = resource_pairs(gold, "retain", parents)
    for run, predictions in runs.items():
        _, before = resource_pairs(predictions, "retain", parents)
        for policy, target in zip(POLICIES, expected[run], strict=True):
            direct, after = resource_pairs(predictions, policy, parents)
            lost = before - after
            supported = len(lost & reference_lists)
            other = len(lost) - supported
            absent = {resource for resource, _ in before} - {resource for resource, _ in after}
            score = f1(direct, reference)
            expanded = f1(after, reference_lists)
            check(isclose(score, target[0]) and isclose(expanded, target[1]), f"F1: {run}/{policy}")
            check([supported, other] == target[2:], f"Lookup losses: {run}/{policy}")
            if run == "ember_revised" and policy == "drop_all":
                affected = {resource for resource, _ in lost}
                check((len(affected), len(absent)) == (52, 32), "Distinct resource losses")
            print(f"{run:18} {policy:12} {score:6.3f} {expanded:8.3f} {supported:10} {other:5} {len(absent):9}")


def main():
    rows, parents = load_data()
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    coverage(rows, expected["coverage"])
    compare_recovery(rows, parents)
    passage_scores(rows, parents, expected["passages"])
    resource_scores(rows, parents, expected["resources"])
    print("\nUniversity results agree with the archived scores.")


if __name__ == "__main__":
    main()
