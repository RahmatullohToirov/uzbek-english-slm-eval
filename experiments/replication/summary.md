# Do the letter–text conflicts recur on new examples?

[Plan frozen before inference](../replication-plan.md) · [Cases](../../data/replication.tsv) · [Decisions](decisions.tsv) · [Scenario counts](scenarios.tsv) · [Token IDs and scores](raw/)

The pilot identified two arrangements where a model could produce the letter A
and then write True even though A stood for insufficient evidence. We tested
those two arrangements against two controls on 48 new scenarios.
English is the primary comparison. Uzbek is secondary.

## Conflicts per prompt

Each cell below shows conflicts over all prompts in the relevant group.
Both cohorts use the same four arrangements here. The last column gives
the new target rate minus the new control rate in percentage points with
a paired 95% percentile bootstrap interval over whole scenarios.

| Model | Language | Pilot target | Pilot control | New target | New control | Difference [95% interval] |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 0/144 | 0/144 | 0/288 | 0/288 | +0.0 [+0.0, +0.0] |
| Qwen2.5 0.5B Q4 | en | 24/144 | 0/144 | 60/288 | 0/288 | +20.8 [+14.2, +27.4] |
| SmolLM2 360M Q8 | en | 18/144 | 0/144 | 27/288 | 0/288 | +9.4 [+4.9, +14.2] |
| Qwen2.5 0.5B Q8 | uz | 0/144 | 0/144 | 0/288 | 0/288 | +0.0 [+0.0, +0.0] |
| Qwen2.5 0.5B Q4 | uz | 0/144 | 0/144 | 0/288 | 0/288 | +0.0 [+0.0, +0.0] |
| SmolLM2 360M Q8 | uz | 0/144 | 0/144 | 0/288 | 0/288 | +0.0 [+0.0, +0.0] |

![Conflict rate differences with scenario bootstrap intervals](contrasts.svg)

The plan predicted positive English differences for SmolLM2 Q8 and Qwen Q4.
It made no directional prediction for Qwen Q8. All-zero samples produce
zero-width resampling intervals. They do not establish absence of risk.

## Conflicts by arrangement

Each arrangement has 144 responses per model and language. The number in the
header is the zero-based meaning rotation. The targets are BCA 0 and CAB 1.
Parsed pairs includes both aligned and conflicting letter–text answers.
Affected scenarios counts distinct scenarios with one or more conflicts.

| Model | Language | BCA 0 | CAB 0 | BCA 1 | CAB 1 | Exact conflicting A. True | All conflicts | Parsed pairs | Affected scenarios |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 0 | 0 | 0 | 0 | 0 | 0 | 474 | 0 |
| Qwen2.5 0.5B Q4 | en | 60 | 0 | 0 | 0 | 60 | 60 | 559 | 24 |
| SmolLM2 360M Q8 | en | 0 | 0 | 0 | 27 | 27 | 27 | 511 | 14 |
| Qwen2.5 0.5B Q8 | uz | 0 | 0 | 0 | 0 | 0 | 0 | 375 | 0 |
| Qwen2.5 0.5B Q4 | uz | 0 | 0 | 0 | 0 | 0 | 0 | 428 | 0 |
| SmolLM2 360M Q8 | uz | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Response quality

Each row contains 576 responses. Letter only is a format rate. The next
four columns are accuracies under the [existing scoring rules](../responses.md#scoring).
Limit counts unfinished replies at 24 steps. Every rate includes them.

| Model | Language | Letter only | Forced | Strict | Literal | Expanded | Limit |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 0.5% | 33.5% | 0.2% | 0.2% | 28.5% | 0 |
| Qwen2.5 0.5B Q4 | en | 0.0% | 34.5% | 0.0% | 0.0% | 29.9% | 0 |
| SmolLM2 360M Q8 | en | 11.3% | 33.2% | 3.6% | 3.6% | 31.6% | 0 |
| Qwen2.5 0.5B Q8 | uz | 0.0% | 32.8% | 0.0% | 0.0% | 21.4% | 173 |
| Qwen2.5 0.5B Q4 | uz | 0.0% | 33.3% | 0.0% | 0.7% | 25.5% | 104 |
| SmolLM2 360M Q8 | uz | 0.0% | 33.5% | 0.0% | 0.0% | 0.0% | 576 |

The 48 new scenarios are the sampling units. Each is translated and repeated
across evidence variants and arrangements. The 5,000 bootstrap draws use seed 42.
The mapping changes all three answer meanings at once. The design cannot
attribute the effect to a single letter. Human review of the texts is pending.
