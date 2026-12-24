# Independent review workflow

The current labels are provisional. This workflow generates blank sheets and measures agreement once two reviewers have independently completed the same cohort and language. The repository does not include fabricated reviewer responses.

## Prepare the sheets

From the repository root, use Python 3.11 or later. For example, prepare two Uzbek sheets covering all 144 replication cases.

```bash
python3 -m evaluation.review --split replication --language uz --prepare fresh/first.tsv
python3 -m evaluation.review --split replication --language uz --prepare fresh/second.tsv
```

The command randomizes the order separately for each reviewer. It omits model responses, scenario IDs, expected labels, translations, witnesses and the skill. The item numbers apply only to that sheet. Use `--language en` to review English or `--split pilot` for the initial 72 cases per language. Keep the files local and use separate sheets for each reviewer. The command refuses to overwrite existing files.

## Instructions for reviewers

Read the facts in `premise` and evaluate the claim in `hypothesis`. Enter one judgment in each row. Preserve all original text and save as a UTF-8 tab-separated file.

| Judgment | English | Oʻzbekcha |
|---|---|---|
| `supported` | The claim follows from the facts. | Fikr berilgan maʼlumotlardan kelib chiqadi. |
| `refuted` | The facts contradict the claim. | Fikr berilgan maʼlumotlarga zid. |
| `unknown` | Both the claim and its opposite are possible. | Fikr toʻgʻri boʻlishi ham, notoʻgʻri boʻlishi ham mumkin. |
| `flag` | The wording or assumptions prevent a fair decision. Add a note. | Matn yoki shartlar aniq xulosa chiqarishga toʻsqinlik qiladi. Izoh yozing. |

For `unknown`, try to describe two possible situations with opposite answers. For `flag`, explain the ambiguity in `note`. Avoid consulting the atlas or answer key before finishing. Random order reduces cues but repeated claims can still reveal that examples are related.

## Compare and adjudicate

```bash
python3 -m evaluation.review --split replication --language uz --compare fresh/first.tsv fresh/second.tsv
```

The comparison aligns records by the unchanged premise and hypothesis. It rejects missing, duplicate, edited or unlabeled examples. Items marked `flag` by either reviewer are reported separately and excluded from raw agreement and unweighted Cohen’s kappa. Kappa is undefined if no items remain or expected agreement equals one.

The final list includes every flag, every disagreement between reviewers and any shared answer that differs from the provisional label. A bilingual reviewer should compare the paired texts, inspect the [witness examples](witnesses.tsv), document any alternative readings and decide which changes are warranted. Agreement alone cannot validate a translation. Retain the original frozen cohort for historical replay and version any corrected texts or labels separately.
