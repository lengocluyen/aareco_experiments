"""Recompute the Moodle pilot comparisons and Table 3 from derived records."""

import json
from collections import Counter, defaultdict
from pathlib import Path


MODELS = ("gemini", "mistral", "qwen", "nemotron", "ember", "gemma")
TABLE = {
    "stem": (5, 0, 4, 5, 1, 13),
    "key": (2, 11, 4, 5, 2, 2),
    "key+stem": (8, 0, 1, 1, 10, 2),
    "key+title": (1, 0, 0, 0, 0, 0),
    "distractor": (0, 1, 0, 0, 0, 0),
    "proposals": (16, 12, 9, 11, 13, 17),
    "matches": (11, 9, 5, 11, 11, 11),
}


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, found {actual}")


def expanded(labels, parents):
    """This pilot uses a two-level hierarchy."""
    return labels | {parents[c] for c in labels if c in parents}


def reproduce():
    data = json.loads(Path(__file__).with_name("pilot.json").read_text(encoding="utf-8"))
    parents = data["parents"]
    passages = data["passages"]
    resource_gold = defaultdict(set)
    resource_predictions = {model: defaultdict(set) for model in MODELS}
    selections = {model: Counter() for model in MODELS}
    quiz = {model: Counter() for model in MODELS}
    distractor_matches = []
    references = retrieved = first_child = 0

    for row in passages:
        resource = row["resource"]
        gold = set(row["reference"])
        candidates = row["candidates"]
        check("unique candidates", len(set(candidates)), 5)
        check("model coverage", set(row["proposals"]), set(MODELS))
        children = [c for c in candidates if c in parents]
        resource_gold[resource].update(gold)
        references += len(gold)
        retrieved += len(gold.intersection(candidates))
        first_child += len(gold.intersection(children[:1]))

        for model, links in row["proposals"].items():
            check("out-of-shortlist predictions", set(links).difference(candidates), set())
            resource_predictions[model][resource].update(links)
            selected = set(links).intersection(parents)
            # Match the number of child selections separately on every passage.
            counts = selections[model]
            counts["children"] += len(selected)
            counts["hits"] += len(gold & selected)
            counts["bm25"] += len(gold.intersection(children[:len(selected)]))
            if resource.startswith("Q"):
                for label, fields in links.items():
                    category = "+".join(sorted(fields))
                    quiz[model][category] += 1
                    quiz[model]["proposals"] += 1
                    quiz[model]["matches"] += label in gold
                    if category == "distractor" and label in gold:
                        distractor_matches.append((model, resource))

    check("passages", len({p["passage"] for p in passages}), 35)
    check("resources", len(resource_gold), 20)
    check("quiz items", sum(r.startswith("Q") for r in resource_gold), 12)
    check("resource links", sum(map(len, resource_gold.values())), 24)
    check("retrieval", (references, retrieved, first_child), (38, 37, 30))
    print(f"Moodle: BM25 recall@5 {retrieved}/{references}, first child {first_child}/{references}")

    print("Model       Children   Hits   Matched BM25   Reference-supported losses")
    for model in MODELS:
        lost = 0
        for resource, links in resource_predictions[model].items():
            before = expanded(links, parents)
            after = expanded(links.intersection(parents), parents)
            lost += len((before - after) & expanded(resource_gold[resource], parents))
        counts = selections[model]
        check(f"{model} reference-supported losses", lost, {"mistral": 1, "qwen": 2}.get(model, 0))
        if not 3 <= counts["hits"] - counts["bm25"] <= 5:
            raise ValueError(f"Unexpected matched-count difference for {model}")
        if model == "ember":
            check("Muse Ember", (counts["children"], counts["hits"], counts["bm25"]), (40, 37, 32))
        print(f"{model:<11}{counts['children']:>9}{counts['hits']:>7}{counts['bm25']:>15}{lost:>29}")

    print("\nTable 3".ljust(17) + "".join(f"{m:>10}" for m in MODELS))
    for field, expected in TABLE.items():
        values = tuple(quiz[m][field] for m in MODELS)
        check(field, values, expected)
        print(f"{field:<16}" + "".join(f"{n:>10}" for n in values))
    check("distractor-only reference matches", distractor_matches, [("mistral", "Q09")])
    print("Distractor-only reference match: Mistral, primary-key question Q09.")

    ratings = Counter()
    for by_course in data["gemini_quote_ratings"].values():
        ratings.update(by_course)
    check("Gemini support ratings", ratings, {"clear": 65, "partial": 16, "insufficient": 2})
    print(f"Gemini quotations across pages and quizzes: {ratings.total()} {dict(ratings)}")


if __name__ == "__main__":
    reproduce()
