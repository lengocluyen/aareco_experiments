"""Reproduce Table 2 and the paired course intervals for parent removal."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from statistics import quantiles

from .experiments import (
    HERE, MODELS, POLICIES, RANKINGS, apply_policy, check, load_data, results, selectors, verify,
)


DRAWS = 10_000
SEED = 2027
TABLE = HERE / "table2.csv"
BASELINES = {
    "first": "BM25, first",
    "first_three": "BM25, first three",
    "first_child": "BM25, first-child",
    "qwen_count": "BM25, Qwen link count",
}
# In every panel the difference is the second score minus the first.
PANELS = {
    "a": ("Original BM25", "Revised BM25"),
    "b": ("BM25 first-child", "LLM (all links)"),
    "c": ("BM25 (matched children)", "LLM (children only)"),
}
FIELDS = ("panel", "selector", "baseline", "method", "baseline_f1", "method_f1",
          "delta_f1", "lower_95", "upper_95")


def table2_pairs():
    """Each system is identified by its selector, ranking and parent policy."""
    for key, name in (BASELINES | MODELS).items():
        yield "a", name, (key, "original", "retain"), (key, "revised", "retain")
    for key, name in MODELS.items():
        yield "b", name, ("first_child", "revised", "retain"), (key, "revised", "retain")
    for key, name in MODELS.items():
        yield "c", name, (key + "_children", "revised", "retain"), (key, "revised", "drop_all")


def course_counts(passages, parents, systems):
    """Pool direct matches within each course before drawing courses with replacement."""
    by_course = defaultdict(lambda: defaultdict(Counter))
    for row in passages:
        choices = {rank: selectors(row, rank, parents) for rank in RANKINGS}
        gold = set(row["gold"])
        for system in systems:
            key, rank, policy = system
            links = apply_policy(choices[rank][key], policy, parents)
            counts = by_course[row["course_id"]][system]
            counts["numerator"] += 2 * len(links & gold)
            counts["denominator"] += len(links) + len(gold)

    courses = sorted(by_course)
    return {
        system: [(by_course[c][system]["numerator"], by_course[c][system]["denominator"])
                 for c in courses]
        for system in systems
    }


def bootstrap(passages, parents, pairs):
    """Return both scores, their signed difference and its paired percentile interval."""
    differences = {pair: [] for pair in pairs}
    systems = {system for pair in differences for system in pair}
    totals = course_counts(passages, parents, systems)
    courses = range(len({p["course_id"] for p in passages}))

    def pooled_scores(sample):
        scores = {}
        for system, counts in totals.items():
            numerator = sum(counts[i][0] for i in sample)
            denominator = sum(counts[i][1] for i in sample)
            scores[system] = numerator / denominator
        return scores

    point = pooled_scores(courses)
    rng = Random(SEED)
    for _ in range(DRAWS):
        sample = [rng.randrange(len(courses)) for _ in courses]
        scores = pooled_scores(sample)
        for (base, method), values in differences.items():
            values.append(scores[method] - scores[base])

    estimates = {}
    for (base, method), values in differences.items():
        # Inclusive quantiles interpolate at (N - 1) * p for p = 0.025 and 0.975.
        cuts = quantiles(values, n=40, method="inclusive")
        a, b = point[base], point[method]
        estimates[base, method] = (a, b, b - a, cuts[0], cuts[-1])
    return estimates


def table2_rows(estimates):
    for panel, name, base, method in table2_pairs():
        scores = estimates[base, method]
        yield [panel, name, *PANELS[panel], *(f"{value:.3f}" for value in scores)]


def check_table2(rows):
    with TABLE.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        check(next(reader, []) == list(FIELDS), "Incorrect Table 2 header")
        expected = list(reader)
    check(len(expected) == len(rows) == 16, "Expected 16 Table 2 comparisons")
    for saved, actual in zip(expected, rows, strict=True):
        check(saved == actual, f"Table 2 mismatch: archived {saved}, computed {actual}")

    print(f"\nTable 2 | Direct micro-F1, {DRAWS:,} paired course resamples, seed {SEED}")
    for panel, (baseline, method) in PANELS.items():
        print(f"\n({panel}) {method} minus {baseline}")
        print(f"{'Selector':24} {'Baseline':>9} {'Method':>7} {'Change':>8}   95% CI for change")
        for group, name, _, _, a, b, delta, low, high in rows:
            if group == panel:
                print(f"{name:24} {a:>9} {b:>7} {float(delta):+8.3f}   [{low}, {high}]")
    print("All 16 Table 2 comparisons verified.")


def compare(passages, parents):
    """Check Table 2 and retain the original higher-precision policy checks."""
    archived = results("original_vs_revised.csv", policy=POLICIES)
    pairs = [(base, method) for _, _, base, method in table2_pairs()]
    policy_pairs = {
        (model, policy): ((model, "original", policy), (model, "revised", policy))
        for model, policy in archived
    }
    paired = (("ember", "revised", "retain"), ("ember", "revised", "drop_paired"))
    estimates = bootstrap(passages, parents, [*pairs, *policy_pairs.values(), paired])
    check_table2(list(table2_rows(estimates)))

    print("\nPolicy checks | Revised minus original BM25, 95% intervals")
    for key, pair in policy_pairs.items():
        a, b, delta, low, high = estimates[pair]
        verify(archived, key, original_f1=a, revised_f1=b, difference=delta,
               lower_95=low, upper_95=high)
        model, policy = key
        if policy != "retain":  # Retain is already printed in Table 2a.
            print(f"{MODELS[model]}, {policy}: {delta:.3f} [{low:.3f}, {high:.3f}]")

    delta, low, high = estimates[paired][2:]
    check(tuple(round(x, 3) for x in (delta, low, high)) == (0.028, 0.018, 0.039),
          "Muse Ember paired parent removal interval")
    print(f"Muse Ember, revised BM25 | Remove paired vs retain: {delta:.3f} [{low:.3f}, {high:.3f}]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write Table 2 to a new CSV without reading saved scores.")
    args = parser.parse_args()
    passages, parents = load_data()
    pairs = [(base, method) for _, _, base, method in table2_pairs()]
    rows = list(table2_rows(bootstrap(passages, parents, pairs)))
    if args.output is None:
        check_table2(rows)
    else:
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)


if __name__ == "__main__":
    main()
