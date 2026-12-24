# Dataset card · Paired evidence pilot

[scenarios.tsv](scenarios.tsv) contains 24 original fictional scenarios. Each has an English and an Uzbek Latin row. The 48 rows each give rise to three cases. There are 72 distinct claim–evidence pairs per language, including 24 of each label. The underlying unit of comparison is the scenario.

## Example · n02

A small hall has 30 seats. The claim says that the group is larger than the seating capacity.

| Evidence | Uzbek evidence | Expected judgment |
|---|---|---|
| The group has 31 people. | Guruhda 31 kishi bor. | Supported |
| The group has 30 people. | Guruhda 30 kishi bor. | Refuted |
| The group has at least 25 people. | Guruhda kamida 25 kishi bor. | Unknown |

In the last case both 25 and 31 satisfy the evidence. The claim has different truth values in those two possible worlds. This distinction matters when assessing whether a model can recognize insufficient information.

## Structure

| Column | Meaning |
|---|---|
| `id` | Shared scenario ID. Treat all variants and translations as one group. |
| `skill` | One of lookup, quantity, order or rules. Six scenarios each. |
| `language` | `en` or `uz`. |
| `context` | Fixed first part of the evidence. |
| `supported` | Continuation that makes the claim follow. |
| `refuted` | Continuation that makes the opposite follow. |
| `unknown` | Continuation compatible with either answer. |
| `claim` | Fixed statement to judge. |

The [loader](../evaluation/tasks.py) joins the context with **one** continuation. The model receives the instructions, the resulting facts, one claim and three answer options. It never receives the file header, the ID, the other variants, the gold label or the paired translation. Never concatenate the entire row into a model prompt.

## Annotation assumptions

- Named people and objects are distinct. Numbers and times are exact unless a bound is explicit. Time comparisons concern the same day.
- “Only” expresses a necessary condition. A rule saying that choir members wear a badge does not tell us whether nonmembers wear one.
- A missing fact alone gives no grounds to declare a claim false. Simple arithmetic and ordinary meanings of words are allowed. Outside knowledge about real people and institutions is unnecessary.

## Provenance and limitations

The examples, translations and proposed labels were drafted with AI assistance for this pilot. They have no independent bilingual review yet. No personal data or model-generated continuations from the evaluated checkpoints were collected. The data are released under the repository's [MIT license](../LICENSE).

These short, synthetic examples may reward literal overlap, negation cues and repeated wording. Natural language can also admit unintended readings. Inference uses Uzbek Latin and English only. There is no held-out split, no claim of corpus-wide language coverage and no evidence about open-ended hallucinations. The model can choose only from the supplied answers in this evaluation.

When reporting a correction, include the ID, language and the alternate interpretation. For an unknown case, give two interpretations consistent with the facts that lead to opposite conclusions. Re-run all affected measurements when a prompt changes. If creating a split, keep every translation and continuation for a scenario together.
