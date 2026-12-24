# At the boundary

[Try the comparison on the Dataset tab](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#dataset) · [256 cases](../data/thresholds.jsonl) · [Results](thresholds/summary.md) · [Decisions](thresholds/decisions.tsv)

The bus carried 30 passengers. The claim “more than 30” is false and “at least 30” is true. Both statements are false at 29 and true at 31. When the evidence says either 29 or 31, both claims are unresolved. The Uzbek pair uses *30 tadan ortiq* and *kamida 30 ta*.

## What changes

The [16 templates](../data/thresholds.tsv) cover eight lower bounds and eight upper bounds. Each produces four versions of the evidence, two claim wordings and two languages. The [generator](../evaluation/thresholds.py) evaluates each comparison on all allowed numeric values. A claim is supported if it holds in every possible world, refuted if it holds in none and unknown otherwise.

The original ChatML prompt and three cyclic answer orders remain fixed. Each model supplies 768 first-token measurements. Align the three letter logits with their meanings, average by meaning over the orders, then take the maximum. A tie fails. These forced choices say nothing about the format of an unconstrained answer. No pilot or replication item enters this analysis.

A pair passes only if the strict and inclusive claims are both classified correctly. Equality requires a change from refuted to supported in both comparison directions. Below and above the threshold, the correct judgment depends on direction but must stay fixed across wordings. Uncertain evidence must yield unknown twice. We also count changes between distinct non-tied predictions at equality, regardless of correctness.

## Results and interpretation

In both languages, each of the three configurations scored **0 of 16** on the matched equality pairs. SmolLM2 changed its answer in four English pairs at equality and Qwen Q4 in one Uzbek pair. None of those changes was correct on both sides. In English, both Qwen configurations got 48 of 128 individual claims right. A constant supported prediction would also get 48. The label counts per language are 48 supported, 48 refuted and 32 unknown.

The 16 templates provide the units of comparison. Repeated prompts, translations and models are correlated. The labels are mechanically derived under the specified readings, but independent bilingual review of the wording is pending. Templates, one-step offsets and a single prompt family limit generalization. This exploratory experiment cannot isolate arithmetic ability from language, option order or candidate-token preferences.

## Reproduce

```bash
python3.11 -m evaluation.thresholds
diff -ru --exclude=raw experiments/thresholds reproduced/thresholds
cmp data/thresholds.jsonl reproduced/thresholds.jsonl
cmp docs/thresholds.js reproduced/thresholds.js
```

For fresh CPU inference, install the [pinned runtime and models](../README.md). Use an empty output directory. The runner checks the weight digest and saves the prompt digest, environment, token counts and logits.

```bash
for model in qwen-q8 qwen-q4 smol-q8; do
  python -m evaluation.run "$model" --thresholds --output "fresh/thresholds/raw/$model.json"
done
python -m evaluation.thresholds --raw fresh/thresholds/raw --output fresh/thresholds --site fresh/thresholds.js --export fresh/thresholds.jsonl
```

Fresh logits can differ across machines. The [recorded runs](thresholds/raw/) support offline replay without model files.
