"""Check the released aggregate judgments against the resource lookup counts."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from university.experiments import check, resource_pairs


HERE = Path(__file__).resolve().parent


def summarize(passages, parents):
    gold, predicted = defaultdict(set), defaultdict(set)
    for row in passages:
        resource = (row["course_id"], row["resource_id"])
        gold[resource].update(row["gold"])
        predicted[resource].update(row["predictions"]["ember_revised"])
    _, reference = resource_pairs(gold, "retain", parents)
    _, before = resource_pairs(predicted, "retain", parents)
    _, after = resource_pairs(predicted, "drop_all", parents)
    remaining = {resource for resource, label in after}
    lost = before - after
    predicted_groups = Counter(
        (pair in reference, pair[0] in remaining) for pair in lost
    )

    observed_groups, endorsed = Counter(), Counter()
    with (HERE / "lookup.csv").open(newline="", encoding="utf-8") as file:
        for item in csv.DictReader(file):
            group = (item["in_expanded_reference"] == "Yes", item["listed_elsewhere"] == "Yes")
            observed_groups[group] += int(item["pairs"])
            if item["intended_use"] == "Yes":
                endorsed[group] += int(item["pairs"])
    check(observed_groups == predicted_groups, "Instructor sample differs from lost pairs")
    decisions = json.loads((HERE / "decisions.json").read_text(encoding="utf-8"))
    count = decisions["distinct_endorsed_resources"]
    check(count == endorsed.total() == 45, "Endorsed resources must be distinct")
    disappeared = endorsed[True, False] + endorsed[False, False]
    check(disappeared == 29 and decisions["unanimous_use"] == 37, "Instructor totals")
    replacements = decisions["replacement"]
    outside = replacements["Outside revised top five"]
    inside = replacements["In revised top five"]
    check(sum(replacements.values()) == count and (outside, inside) == (23, 11),
          "Replacement totals")
    print("\nSection 5.2 | Aggregate instructor judgments")
    print(f"Endorsed pairs: {count}/{len(lost)}. Resources off every list: "
          f"{disappeared}/{count} ({disappeared / count:.1%}).")
    print(f"Agreed child replacements: {outside + inside}. "
          f"Outside top five: {outside}. Retrieved but unselected: {inside}.")
