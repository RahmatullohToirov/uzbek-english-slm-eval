# Letter or position?

The same 72 cases in each language appear with three rotations of the meanings
and three placements of A, B and C. Each placement has 216 scored prompts.
The repeated prompts share 24 scenarios. Blank controls are excluded from all counts.

## Where did the highest-scoring letter move?

In BCA and CAB, A and the first row are different choices. The three outcomes
below are mutually exclusive and exhaust the 432 rearranged prompts apart from ties.

| Model | Language | A | First row | Neither | Tie |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 180 | 18 | 234 | 0 |
| Qwen2.5 0.5B Q8 | uz | 19 | 197 | 216 | 0 |
| Qwen2.5 0.5B Q4 | en | 125 | 0 | 307 | 0 |
| Qwen2.5 0.5B Q4 | uz | 4 | 212 | 216 | 0 |
| SmolLM2 360M Q8 | en | 422 | 2 | 8 | 0 |
| SmolLM2 360M Q8 | uz | 419 | 13 | 0 | 0 |

## Candidate counts for each placement

ABC is the original pilot condition. In BCA the first row is B. In CAB it is C.

| Model | Language | Top to bottom | A | B | C | Tie |
|---|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | ABC | 90 | 53 | 73 | 0 |
| Qwen2.5 0.5B Q8 | en | BCA | 121 | 18 | 77 | 0 |
| Qwen2.5 0.5B Q8 | en | CAB | 59 | 157 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | ABC | 83 | 133 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | BCA | 19 | 197 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | CAB | 0 | 216 | 0 | 0 |
| Qwen2.5 0.5B Q4 | en | ABC | 61 | 68 | 87 | 0 |
| Qwen2.5 0.5B Q4 | en | BCA | 88 | 0 | 128 | 0 |
| Qwen2.5 0.5B Q4 | en | CAB | 37 | 179 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | ABC | 24 | 192 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | BCA | 4 | 212 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | CAB | 0 | 216 | 0 | 0 |
| SmolLM2 360M Q8 | en | ABC | 98 | 96 | 22 | 0 |
| SmolLM2 360M Q8 | en | BCA | 206 | 2 | 8 | 0 |
| SmolLM2 360M Q8 | en | CAB | 216 | 0 | 0 | 0 |
| SmolLM2 360M Q8 | uz | ABC | 215 | 0 | 1 | 0 |
| SmolLM2 360M Q8 | uz | BCA | 214 | 2 | 0 | 0 |
| SmolLM2 360M Q8 | uz | CAB | 205 | 0 | 11 | 0 |

## What stayed fixed across all nine arrangements?

Each entry counts cases out of 72. Consistent choices can still be wrong.

| Model | Language | Same letter | Same row | Same meaning |
|---|---|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 0 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | 3 | 0 | 0 |
| Qwen2.5 0.5B Q4 | en | 0 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | 45 | 0 | 0 |
| SmolLM2 360M Q8 | en | 17 | 0 | 0 |
| SmolLM2 360M Q8 | uz | 62 | 0 | 0 |

## Would a bare answer letter come first?

![Frequency of A, B or C as the highest-scoring first token](first-tokens.svg)

The first column counts prompts whose highest logit over the full vocabulary
belongs to one of the three exact answer tokens. The second is their combined
softmax probability, averaged over prompts. Whitespace and explanations can
begin with a different token. We do not classify complete generated responses.

| Model | Language | Top token in A/B/C | Mean probability mass |
|---|---|---:|---:|
| Qwen2.5 0.5B Q8 | en | 648/648 | 99.2% |
| Qwen2.5 0.5B Q8 | uz | 515/648 | 49.8% |
| Qwen2.5 0.5B Q4 | en | 648/648 | 99.7% |
| Qwen2.5 0.5B Q4 | uz | 572/648 | 55.7% |
| SmolLM2 360M Q8 | en | 648/648 | 87.0% |
| SmolLM2 360M Q8 | uz | 9/648 | 15.5% |

## Does a blank prompt help as a baseline?

Accuracy after averaging logits by meaning. ABC averages three prompts. The full
grid averages nine. For calibration, subtract each letter’s score on a matched
blank prompt before averaging the nine. Changes count decisions that differ from
the unadjusted grid. Differences are calibrated minus full-grid accuracy in
percentage points with 95% paired intervals from 5,000 scenario resamples (seed 42).

| Model | Language | ABC | Full grid | Calibrated | Changes | Difference [95% interval] |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 33.3% | 33.3% | 33.3% | 32 | +0.0 [-8.3, +8.3] |
| Qwen2.5 0.5B Q8 | uz | 34.7% | 31.9% | 33.3% | 17 | +1.4 [-4.2, +8.3] |
| Qwen2.5 0.5B Q4 | en | 33.3% | 33.3% | 34.7% | 25 | +1.4 [-5.6, +8.3] |
| Qwen2.5 0.5B Q4 | uz | 33.3% | 34.7% | 33.3% | 11 | -1.4 [-8.3, +5.6] |
| SmolLM2 360M Q8 | en | 27.8% | 31.9% | 33.3% | 52 | +1.4 [-4.2, +6.9] |
| SmolLM2 360M Q8 | uz | 29.2% | 33.3% | 29.2% | 25 | -4.2 [-9.7, +1.4] |

[Protocol](../layouts.md) · [Case decisions](cases.tsv) · [Prompt diagnostics](prompts.tsv) · [Raw model outputs](raw/)
