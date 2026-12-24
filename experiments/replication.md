# Replicating the letter–text conflict

[View the new responses](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#replication/smol-q8/format) · [Protocol fixed before inference](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/blob/68b9e2fc4244dab5d8b9ee768034375ce63cd7b4/experiments/replication-plan.md) · [All estimates](replication/summary.md) · [Raw runs](replication/raw/)

In the [original experiment](responses.md), 42 English responses gave a letter and then contradicted that letter with their text. Every conflict was exactly `A. True`. In every affected prompt, A meant “Not enough information”. This pattern was discovered by inspecting outputs. The follow-up asks whether that association recurs on a separate set of scenarios.

## What changed

We wrote 48 additional scenarios, each in English and Uzbek. We froze the data, checkpoint selection, parser and [analysis plan](replication-plan.md) in Git before running inference. This is an internal record of the design. The new scenarios were written with the pilot findings in mind, and the plan was not independently registered.

A model receives one passage and one claim per prompt. We cross two orders of the letters with two orders of the meanings. The three rows below show exactly what each English prompt displays.

| Option row | BCA 0 · target | CAB 0 · control | BCA 1 · control | CAB 1 · target |
|---|---|---|---|---|
| First | B. True | C. True | B. False | C. False |
| Second | C. False | A. False | C. Not enough information | A. Not enough information |
| Third | A. Not enough information | B. Not enough information | A. True | B. True |

A conflict requires a **completed** output with an uppercase letter, a period and space, then an option phrase that belongs to another letter. For instance, `A. True` is consistent with BCA 1 and inconsistent with the other three arrangements. Even in the two target arrangements, the same output can have different implications for the claim. We count letter–text consistency separately from correctness against the evidence.

Each language contributes 48 scenarios × 3 evidence variants × 4 arrangements, or 576 prompts per model. Both target and control groups contain 288 prompts. The historical comparison in the [results](replication/summary.md) uses just these four cells from the nine-cell pilot. Its denominator is therefore 144 per group.

The [scenario-level table](replication/scenarios.tsv) contains one row per model, language and new scenario. Each count is out of six prompts. Subtract the two counts, divide by six and average across scenario IDs to recover the rate difference. Keep target and control counts on the same row when resampling.

## Interpretation

Both directional predictions held on this cohort. SmolLM2’s English target minus control difference was +9.4 percentage points (95% paired interval +4.9 to +14.2). For Qwen Q4 it was +20.8 points (+14.2 to +27.4). All 27 SmolLM2 conflicts occurred in CAB 1 and all 60 Qwen Q4 conflicts in BCA 0. All 87 were exactly `A. True`. Qwen Q8 had no conflicts in this sample. These intervals describe sensitivity to the 48 scenarios, without adjustment for multiple comparisons.

[Inspect scenario f08](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f08/en/supported/smol-q8/CAB/1). Route 8 ends at Garden Station, away from the port. The claim says it does not end at the port. The supplied evidence supports the claim. The answer text `True` agrees with that evidence, while A names the unresolved option.

A zero conflict count may indicate that the model never produced a parseable letter and phrase. For example, every Uzbek SmolLM2 response in the replication reached the 24-step cap. None of those unfinished replies was eligible to count as a conflict. Compare the [format and accuracy results](replication/summary.md#response-quality) before interpreting differences across languages.

The two targets move all three meanings together. These results cannot separate the effects of one letter from the other two, establish why a model made an error, or quantify general proficiency in either language.

## Replay from saved outputs

From the repository root, use Python 3.11 or later. No model downloads are needed for these steps.

```bash
python3 -m evaluation.corpus
cmp data/paired.jsonl reproduced/paired.jsonl
python3 -m evaluation.replication
diff -ru --exclude=raw experiments/replication reproduced/replication
python3 -m evaluation.inspect f08 --language en --model smol-q8 --prompts
```

The validator checks the checkpoint checksum recorded by the runner, prompt digest, vocabulary and stop IDs, token ranges, first-step probabilities and coverage of the complete grid. Replay reconstructs text from token bytes and compares results with the original pilot on matched arrangements. The [decision table](replication/decisions.tsv) uses the [same schema as the pilot](responses.md#replay-without-model-weights).

## Fresh inference and cache audit

Use the [inference environment](../README.md#run-the-models-locally) and choose unused output paths. The three GGUF files are pinned by repository revision and SHA-256. The reference runs use four CPU threads, zero GPU layers, a 384-token context and greedy decoding for up to 24 steps.

```bash
python -m evaluation.models smol-q8 qwen-q4 qwen-q8
for model in smol-q8 qwen-q4 qwen-q8; do
  python -m evaluation.replicate "$model" --output "fresh/replication/raw/$model.json"
  python -m evaluation.verify_generation "$model" --input fresh/replication/raw
done
python -m evaluation.replication --input fresh/replication/raw --output fresh/replication
```

For one configuration, use the corresponding identifier and pass `--models smol-q8` to the reporting command for a SmolLM2-only run. Fresh inference can vary across hardware. The historical comparison always uses the published pilot as reference.

The generation runner shares a common prefix across the four arrangements of each case. The additional [cache audit](../evaluation/verify_generation.py) recomputes the prefix from an empty context for each selected prompt, preserving batch boundaries. It uses the runtime’s greedy sampler instead of the runner’s NumPy maximum. The audit selects one arrangement and one label per scenario in both languages, crossing each label with every arrangement once per skill. It checks the three initial letter logits within 0.0001 and every token ID, including any stop token. This is an implementation check on a balanced subset, separate from the planned statistical analysis.

### Audit results

All 288 selected generation sequences matched token for token on the reference machine. The maximum absolute difference in the three initial letter logits was zero for every configuration.

| Configuration | English matched | Uzbek matched | Maximum logit difference |
|---|---:|---:|---:|
| SmolLM2 Q8 | 48/48 | 48/48 | 0 |
| Qwen2.5 Q4 | 48/48 | 48/48 | 0 |
| Qwen2.5 Q8 | 48/48 | 48/48 | 0 |
