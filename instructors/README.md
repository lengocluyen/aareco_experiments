# Instructor evaluation

Three instructors reviewed the 53 resource–objective pairs removed by the **drop-all** policy for Muse Ember 1.1 on the revised university shortlists. They could retain or edit suggested ratings. Their origin was unknown and only final responses were available. Majority agreement means at least two of the three instructors.

[lookup.csv](lookup.csv) groups pairs by intended teaching use, membership in the ancestor-expanded reference and whether the resource remained under another objective. The 53 pairs cover 52 distinct resources. The 45 majority-endorsed pairs correspond to 45 distinct resources.

| Majority-endorsed pairs | Listed elsewhere | Off all lists | Total |
|---|---:|---:|---:|
| Present in expanded reference | 0 | 16 | 16 |
| Absent from expanded reference | 16 | 13 | 29 |
| Total | 16 | 29 | 45 |

The two totals of 29 answer different questions. One counts endorsed pairs absent from the expanded reference. The other counts endorsed resources that disappeared from every competency list.

[decisions.json](decisions.json) records unanimous endorsements and the replacement categories among the 45 endorsed associations. In 34 cases, instructors agreed on a specific child. The recommended child was outside the top five in 23 cases and retrieved but unselected in 11. Seven cases favored the parent alone and four had no agreed replacement.

Run `python experiments.py` from the repository root. [The summary check](summary.py) reconstructs the lost pairs from the university predictions and checks the aggregate groups against the resulting lists. Individual forms and names are excluded. The aggregate data support descriptive counts, not a new independent rating of the resources.
