# Uzbek–English Small Language Model Evaluation

[![Evaluation](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/actions/workflows/evaluation.yml/badge.svg)](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/actions/workflows/evaluation.yml)
[**Open the response atlas**](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/) · [Oʻzbekcha](README.uz.md) · [Browse the dataset](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#dataset) · [Downloads](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/releases/latest) · [Replication results](experiments/replication/summary.md) · [Reproduce](#reproduce-the-report-offline)

**What happens when a model writes `A. True` but A means “Not enough information”?** In a follow-up on 48 new scenarios, two model configurations produced **87 conflicting English replies**. Every one said `A. True`. Those configurations produced zero conflicts in the matched controls. [Inspect a conflicting answer](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f08/en/supported/smol-q8/CAB/1) or [check how the controls were chosen](#did-the-conflicts-recur).

[![Interactive atlas of SmolLM2 responses in English and Uzbek across four arrangements. Each tile opens a prompt, reply and scores.](experiments/atlas.png)](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/)

The generation studies contain **72 original scenarios** in Uzbek and English. Change the evidence while keeping the claim fixed, move the answer letters, and compare the generated reply with the first-token scores. The atlas includes **7,344 replies** across three model configurations and a separate check with 108 longer continuations.

| Cohort | Scenarios | Labeled cases | Arrangements per case | Responses |
|---|---:|---:|---:|---:|
| [Pilot](data/scenarios.tsv) | 24 | 144 | 9 | 3,888 |
| [Replication](data/replication.tsv) | 48 | 288 | 4 | 3,456 |

[**Download 432 cases as JSONL**](https://raw.githubusercontent.com/RahmatullohToirov/uzbek-english-slm-eval/main/data/paired.jsonl) · [Data card](data/README.md) · [Review workflow](data/review.md) · [Examples for unresolved claims](data/witnesses.tsv)

[Uzbek–English NLI on Hugging Face](https://huggingface.co/datasets/RahmatullohToirov/uzbek-english-nli) includes these cases and a separate set of 1,728 speaking-order examples. [Try a puzzle](https://huggingface.co/spaces/RahmatullohToirov/speaking-order) and remove a clue to see when a claim becomes undecidable. The new examples are separate from the 7,344 replies above.

## Do the models distinguish “more than” from “at least”?

The bus carried 30 passengers. “More than 30” is false. “At least 30” is true. We evaluated **256 additional bilingual cases** from 16 numerical situations with below, equal, above and uncertain evidence. On the equality pairs, each configuration got **0 of 16 pairs** fully correct in each language. Individual claims can still be right.

[Inspect the comparison in the dataset tab](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#dataset) · [Download the cases](data/thresholds.jsonl) · [Read the protocol](experiments/thresholds.md) · [See all results](experiments/thresholds/summary.md)

The new experiment adds 2,304 first-token measurements. It uses forced choices and stays separate from the 7,344 generated replies.

## Did the conflicts recur?

The [analysis plan](experiments/replication-plan.md) fixed the new questions and comparison before inference. Each model saw 288 English prompts where A meant insufficient evidence and 288 controls where A meant true or false. We counted a conflict when the letter and the option text in a completed reply disagreed.

- [SmolLM2 360M Q8](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f08/en/supported/smol-q8/CAB/1) produced 27 conflicts across 14 scenarios in the target conditions and zero in the controls.
- [Qwen2.5 0.5B Q4](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f07/en/supported/qwen-q4/BCA/0) produced 60 conflicts across 24 scenarios in the target conditions and zero in the controls.
- [Qwen2.5 0.5B Q8](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#replication/qwen-q8/format) produced no conflicts in either group. It returned 474 recognizable letter–text pairs in 576 English replies.

[![Target minus control conflict rates on the 48 new scenarios](experiments/replication/contrasts.svg)](experiments/replication/summary.md)

SmolLM2 and Qwen Q4 produced conflicts in different row orders. All 87 conflicting replies said `A. True`. No Uzbek replies met the conflict definition, but every Uzbek SmolLM2 reply reached the 24-step cap. Only a completed letter–text pair can register a conflict. The experiment changes all three letter meanings together, so it cannot attribute the effect to A alone. The [replication study](experiments/replication.md) covers the matched comparisons, confidence intervals and limitations.

## Three findings from the original pilot

| Observation | Open the evidence |
|---|---|
| **A letter can contradict its explanation.** SmolLM2 wrote `A. True` even though A meant “Not enough information” and B meant “True”. SmolLM2 produced 18 such conflicts and Qwen Q4 produced 24. Qwen Q8 produced none. | [SmolLM2 example](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f04/en/supported/smol-q8/CAB/1) · [Qwen Q4 example](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f01/en/supported/qwen-q4/BCA/0) |
| **A prefix can be ambiguous.** Of 648 Uzbek replies from SmolLM2, 467 copied the start of the user message exactly until the 24-step limit. In a four-scenario check with 96 steps, 40 of 108 replies ended and none consisted of a single letter. | [Compare both budgets](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#f01/uz/refuted/smol-q8/ABC/0) |
| **The scoring rule changes the result.** Qwen2.5 0.5B Q8 gave zero letter-only replies in English. Crediting a correct letter with its matching option text raised accuracy to 32.9%. | [View expanded scoring](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#overview/qwen-q8/expanded) |

The [generation report](experiments/responses/summary.md) separates format compliance, forced-choice accuracy and complete-response accuracy. The expanded rule and longer-budget check are exploratory analyses added after inspecting outputs. [Scoring details](experiments/responses.md) explain what counts and how paired uncertainty is estimated.

## Experiments

| Study | What changes | Evidence |
|---|---|---|
| 01 · [Paired inference](results/summary.md) | Change the facts, keep the claim fixed and cycle the three options. | [1,296 first-token measurements](results/raw/) |
| 02 · [Letter placement](experiments/layouts.md) | Move the letters independently of the meanings. Compare blank-prompt calibration. | [3,888 prompts and 54 controls](experiments/layouts/summary.md) |
| 03 · [Greedy generation](experiments/responses.md) | Let each model generate from the full vocabulary on the same task prompts. | [Per-prompt replies](experiments/responses/decisions.tsv) · [Budget check](experiments/responses/budget.md) |
| 04 · [Replication](experiments/replication.md) | Repeat a fixed comparison on 48 new scenarios. | [3,456 replies](experiments/replication/decisions.tsv) · [Estimates](experiments/replication/summary.md) |
| 05 · [Numerical boundaries](experiments/thresholds.md) | Keep the amount fixed and vary whether equality counts. | [2,304 measurements](experiments/thresholds/raw/) · [768 decisions](experiments/thresholds/decisions.tsv) |

The first three studies reuse the 24 pilot scenarios. The fourth uses a disjoint set. The fifth uses a separate collection of numerical templates. The paired bootstrap resamples whole scenarios. The examples are synthetic. Their translations and labels await independent bilingual review.

<details>
<summary><strong>Earlier findings on answer order, quantization and language agreement</strong></summary>

Qwen2.5 0.5B Q8 scored 33.3% in English and 34.7% in Uzbek in the original pilot. Yet it chose the same judgment in only **6 of 72** matched cases. After averaging across answer orders, it classified every English claim as supported and 66 Uzbek claims as unknown.

![Predicted labels and accuracy for three model configurations on the same English and Uzbek cases](results/accuracy.svg)

[Move A to the bottom](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) while the answer meanings stay in place. In the original experiment, A was always first. In the follow-up, SmolLM2 ranked A above B and C in 419 of 432 Uzbek prompts where A was on the second or third row. Across all 648 Uzbek arrangements, a bare answer letter ranked first in the full vocabulary just nine times.

![How often the highest-scoring first token was one of A, B or C in English and Uzbek](experiments/layouts/first-tokens.svg)

All 1,296 pilot controls reproduced every saved candidate logit. Subtracting blank scores changed individual judgments, but all six [paired accuracy intervals](experiments/layouts/summary.md) included zero.

## A change of one person

A hall has 30 seats. The claim is that the group is larger than the seating capacity.

| English evidence | Uzbek evidence | Expected | Qwen Q8 · EN | Qwen Q8 · UZ |
|---|---|---|---|---|
| The group has 31 people. | Guruhda 31 kishi bor. | Supported | Supported | Supported |
| The group has 30 people. | Guruhda 30 kishi bor. | Refuted | Supported | Supported |
| The group has at least 25 people. | Guruhda kamida 25 kishi bor. | Unknown | Supported | Supported |

Run `python3 -m evaluation.inspect n02 --prompts` to inspect every input and prediction for this example. The [data card](data/README.md) explains why the last case is unresolved.

## What the pilot found

- **Answer position mattered.** SmolLM2 gave A the highest candidate score in 215 of 216 Uzbek prompts. The correct position was A exactly 72 times. None of the three model configurations kept the same semantic answer across all three rotations for any Uzbek case.
- **High recall for missing evidence can mislead.** Qwen Q8 recognized 22 of 24 unknown cases in Uzbek, but it also labeled 44 of the 48 answerable cases unknown.
- **Quantization changed individual answers.** Qwen Q4 and Q8 disagreed on 7 of 72 Uzbek decisions. The Q4 minus Q8 accuracy difference was −1.4 percentage points with a paired 95% bootstrap interval of −6.9 to +4.2. This pilot cannot establish a reliable accuracy advantage.
- **Prompt lengths differed.** The Qwen tokenizer used an average of 86.9 tokens for English and 168.4 for Uzbek, including translated instructions and choices. [Full measurements](results/summary.md) include CPU time, peak memory, task breakdowns and paired intervals.

These measurements describe a particular set of prompts and checkpoints. They cannot establish general language ability or a free-form hallucination rate.

</details>

## Reproduce the report offline

Python 3.11 or later is sufficient. The saved files include the model hashes, prompt digests, initial scores, generated token IDs and token bytes. Replay checks all 3,888 first-token controls against the previous study and all 108 longer prefixes against the original continuations. A separate [fresh inference audit](experiments/replication.md#audit-results) reproduced all 288 sampled replication replies token for token.

```bash
git clone https://github.com/RahmatullohToirov/uzbek-english-slm-eval.git
cd uzbek-english-slm-eval
python3 -m evaluation.inspect n02
python3 -m evaluation.inspect n09 --language uz --model smol-q8
python3 -m evaluation.corpus
cmp data/paired.jsonl reproduced/paired.jsonl
python3 -m evaluation.report --output reproduced/pilot
diff -ru --exclude=raw results reproduced/pilot
python3 -m evaluation.study
diff -ru --exclude=raw --exclude=tokens.json experiments/layouts reproduced/layouts
python3 -m evaluation.responses
python3 -m evaluation.budget
diff -ru --exclude=raw experiments/responses reproduced/responses
python3 -m evaluation.replication
diff -ru --exclude=raw experiments/replication reproduced/replication
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
python3 -m unittest discover -s tests -v
```

Open `docs/index.html` offline to explore all responses, matched evidence and the original letter scores. No local server or model download is needed.

[GitHub Actions](.github/workflows/evaluation.yml) verifies replay on Python 3.11 and 3.13 and exercises the explorer in Chromium. Timing observations come from the recorded inference run. Replaying them does not benchmark your machine.

## Run the models locally

The reference run used Python 3.11, Apple silicon, four CPU threads and zero GPU layers. Fresh inference requires a C++ toolchain and about 1.55 GB of downloaded weights for the full comparison. The loader verifies SHA-256 checksums before inference. Model files stay outside Git.

| CLI identifier | Upstream checkpoint | Format |
|---|---|---|
| `qwen-q8` | [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | Q8_0 |
| `qwen-q4` | [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | Q4_K_M |
| `smol-q8` | [SmolLM2 360M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f) | Q8_0 |

Start with one model on macOS or Linux. These commands generate responses and reproduce the original three-order pilot. Use a new output path for each run.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
CMAKE_ARGS="-DGGML_METAL=OFF -DGGML_CUDA=OFF -DGGML_NATIVE=OFF" python -m pip install -r requirements-inference.txt
python -m evaluation.models smol-q8
python -m evaluation.generate smol-q8 --output fresh/responses/raw/smol-q8.json
python -m evaluation.responses --input fresh/responses/raw --models smol-q8 --output fresh/responses
python -m evaluation.run smol-q8 --output fresh/raw/smol-q8.json
python -m evaluation.report --input fresh/raw --models smol-q8 --output fresh
```

For the new cohort see [replication inference and cache audit](experiments/replication.md#fresh-inference-and-cache-audit). For the earlier studies see [fresh generation](experiments/responses.md#fresh-inference) and [letter placement](experiments/layouts.md#fresh-inference). To complete the original pilot, run both Qwen configurations and rebuild its report.

```bash
python -m evaluation.models qwen-q8 qwen-q4
python -m evaluation.run qwen-q8 --output fresh/raw/qwen-q8.json
python -m evaluation.run qwen-q4 --output fresh/raw/qwen-q4.json
python -m evaluation.report --input fresh/raw --output fresh
```

## How the experiments fit together

```mermaid
flowchart LR
  A[24 pilot scenarios] --> B[Three evidence variants]
  B --> C[English and Uzbek]
  C --> D[Three meaning orders]
  D --> E[Original ABC scores]
  D --> F[Cross with three letter orders]
  F --> G[Candidate scores and blank controls]
  F --> H[Greedy responses]
  G --> I[Check first-token agreement]
  H --> I
  E --> J[Paired scenario analysis]
  I --> J
  K[48 new scenarios] --> L[Four matched arrangements]
  L --> M[Compare targets and controls]
  I --> M
  M --> J
```

<details>
<summary><strong>Prompt construction, scoring and cache audit</strong></summary>

The task follows the three-way inference framing used in [XNLI](https://aclanthology.org/D18-1269/). This project supplies its own examples. The [study of option order by Pezeshkpour and Hruschka](https://aclanthology.org/2024.findings-naacl.130/) motivates reporting answer-order sensitivity.

1. **Change the evidence.** Keep the claim and context fixed. Present a single continuation that supports the claim, refutes it or leaves it unresolved. Skills cover lookup, quantity, ordering and rule application.
2. **Rotate the options.** Cycle the three meanings through A, B and C. Each meaning occupies each position once. The other three meaning permutations are untested. The follow-up varies the displayed letter order independently. Both models receive the same explicit ChatML structure, with instructions and options in the task language.
3. **Score the candidate letters.** At the first assistant position, read the logits for the three single-token letters. Remap them to meanings before averaging across rotations. The highest mean wins. Exact ties count as incorrect. This procedure measures preference among three candidates. It does not test whether unconstrained generation would begin with a letter.
4. **Check consistency.** Report both the fixed-order result and the average-logit decision. The stability metric requires identical meanings in all three rotations. A complete scenario requires three correct evidence judgments.
5. **Keep cases paired.** Resample scenario IDs 5,000 times with seed 42. Keep translations, evidence variants and model comparisons together. The intervals describe sensitivity to this small scenario mix. They exclude uncertainty from translations, prompt design and hardware.

The [inference runner](evaluation/run.py) reuses the common prompt prefix within each case. The [cache audit](evaluation/audit.py) reruns rotations from an empty context with identical batch boundaries. The reference audit found zero difference in the three candidate logits for all 396 prompts checked. This included 252 SmolLM2 prompts covering every Uzbek case and 72 bilingual prompts per Qwen configuration. Fresh runs on different hardware can produce slightly different logits.

```bash
python -m evaluation.audit smol-q8 --all-uz
python -m evaluation.audit qwen-q8
python -m evaluation.audit qwen-q4
```

</details>

## Contributing and citation

The next research priority is [independent bilingual review](data/review.md) of the translations and provisional labels. Other useful extensions include new scenarios written without access to model predictions and alternative prompts tested on unseen examples. [Contribution guidelines](CONTRIBUTING.md) explain how to document ambiguous cases.

The [MIT license](LICENSE) covers the original code and data. Upstream weights retain their own licenses. The atlas uses [Space Grotesk](https://fontsource.org/fonts/space-grotesk) and [IBM Plex Mono](https://fontsource.org/fonts/ibm-plex-mono) with [bundled SIL Open Font Licenses](docs/fonts/). Cite the benchmark using [CITATION.cff](CITATION.cff) and include the Git revision and model file identifiers.
