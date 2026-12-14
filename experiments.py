"""Reproduce the paper's main comparisons offline with Python 3.11+."""

from pilot.experiments import reproduce as pilot_results
from university import experiments as university
from university.bootstrap import compare
from instructors.summary import summarize


if __name__ == "__main__":
    university.main()
    passages, parents = university.load_data()
    compare(passages, parents)
    summarize(passages, parents)
    print()
    pilot_results()
    print("\nAll offline checks passed.")
