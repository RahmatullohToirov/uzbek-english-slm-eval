# Does equality change the answer?

[Protocol](../thresholds.md) · [Dataset](../../data/thresholds.jsonl) · [All decisions](decisions.tsv) · [Recorded logits](raw/)

Each language has 128 cases and 64 matched pairs. A pair passes only if both predictions are correct. Each position has 16 pairs. At equality a change can still be wrong. The last column counts changes between two distinct non-tied predictions.

| Model | Language | Correct /128 | Pairs /64 | Below /16 | Equal /16 | Above /16 | Uncertain /16 | Changed at equality /16 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| qwen-q8 | en | 48 | 16 | 8 | 0 | 8 | 0 | 0 |
| qwen-q8 | uz | 32 | 16 | 0 | 0 | 0 | 16 | 0 |
| qwen-q4 | en | 48 | 16 | 8 | 0 | 8 | 0 | 0 |
| qwen-q4 | uz | 31 | 14 | 0 | 0 | 0 | 14 | 1 |
| smol-q8 | en | 49 | 16 | 2 | 0 | 1 | 13 | 4 |
| smol-q8 | uz | 32 | 14 | 0 | 0 | 1 | 13 | 0 |
