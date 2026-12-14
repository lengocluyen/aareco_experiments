"""Paired percentile intervals for differences in pooled passage-level micro-F1."""

from collections import Counter, defaultdict
from random import Random
from statistics import quantiles

from .experiments import apply_policy, check, selectors


def compare(passages, parents):
    # Store (2 * true positives, prediction count + reference count) per course.
    by_course = defaultdict(lambda: defaultdict(Counter))
    for row in passages:
        revised = selectors(row, "revised", parents)
        choices = {
            "original": set(row["predictions"]["ember_original"]),
            "revised": revised["ember"],
            "first child": revised["first_child"],
            "paired": apply_policy(revised["ember"], "drop_paired", parents),
            "children": apply_policy(revised["ember"], "drop_all", parents),
            "matched": revised["ember_children"],
        }
        gold = set(row["gold"])
        for system, links in choices.items():
            counts = by_course[row["course_id"]][system]
            counts["numerator"] += 2 * len(links & gold)
            counts["denominator"] += len(links) + len(gold)

    courses = sorted(by_course)
    totals = {
        system: [(by_course[c][system]["numerator"], by_course[c][system]["denominator"])
                 for c in courses]
        for system in by_course[courses[0]]
    }

    def pooled_scores(sample):
        scores = {}
        for system, counts in totals.items():
            numerator = sum(counts[i][0] for i in sample)
            denominator = sum(counts[i][1] for i in sample)
            scores[system] = numerator / denominator
        return scores

    contrasts = {
        ("revised", "original"): (0.192, 0.135, 0.252),
        ("revised", "first child"): (0.044, -0.006, 0.099),
        ("children", "matched"): (0.076, 0.048, 0.110),
        ("paired", "revised"): (0.028, 0.018, 0.039),
    }
    rng = Random(2027)
    differences = {pair: [] for pair in contrasts}
    for _ in range(10_000):
        sample = [rng.randrange(len(courses)) for _ in courses]
        scores = pooled_scores(sample)
        for (left, right), values in differences.items():
            values.append(scores[left] - scores[right])

    print("\nPaired course bootstrap | Muse Ember, 10,000 draws, 95% intervals")
    point = pooled_scores(range(len(courses)))
    for (left, right), values in differences.items():
        # Inclusive quantiles interpolate at (N - 1) * p.
        cuts = quantiles(values, n=40, method="inclusive")
        result = (point[left] - point[right], cuts[0], cuts[-1])
        check(tuple(round(x, 3) for x in result) == contrasts[left, right],
              f"Interval differs for {left} vs {right}: {result}")
        print(f"{left} minus {right}: {result[0]:.3f} [{cuts[0]:.3f}, {cuts[-1]:.3f}]")
