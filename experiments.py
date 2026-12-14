"""Reproduce the paper's main comparisons offline with Python 3.11+."""

from pilot.experiments import reproduce as pilot_results
from retrieval.passage_only import compare as compare_retrieval
from university import experiments as university
from university.bootstrap import compare
from instructors.summary import summarize


if __name__ == "__main__":
    passages, parents = university.main()
    compare_retrieval(passages, parents)
    compare(passages, parents)
    summarize(passages, parents)
    print()
    pilot_results()
    print("\nAll offline checks passed.")
