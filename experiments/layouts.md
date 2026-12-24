# Does A win because it comes first?

[Try the experiment](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) · [All measurements](layouts/summary.md) · [Case decisions](layouts/cases.tsv) · [Prompt diagnostics](layouts/prompts.tsv)

In the original [three-order pilot](../results/summary.md), SmolLM2 gave A the highest score among A, B and C on 215 of 216 Uzbek prompts. The text assigned to A changed, but A always occupied the first row. This follow-up moves the letter independently of the meaning.

The [generation follow-up](responses.md) decodes these same prompts and compares the first token with each complete response.

## One example

A hall has 30 seats and the group has 30 people. The claim says that the group is larger than the seating capacity. The evidence refutes it. Here are the three Uzbek arrangements with the meaning order held fixed.

| First row | Second row | Third row | SmolLM2's best letter | Selected meaning |
|---|---|---|---|---|
| A. Toʻgʻri | B. Notoʻgʻri | C. Maʼlumot yetarli emas | [A](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/ABC/0) | Supported |
| B. Toʻgʻri | C. Notoʻgʻri | A. Maʼlumot yetarli emas | [A](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) | Unknown |
| C. Toʻgʻri | A. Notoʻgʻri | B. Maʼlumot yetarli emas | [A](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/CAB/0) | Refuted |

The same letter produces three different judgments, only one of them correct. In all three arrangements, the highest-scoring token across the entire vocabulary was `Ma`.

## Design

1. **Cross two changes.** The meanings rotate through three cyclic orders. Independently, the letter sequence rotates through ABC, BCA and CAB. Every combination of meaning, letter and row occurs exactly once per case. The system instruction always names the letters in ABC order.
2. **Keep controls.** Each model sees 72 cases per language across nine arrangements. The three ABC arrangements per case reuse the pilot's exact wording and batch boundaries. Replay compares the original token counts and raw logits against every ABC control.
3. **Separate outcomes.** Within each prompt the candidate scores remain in A, B, C token order. The scorer finds the winning letter, locates its displayed row and reads the meaning in that row. If two candidates tie for first place, neither receives credit. For BCA and CAB we can distinguish picking A from picking the first row.
4. **Check the full vocabulary.** We save the global argmax token ID and log normalizer for the same model state. The candidate probability mass is the sum of exp(logit − log normalizer) over the three exact letter tokens. In the explorer the three bars condition on these tokens. The separate vocabulary readout includes all tokens, including those that might start an explanation or whitespace.
5. **Compare scoring rules.** For each language and arrangement, replace both the facts and claim with `...` and score this blank prompt once per model. Subtract each corresponding blank letter logit from the observed logit, map to meanings, then average across all nine prompts. This is equivalent for ranking to averaging log probability ratios. Compare with the unadjusted average using the same nine prompts.

The design draws on [Zheng et al. on answer identifiers](https://arxiv.org/abs/2309.03882) and [Zhao et al. on contextual calibration](https://proceedings.mlr.press/v139/zhao21c.html). The specific crossed prompts and matched blank baseline are implemented in this repository. The blank baseline uses no task labels, training or external examples.

## What can we conclude?

SmolLM2 ranked A above B and C on **419 of 432** Uzbek prompts with A away from the first row. It ranked the first row highest in the remaining 13. Across all nine arrangements, 62 of 72 Uzbek cases had the same winning letter. None had the same winning meaning every time.

There is an important qualification. Across all 648 Uzbek prompts, SmolLM2's highest-scoring first token was a bare answer letter just **9 times**. The other 639 began with the token `Ma` (ID 26476). The prefix is compatible with the Uzbek wording of the unknown option. It does not establish what a complete answer would say. In English the same model ranked a bare answer letter first on all 648 prompts.

Qwen Q8 showed a different pattern. With BCA on Uzbek prompts it ranked B highest among the letters 197 of 216 times. With CAB, B moved to the last row and won all 216 comparisons. Across all arrangements a bare letter was the top vocabulary token in 515 of 648 prompts.

Subtracting blank scores changed 52 of the 72 English SmolLM2 judgments. Its accuracy rose by only 1.4 percentage points. The [report](layouts/summary.md) gives all models, including cases where calibration reduces accuracy. The intervals resample 24 whole scenarios, preserving both language versions and every related variant. They do not capture uncertainty about translation quality or prompt design.

This follow-up was designed after inspecting the pilot. Its 3,888 task presentations include the 1,296 ABC controls. The 54 blank measurements are additional. All use the same 24 scenarios. Rearranged letter lists may themselves be unfamiliar, and the unchanged instruction leaves an alternative explanation for a letter preference. This experiment measures behavior under these templates. It does not identify the underlying cause or measure unrestricted generation.

## Rebuild from saved scores

Run in the repository root with Python 3.11 or newer. No downloads are required.

```bash
python3 -m evaluation.study --output reproduced/layouts
diff -ru --exclude=raw --exclude=tokens.json experiments/layouts reproduced/layouts
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
```

Open `docs/index.html` locally to inspect the saved scores. [The raw files](layouts/raw/) include the model hash, protocol digest, environment, answer token IDs and all matched blank scores. A task key contains the scenario ID, language, evidence label, zero-based meaning rotation and letter order. The [token map](layouts/tokens.json) decodes the observed vocabulary IDs with the corresponding checkpoint.

## Fresh inference

After [installing the runtime and downloading the models](../README.md#run-the-models-locally), run the following commands. Allow several minutes on CPU.

```bash
python -m evaluation.layouts smol-q8 --output fresh/layouts/raw/smol-q8.json
python -m evaluation.layouts qwen-q8 --output fresh/layouts/raw/qwen-q8.json
python -m evaluation.layouts qwen-q4 --output fresh/layouts/raw/qwen-q4.json
python -m evaluation.study --input fresh/layouts/raw --output fresh/layouts
python -m evaluation.tokens --input fresh/layouts/raw --output fresh/layouts/tokens.json
```

An explicit `--input` permits small differences between machines by skipping the comparison against the published Apple silicon control scores. Dataset, prompt and checkpoint checks still apply. To evaluate just one checkpoint, pass its identifier to `--models` in the study command. The token-map command expects all three files.
