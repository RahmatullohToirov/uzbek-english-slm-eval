# Paired evaluation results

Each language has three evidence variants per scenario. Accuracy uses the
average of candidate logits after mapping each rotation back to meanings.
Fixed uses only the original answer order. Stable requires the same meaning
in all three orders. Unknown measures recall when evidence is insufficient.
Complete counts scenarios with all three variants correct.

| Model | Language | Accuracy | Fixed | Stable | Unknown | Complete |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 33.3% | 34.7% | 62.5% | 0.0% | 0/24 |
| Qwen2.5 0.5B Q8 | uz | 34.7% | 26.4% | 0.0% | 91.7% | 0/24 |
| Qwen2.5 0.5B Q4 | en | 33.3% | 41.7% | 76.4% | 0.0% | 0/24 |
| Qwen2.5 0.5B Q4 | uz | 33.3% | 33.3% | 0.0% | 79.2% | 0/24 |
| SmolLM2 360M Q8 | en | 27.8% | 33.3% | 2.8% | 70.8% | 0/24 |
| SmolLM2 360M Q8 | uz | 29.2% | 33.3% | 0.0% | 50.0% | 0/24 |

## Which letter had the highest score?

These are raw letter preferences before mapping to meanings. Every correct
answer occurs once in each position across the three prompt rotations.

| Model | Language | A | B | C | Tie |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 90 | 53 | 73 | 0 |
| Qwen2.5 0.5B Q8 | uz | 83 | 133 | 0 | 0 |
| Qwen2.5 0.5B Q4 | en | 61 | 68 | 87 | 0 |
| Qwen2.5 0.5B Q4 | uz | 24 | 192 | 0 | 0 |
| SmolLM2 360M Q8 | en | 98 | 96 | 22 | 0 |
| SmolLM2 360M Q8 | uz | 215 | 0 | 1 | 0 |

## Which meanings did models select after averaging?

Each of the three labels is correct for one third of cases. A model that
always predicts unknown has perfect unknown recall and 33.3% accuracy.

| Model | Language | Supported | Refuted | Unknown | Tie |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 72 | 0 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | 6 | 0 | 66 | 0 |
| Qwen2.5 0.5B Q4 | en | 72 | 0 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | 13 | 0 | 59 | 0 |
| SmolLM2 360M Q8 | en | 4 | 8 | 60 | 0 |
| SmolLM2 360M Q8 | uz | 34 | 0 | 38 | 0 |

## Comparing languages on the same examples

Both, EN only and UZ only count correct decisions. Agreement also includes
matching wrong answers. The last column gives the accuracy gap in percentage
points and its paired 95% bootstrap interval. We resample whole scenarios
5,000 times with seed 42, keeping related examples together.

| Model | Both | EN only | UZ only | Agree | UZ − EN [95% interval] |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | 3 | 21 | 22 | 6 | +1.4 [+0.0, +4.2] |
| Qwen2.5 0.5B Q4 | 5 | 19 | 19 | 13 | +0.0 [-5.6, +5.6] |
| SmolLM2 360M Q8 | 7 | 13 | 14 | 35 | +1.4 [-8.3, +12.5] |

## Accuracy by task

| Model | Language | Lookup | Quantity | Order | Rules |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 33.3% | 33.3% | 33.3% | 33.3% |
| Qwen2.5 0.5B Q8 | uz | 33.3% | 33.3% | 33.3% | 38.9% |
| Qwen2.5 0.5B Q4 | en | 33.3% | 33.3% | 33.3% | 33.3% |
| Qwen2.5 0.5B Q4 | uz | 33.3% | 27.8% | 33.3% | 38.9% |
| SmolLM2 360M Q8 | en | 22.2% | 22.2% | 33.3% | 33.3% |
| SmolLM2 360M Q8 | uz | 33.3% | 27.8% | 22.2% | 33.3% |

## Same model, different quantization

A changed answer can leave aggregate accuracy unchanged. Differences
use the same scenario bootstrap as above, in percentage points.

| Language | Changed | Q4 alone correct | Q8 alone correct | Q4 − Q8 [95% interval] |
|---|---:|---:|---:|---:|
| en | 0 | 0 | 0 | +0.0 [+0.0, +0.0] |
| uz | 7 | 2 | 3 | -1.4 [-6.9, +4.2] |

## Observed CPU costs

Each model ran in its own process. RSS is peak resident memory including
runtime overhead. Prompt lengths are means across all rotations. Timings
are medians for evaluating the fixed-order prompts in the first scenario
of each skill with an empty cache after one warm-up. They exclude tokenization,
model loading and answer generation. Timing and memory vary across runs.

| Model | File MiB | Peak RSS MiB | Tokens EN / UZ | Prompt ms EN / UZ |
|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | 644.4 | 815.0 | 86.9 / 168.4 | 110.2 / 163.4 |
| Qwen2.5 0.5B Q4 | 468.6 | 639.2 | 86.9 / 168.4 | 133.7 / 194.4 |
| SmolLM2 360M Q8 | 368.5 | 513.3 | 91.1 / 174.5 | 104.6 / 167.9 |

[Per-case decisions](decisions.tsv) · [Raw scores and environment](raw/) · [Data card](../data/README.md)
