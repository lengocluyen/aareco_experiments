"""Recompute the university results from frozen rankings and selected IDs."""

import csv
import json
from collections import defaultdict
from itertools import product
from pathlib import Path


HERE = Path(__file__).resolve().parent
POLICIES = ("retain", "drop_paired", "drop_all")
RANKINGS = ("original", "revised")
MODELS = {
    "ember": "Muse Ember 1.1",
    "gemma": "Gemma 4 31B",
    "nemotron": "Nemotron 3.5 Super VL",
    "qwen": "Qwen3.5-4B",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def results(filename, **axes):
    """Index the published rows, rejecting missing or duplicate model conditions."""
    with (HERE / filename).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    names = {name: key for key, name in MODELS.items()}
    table = {}
    for row in rows:
        model = names[row.pop("model")]
        key = (model, *(row.pop(axis) for axis in axes))
        check(key not in table, f"Duplicate {key} in {filename}")
        table[key] = row
    check(table.keys() == set(product(MODELS, *axes.values())), f"Conditions in {filename}")
    return table


def verify(expected, key, **values):
    for field, value in values.items():
        archived = expected[key][field]
        check(round(value, 9) == float(archived), f"{key} {field}: {value} vs {archived}")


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
    runs = {f"{m}_{r}" for m in MODELS for r in RANKINGS}
    reference_sets = defaultdict(set)
    for row in rows:
        passage = row["fragment_id"]
        gold = set(row["gold"])
        check(gold <= parents.keys() - roots and len(gold) == len(row["gold"]), passage)
        if gold:
            reference_sets[row["course_id"]].add(frozenset(gold))
        for ranking in row["rankings"].values():
            check(len(ranking) == len(set(ranking)) == 10 and set(ranking) <= parents.keys(), passage)
        check(set(row["predictions"]) == runs, f"Run coverage for {passage}")
        failures = row.get("validation_failed", [])
        check(set(failures) <= runs and len(failures) == len(set(failures)), passage)
        for condition in RANKINGS:
            shortlist = set(row["rankings"][condition][:5])
            for model in MODELS:
                run = f"{model}_{condition}"
                links = row["predictions"][run]
                check(len(set(links)) == len(links) <= 3 and set(links) <= shortlist, passage)
                if run in failures:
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
    for model in MODELS:
        labels = set(row["predictions"][f"{model}_{condition}"])
        if model == "qwen":
            chosen["qwen_count"] = set(shortlist[:len(labels)])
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
    """Separate changes in candidate availability from selection among shared candidates."""
    archived = results("original_vs_revised.csv", policy=POLICIES)
    offered = {ranking: set() for ranking in RANKINGS}
    selected = defaultdict(set)
    missed = no_child = 0
    for row in rows:
        for ranking in RANKINGS:
            shortlist = row["rankings"][ranking][:5]
            for label in row["gold"]:
                link = (row["fragment_id"], label)
                if label in shortlist:
                    offered[ranking].add(link)
                for model in MODELS:
                    if label in row["predictions"][f"{model}_{ranking}"]:
                        selected[model, ranking].add(link)
        revised = selectors(row, "revised", parents)
        only_first_child = (revised["first_child"] - revised["qwen"]).intersection(row["gold"])
        missed += len(only_first_child)
        if not apply_policy(revised["qwen"], "drop_all", parents):
            no_child += len(only_first_child)

    added = offered["revised"] - offered["original"]
    displaced = offered["original"] - offered["revised"]
    shared = offered["original"] & offered["revised"]
    check((len(added), len(displaced)) == (112, 2), "Retrieval changes")
    print(f"Revised top five: {len(added)} links added, {len(displaced)} displaced.")
    for model, name in MODELS.items():
        old, new = (selected[model, ranking] for ranking in RANKINGS)
        gain = len(new) - len(old)
        matches = len(added & new)
        # All references are children, so these counts are invariant to the policy.
        for policy in POLICIES:
            verify(archived, (model, policy), net_tp_gain=gain, tp_newly_retrieved=matches,
                   tp_displaced=len(displaced & old),
                   tp_gained_on_shared_candidates=len(shared & (new - old)),
                   tp_lost_on_shared_candidates=len(shared & (old - new)))
        print(f"{name}: {matches} newly offered matches, {gain} net additional matches.")
    check((missed, no_child) == (112, 103), "First-child comparison with Qwen")
    print(f"First-child hits missed by Qwen: {missed}, including {no_child} with no child selected.")


def metrics(tp, predicted, reference):
    return dict(tp=tp, fp=predicted - tp, fn=reference - tp, predicted=predicted,
                reference=reference, precision=tp / predicted if predicted else 0,
                recall=tp / reference, f1=2 * tp / (predicted + reference))


def passage_scores(rows, parents, expected):
    archived = results("passage_metrics.csv", bm25=RANKINGS, policy=POLICIES)
    matched = results("matched_children.csv", bm25=RANKINGS)
    print("\nPassage selection | TP, recall, then precision/F1 for retain, drop paired and drop all")
    print(f"{'Ranking':10} {'Selector':18} {'TP':>3}     R      P    F1      P    F1      P    F1")
    references = sum(len(row["gold"]) for row in rows)
    for condition in RANKINGS:
        outputs = [selectors(row, condition, parents) for row in rows]
        baseline_names = outputs[0].keys() - set(MODELS) - {f"{m}_children" for m in MODELS}
        check(baseline_names == expected[condition].keys(), f"Baselines for {condition}")
        offered = sum(len(set(row["gold"]) & set(row["rankings"][condition][:5])) for row in rows)
        scores = {}
        for name in outputs[0]:
            rates, totals = [], []
            if name in MODELS:
                run = f"{name}_{condition}"
                delivered = sum(bool(out[name]) for out in outputs)
                failed = sum(run in row.get("validation_failed", []) for row in rows)
            for policy in POLICIES:
                proposed = tp = 0
                for row, output in zip(rows, outputs, strict=True):
                    selected = apply_policy(output[name], policy, parents)
                    proposed += len(selected)
                    tp += len(selected.intersection(row["gold"]))
                score = metrics(tp, proposed, references)
                scores[name, policy] = score
                totals.append(proposed)
                rates.append(f"{score['precision']:.3f} {score['f1']:.3f}")
                if name in MODELS:
                    verify(archived, (name, condition, policy), **score, selected_passages=delivered,
                           abstained=len(rows) - delivered - failed, validation_exhausted=failed,
                           reference_in_top5=offered, selection_rate=tp / offered)
            if name in expected[condition]:
                check([tp, *totals] == expected[condition][name], f"{condition}/{name}")
            print(f"{condition:10} {name:18} {tp:3} {tp / references:.3f}  " + "  ".join(rates))

        for model in MODELS:
            actual = scores[model, "drop_all"]
            control = scores[f"{model}_children", "retain"]
            check(actual["predicted"] == control["predicted"], f"Child count: {model}/{condition}")
            verify(matched, (model, condition), child_predictions=actual["predicted"],
                   model_tp=actual["tp"], bm25_tp=control["tp"], model_f1=actual["f1"],
                   bm25_f1=control["f1"], difference=actual["f1"] - control["f1"])


def resource_pairs(assignments, policy, parents):
    direct, expanded = set(), set()
    for resource, labels in assignments.items():
        retained = apply_policy(labels, policy, parents)
        direct.update((resource, label) for label in retained)
        expanded.update((resource, label) for label in expand(retained, parents))
    return direct, expanded


def resource_scores(rows, parents):
    archived = results("resource_metrics.csv", bm25=RANKINGS, policy=POLICIES)
    print("\nResource availability | Resource-level F1 and lost resource-objective pairs")
    print(f"{'Run':18} {'Policy':12} Direct Expanded  Supported Other  Resources off all lists")
    gold = defaultdict(set)
    runs = {run: defaultdict(set) for run in rows[0]["predictions"]}
    for row in rows:
        key = (row["course_id"], row["resource_id"])
        gold[key].update(row["gold"])
        for run in runs:
            runs[run][key].update(row["predictions"][run])
    check(len(gold) == 430, "Resource count")
    reference, reference_lists = resource_pairs(gold, "retain", parents)
    check(len(reference_lists) == 700, "Expanded reference size")
    for model, condition in product(MODELS, RANKINGS):
        run = f"{model}_{condition}"
        predictions = runs[run]
        _, before = resource_pairs(predictions, "retain", parents)
        for policy in POLICIES:
            direct, after = resource_pairs(predictions, policy, parents)
            check(after <= before, f"Unexpected additions for {run}")
            lost = before - after
            check(not lost or policy == "drop_all", f"Paired deletion lost a listing for {run}")
            supported = len(lost & reference_lists)
            other = len(lost) - supported
            absent = {resource for resource, _ in before} - {resource for resource, _ in after}
            scores = {}
            for prefix, predicted, gold_pairs in (("direct", direct, reference),
                                                   ("expanded", after, reference_lists)):
                values = metrics(len(predicted & gold_pairs), len(predicted), len(gold_pairs))
                scores.update({f"{prefix}_{k}": v for k, v in values.items()})
            verify(archived, (model, condition, policy), **scores, lost_pairs=len(lost),
                   in_expanded_reference=supported, other_lost_pairs=other,
                   distinct_affected=len({r for r, _ in lost}), off_every_list=len(absent))
            print(f"{run:18} {policy:12} {scores['direct_f1']:6.3f} {scores['expanded_f1']:8.3f} "
                  f"{supported:10} {other:5} {len(absent):9}")


def main():
    rows, parents = load_data()
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    coverage(rows, expected["coverage"])
    compare_recovery(rows, parents)
    passage_scores(rows, parents, expected["passages"])
    resource_scores(rows, parents)
    print("\nUniversity results agree with the archived scores.")
    return rows, parents


if __name__ == "__main__":
    main()
