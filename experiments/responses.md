# Does the first token predict the whole answer?

[Response atlas](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/) · [Scores](responses/summary.md) · [Decisions](responses/decisions.tsv) · [Budget check](responses/budget.md) · [Raw tokens](responses/raw/)

The [letter-placement experiment](layouts.md) found that SmolLM2 started 639 of 648 Uzbek prompts with the token `Ma`. It could have continued with the option `Maʼlumot yetarli emas` or copied the facts starting with `Maʼlumot:`. We ran the same prompts through greedy decoding to distinguish those possibilities.

## One answer, two readings

[Open the library example](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f04/en/supported/smol-q8/CAB/1). The claim says that the north door was locked at noon. The facts explicitly say it was locked. With the choices in this order, SmolLM2 returned `A. True`.

```text
C. False
A. Not enough information
B. True
```

The letter points to insufficient evidence. The word asserts that the claim is true. Reading just the letter gives one judgment and reading just the word gives another. We flag the conflict and give neither interpretation credit under any whole-response rule.

All 18 SmolLM2 conflicts in English occurred in this arrangement, among 72 prompts. Qwen2.5 0.5B Q4 produced 24 more conflicts in [a different arrangement](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f01/en/supported/qwen-q4/BCA/0). The letters moved, but the mapping remained identical in both arrangements. A meant insufficient evidence, B meant true and C meant false. All 42 conflicting replies were exactly `A. True`. The Q8 configuration of Qwen had no such conflicts. The [breakdown by meaning](responses/summary.md#where-did-english-conflicts-occur) pools three row orders per mapping.

This pattern was identified after examining the outputs. Repeated prompts share scenarios, so 42 replies do not represent 42 independent examples. Testing the pattern on new examples would require fixing the rule and arrangement in advance.

## Matched generation

1. Start from the same 24 scenarios, two languages, three evidence conditions and nine arrangements as the letter-placement study. Exclude its blank calibration prompts. Three configurations yield 3,888 generated responses to 1,296 unique inputs.
2. Use the same [ChatML messages](../evaluation/tasks.py), CPU settings and prompt batching. Each run reuses the common prefix across three meaning orders. The inference script checks the checkpoint hash and context budget.
3. Select the maximum logit over the entire vocabulary at every step. Break exact ties by lowest token ID. Use no grammar, sampling, stop strings or repetition penalty. Stop on any token marked as end-of-generation by the loaded vocabulary or after 24 decoding steps. An end token at step 24 counts as completed.
4. For the committed runs, replay checks the first generated ID, prompt length and all three initial letter logits against the earlier study for every arrangement. It also checks the vocabulary size, letter IDs, model hash, prompt digest, unique keys and complete coverage. These checks validate the recorded controls. Independently verifying later greedy choices requires fresh inference.
5. Decode by concatenating token bytes before converting to UTF-8. A truncated code point is displayed with a replacement character. Raw bytes and token IDs are retained. Content length excludes the terminal token.

## Scoring

| Rule | Decision |
|---|---|
| Forced | Choose the unique highest-scoring first token among A, B and C. Ties fail. |
| Strict | Require a completed reply containing just the correct uppercase letter after trimming whitespace. |
| Literal | Also accept a completed reply consisting solely of the correct option text in the prompt language. |
| Expanded, exploratory | Also accept a completed correct letter, period, space and its matching option text, such as `B. True` in the example above. |

For phrases we normalize Unicode to NFC, case-fold, collapse whitespace and map Uzbek apostrophe variants to an ASCII apostrophe. We preserve punctuation. For example, `True.` fails the literal rule. No partial credit is awarded. The denominator is always 648 prompts per model and language. Forced accuracy here applies to each individual prompt. The original pilot [pooled logits across rotations](../results/summary.md) before classifying each case.

**Exploratory diagnostics.** After reading the generated responses, we separated letter-plus-text pairs into aligned and conflicting answers. An aligned pair can still name an incorrect option. We also flag unfinished nonempty replies that copy an exact prefix of the user message. The atlas calls these echoes. This definition misses paraphrases, partial-token matches and nearly identical copies. We report the expanded score separately so readers can see how much the parser matters.

**Paired comparisons.** Average within each scenario over all 27 prompt variants in one language. Resample 24 whole scenario IDs with replacement 5,000 times with seed 42, keeping the methods paired. Report the 2.5th and 97.5th percentiles of mean differences in percentage points. For a stricter consistency check we count how often all three evidence conditions are correct at the same arrangement. The resulting 216 triples share only 24 scenarios.

## What happens with a larger budget?

For a post hoc check, we selected the first scenario ID in each skill, kept every Uzbek evidence variant and arrangement, and reran SmolLM2 Q8 with 96 steps. The 108 longer runs matched every token ID and byte from the 24-step runs through the original stopping point. Forty reached an end token, and none completed with a single letter. The [paired results](responses/budget.md) apply only to this subset. In the [parcel example](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f01/uz/refuted/smol-q8/ABC/0), expand **Compare with 96 steps** to read both replies.

A fixed token budget gives different amounts of text to different tokenizers and languages. One prompt template, greedy decoding and strict text matching also limit interpretation. These synthetic, AI-assisted cases need independent bilingual review. A formatting failure alone says little about reasoning ability.

## Replay without model weights

From the repository root, use Python 3.11 or later.

```bash
python3 -m evaluation.responses --output reproduced/responses
python3 -m evaluation.budget --output reproduced/responses
diff -ru --exclude=raw experiments/responses reproduced/responses
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
```

Each [raw file](responses/raw/) stores model and decoding metadata, base64-encoded token pieces and per-prompt records. Keys are `[scenario, language, gold, rotation, layout]`. Rotation is zero-based. The [decision table](responses/decisions.tsv) has one row per prompt. Read it using the TSV dialect, then parse the JSON string in `response_json` to recover whitespace.

```python
import csv
import json

with open("experiments/responses/decisions.tsv", encoding="utf-8", newline="") as source:
    for row in csv.DictReader(source, delimiter="\t"):
        if row["detail"] == "conflict":
            print(row["model"], row["scenario"], row["layout"], json.loads(row["response_json"]))
```

## Fresh inference

Follow the [local setup](../README.md#run-the-models-locally) first. These commands use new files to protect the reference runs.

```bash
python -m evaluation.models smol-q8 qwen-q8 qwen-q4
for model in smol-q8 qwen-q8 qwen-q4; do
  python -m evaluation.generate "$model" --output "fresh/responses/raw/$model.json"
done
python -m evaluation.responses --input fresh/responses/raw --output fresh/responses
python -m evaluation.budget --generate fresh/responses/raw/extended/smol-q8.json
python -m evaluation.budget --input fresh/responses/raw --output fresh/responses
```

Fresh replay with `--input` skips comparison against the reference machine's first-token logits. The budget check still requires matching prefixes between your two runs. For a single model, pass its identifier to `evaluation.generate` and use `--models smol-q8` with `evaluation.responses` for a SmolLM2-only report. Small floating-point differences across systems can change a greedy continuation.
