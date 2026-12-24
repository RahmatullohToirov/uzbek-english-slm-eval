# Does a longer decoding budget change the result?

This exploratory check repeats SmolLM2 Q8 on the first Uzbek scenario by ID
in each skill (f01, n01, o01, r01). Each has three evidence variants and
nine arrangements. The only change is the maximum number of decoding steps.

All 108 paired runs reproduced the exact original token IDs through
step 24 or the first end token, as well as the three initial logits.

| Budget | Letter | Phrase | Other | Limit | Strict correct |
|---|---:|---:|---:|---:|---:|
| 24 | 0 | 0 | 0 | 108 | 0 |
| 96 | 0 | 0 | 40 | 68 | 0 |

These four scenarios were selected by ID after seeing the short-run results.
They cannot estimate the rate of completion for the full dataset or other models.

[Longer replies](budget.tsv) · [Token sequences](raw/extended/) · [Protocol](../responses.md)
