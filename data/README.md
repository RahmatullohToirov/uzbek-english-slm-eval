# Dataset card · Paired evidence in English and Uzbek

[Browse and filter](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#dataset) · [Download JSONL](https://raw.githubusercontent.com/RahmatullohToirov/uzbek-english-slm-eval/main/data/paired.jsonl) · [Review guide](review.md) · [License](../LICENSE)

The dataset contains 72 original fictional scenarios about everyday objects, quantities, event ordering and rules. Each has a fixed claim, two translations and three alternative versions of the evidence. The task is to decide whether a single version supports the claim, refutes it or leaves it unresolved.

| Cohort | Scenario groups | Per skill | Source rows | English cases | Uzbek cases | Cases per language and label |
|---|---:|---:|---:|---:|---:|---:|
| [Pilot](scenarios.tsv) | 24 | 6 | 48 | 72 | 72 | 24 |
| [Replication](replication.tsv) | 48 | 12 | 96 | 144 | 144 | 48 |
| Total | 72 | 18 | 144 | 216 | 216 | 72 |

These are evaluation cohorts. The pilot informed the new [replication plan](../experiments/replication-plan.md). The 48 additional scenarios were fixed before any replication outputs were collected. Both cohorts are now public. Neither is a private test set. No training or model tuning is included.

## One claim, three possible conclusions

[Scenario n09](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n09/en/unknown/smol-q8/CAB/1) starts with a 90 cm ribbon. One piece is cut off. The fixed claim says that less than half the ribbon remains.

| Evidence continuation | Uzbek translation | Label | Reason |
|---|---|---|---|
| The piece is 46 cm long. | Boʻlakning uzunligi 46 sm. | supported | 44 cm remain. |
| The piece is 45 cm long. | Boʻlakning uzunligi 45 sm. | refuted | Exactly half remains. |
| The piece is longer than 40 cm. | Boʻlakning uzunligi 40 sm dan ortiq. | unknown | Cutting 50 cm leaves 40 cm. Cutting 42 cm leaves 48 cm. |

Each unresolved case has two [possible situations](witnesses.tsv) in English. Both fit its evidence, and the claim changes truth value between them. They are proposed explanations for reviewers. The model never sees these examples.

## Use the data

[paired.jsonl](paired.jsonl) contains one UTF-8 object per case. The unique key is `(scenario_id, language, label)`. The `premise` field holds the full evidence. The `hypothesis` is the claim. `split` identifies the cohort, `skill` the reasoning type and `language` either `en` or `uz`. To evaluate a model, send only the premise and hypothesis plus the task instructions and answer choices. Keep the label and all grouping fields out of the prompt.

```python
import json
from pathlib import Path

path = Path("data/paired.jsonl")
rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
uz = [row for row in rows if row["language"] == "uz" and row["split"] == "replication"]
assert len(uz) == 144
print(uz[0]["premise"], uz[0]["hypothesis"], sep="\n")
```

The source tables have one row per scenario and language. The [loader](../evaluation/tasks.py) joins `context` with exactly one of `supported`, `refuted` or `unknown`, and uses `claim` unchanged. `id` corresponds to `scenario_id`. Each row produces three cases. The JSONL contains no predictions. Model outputs live in [pilot decisions](../experiments/responses/decisions.tsv) and [replication decisions](../experiments/replication/decisions.tsv).

Rebuild the portable file from the repository root with Python 3.11 or later.

```bash
python3 -m evaluation.corpus
cmp data/paired.jsonl reproduced/paired.jsonl
```

The export checks coverage, skill and label balance, distinct premises, stable claims, split overlap and witness coverage. Duplicate checks normalize case, apostrophes, whitespace and Unicode. They cannot detect paraphrases or establish translation equivalence.

## Interpretation and limitations

- Each scenario has six related cases. Keep all six together when splitting, sampling or bootstrapping. Splitting randomly by row can leak a claim or its translation.
- The four skills are lookup, quantity, order and rules. People and objects named differently are distinct. Treat numbers and times as exact unless a bound is explicit. Times refer to the same day. Count all stated changes and assume no additional changes in arithmetic stories.
- Interpret “only” as a necessary condition. A rule that choir members wear a badge leaves open whether nonmembers wear one. A missing fact alone is insufficient to declare a claim false.
- The examples, Latin-script Uzbek translations, provisional labels and witness pairs were drafted with AI assistance. No independent bilingual review has been completed. The [review workflow](review.md) supports collecting it separately.
- Synthetic examples can reward overlap, negation cues or recurring story structures. These scores describe the supplied tasks and prompts. They cannot establish general language proficiency or performance on unrestricted text generation.

The original dataset is released under the [MIT license](../LICENSE). Report the cohort, repository revision, scoring protocol and model checkpoint when publishing results. [Citation metadata](../CITATION.cff) is included.

## Numerical boundaries

The [threshold extension](thresholds.jsonl) adds 256 cases from [16 templates](thresholds.tsv) separately from the 432 original cases. Its key is `(scenario_id, language, position, rule)`. Each threshold appears with evidence just below, exactly at, just above or straddling the boundary. The `values` array lists all possible amounts. Use only `premise` and `hypothesis` for inference. Keep all 16 versions of a situation together when splitting data. Labels follow the numeric comparison. Wording and translations remain provisional. See the [protocol](../experiments/thresholds.md) for counts and limitations.
