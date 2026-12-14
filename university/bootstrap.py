"""Paired percentile intervals for differences in pooled passage-level micro-F1."""

from collections import Counter, defaultdict
from random import Random
from statistics import quantiles

from .experiments import MODELS, POLICIES, RANKINGS, apply_policy, check, results, selectors, verify


def compare(passages, parents):
    archived = results("original_vs_revised.csv", policy=POLICIES)
    # Store (2 * true positives, prediction count + reference count) per course.
    by_course = defaultdict(lambda: defaultdict(Counter))
    for row in passages:
        revised = selectors(row, "revised", parents)
        choices = {"first child": revised["first_child"], "matched": revised["ember_children"]}
        for model in MODELS:
            for ranking in RANKINGS:
                links = row["predictions"][f"{model}_{ranking}"]
                for policy in POLICIES:
                    choices[model, ranking, policy] = apply_policy(links, policy, parents)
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

    retained, paired, children = (("ember", "revised", policy) for policy in POLICIES)
    controls = {
        (retained, "first child"): ("All links vs first child", (0.044, -0.006, 0.099)),
        (children, "matched"): ("Children vs matched BM25", (0.076, 0.048, 0.110)),
        (paired, retained): ("Remove paired vs retain", (0.028, 0.018, 0.039)),
    }
    rng = Random(2027)
    differences = {pair: [] for pair in controls}
    for model, policy in archived:
        differences[(model, "revised", policy), (model, "original", policy)] = []
    for _ in range(10_000):
        sample = [rng.randrange(len(courses)) for _ in courses]
        scores = pooled_scores(sample)
        for (left, right), values in differences.items():
            values.append(scores[left] - scores[right])

    print("\nPaired course bootstrap | Direct F1, 10,000 draws, 95% intervals")
    point = pooled_scores(range(len(courses)))
    for (left, right), values in differences.items():
        # Inclusive quantiles interpolate at (N - 1) * p.
        cuts = quantiles(values, n=40, method="inclusive")
        result = (point[left] - point[right], cuts[0], cuts[-1])
        if (left, right) in controls:
            name, expected = controls[left, right]
            check(tuple(round(x, 3) for x in result) == expected, f"Interval differs for {name}")
            label = f"Muse Ember, revised BM25 | {name}"
        else:
            model, _, policy = left
            verify(archived, (model, policy), original_f1=point[right], revised_f1=point[left],
                   difference=result[0], lower_95=cuts[0], upper_95=cuts[-1])
            label = f"{MODELS[model]}, {policy} | revised minus original"
        print(f"{label}: {result[0]:.3f} [{cuts[0]:.3f}, {cuts[-1]:.3f}]")
