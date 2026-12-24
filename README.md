# Uzbek–English Small Language Model Evaluation

[![Evaluation](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/actions/workflows/evaluation.yml/badge.svg)](https://github.com/RahmatullohToirov/uzbek-english-slm-eval/actions/workflows/evaluation.yml)
[**Try the answer order explorer**](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/) · [Oʻzbekcha](README.uz.md) · [Data card](data/README.md) · [Pilot results](results/summary.md) · [Follow-up study](experiments/layouts.md)

**Can two languages get similar accuracy for completely different reasons?** In this pilot, Qwen2.5 0.5B Q8 scored 33.3% in English and 34.7% in Uzbek. Yet it chose the same judgment in just **6 of 72** matched cases. After averaging across answer orders, it classified every English claim as supported and 66 Uzbek claims as unknown.

![Predicted labels and accuracy for three model configurations on the same English and Uzbek cases](results/accuracy.svg)

The benchmark tests whether a small language model follows changing evidence. Each of 24 original scenarios has one claim, three evidence variants and two languages. Each case is presented in three answer orders. Across three model configurations this yields **1,296 scored prompts**, with 24 scenario groups as the units of the paired analysis.

## Is it the letter A or the first row?

[Move A to the bottom](https://rahmatullohtoirov.github.io/uzbek-english-slm-eval/#n02/uz/refuted/smol-q8/BCA/0) while the answer meanings stay in place. In the original experiment, A was always first. The follow-up independently rotates letters and meanings, giving nine arrangements of every case.

SmolLM2 ranked A above B and C in **419 of 432 Uzbek prompts** where A was on the second or third row. But when we checked the full vocabulary across all 648 Uzbek prompts, a bare answer letter ranked first just **9 times**. The other 639 had `Ma` as the highest-scoring token. A prefix alone cannot establish the full response.

![How often the highest-scoring first token was one of A, B or C in English and Uzbek](experiments/layouts/first-tokens.svg)

The [new study](experiments/layouts.md) includes 3,888 task presentations, of which 1,296 are exact pilot controls, and 54 blank prompts for calibration. The controls reproduced every saved candidate logit. Subtracting the blank scores changed individual judgments, but all six [paired accuracy intervals](experiments/layouts/summary.md) included zero.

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

These are failures under one constrained scoring protocol. The results cannot establish general model capability, language proficiency or a free-form hallucination rate. The pilot uses synthetic, AI-assisted examples and provisional labels pending independent bilingual review.

## Reproduce the report offline

Python 3.11 or later is sufficient. The saved score files contain three first-token logits per prompt, model file hashes, a protocol digest and measurements. Replay checks the identifiers, complete case coverage, distinct letter tokens and finite scores.

```bash
git clone https://github.com/RahmatullohToirov/uzbek-english-slm-eval.git
cd uzbek-english-slm-eval
python3 -m evaluation.inspect n02
python3 -m evaluation.report --output reproduced/pilot
diff -ru --exclude=raw results reproduced/pilot
python3 -m evaluation.study
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
python3 -m unittest discover -s tests -v
```

Open `docs/index.html` offline to explore the saved scores. The [follow-up protocol](experiments/layouts.md#fresh-inference) includes separate commands for fresh runs. The pilot’s [per-case table](results/decisions.tsv) and [raw logits](results/raw/) remain available.

[GitHub Actions](.github/workflows/evaluation.yml) verifies replay on Python 3.11 and 3.13 and exercises the explorer in Chromium. Timing observations come from the recorded inference run. Replaying them does not benchmark your machine.

## Run the models locally

The reference run used Python 3.11, Apple silicon, four CPU threads and zero GPU layers. Fresh inference requires a C++ toolchain and about 1.55 GB of downloaded weights for the full comparison. The loader verifies SHA-256 checksums before inference. Model files stay outside Git.

| CLI identifier | Upstream checkpoint | Format |
|---|---|---|
| `qwen-q8` | [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | Q8_0 |
| `qwen-q4` | [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) | Q4_K_M |
| `smol-q8` | [SmolLM2 360M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f) | Q8_0 |

Start with one model on macOS or Linux. Use a new output path for each run.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
CMAKE_ARGS="-DGGML_METAL=OFF -DGGML_CUDA=OFF -DGGML_NATIVE=OFF" python -m pip install -r requirements-inference.txt
python -m evaluation.models smol-q8
python -m evaluation.run smol-q8 --output fresh/raw/smol-q8.json
python -m evaluation.report --input fresh/raw --models smol-q8 --output fresh
```

To complete the comparison, run both Qwen configurations and rebuild the report.

```bash
python -m evaluation.models qwen-q8 qwen-q4
python -m evaluation.run qwen-q8 --output fresh/raw/qwen-q8.json
python -m evaluation.run qwen-q4 --output fresh/raw/qwen-q4.json
python -m evaluation.report --input fresh/raw --output fresh
```

## How the original pilot works

```mermaid
flowchart LR
  A[24 scenarios] --> B[Three evidence variants]
  B --> C[English and Uzbek]
  C --> D[Rotate three choices]
  D --> E[Score A, B and C]
  E --> F[Map letters to meanings]
  F --> G[Average logits per case]
  G --> H[Compare matched scenarios]
```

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

## Contributing and citation

The highest priorities are independent review of the Uzbek translations, new scenarios written without access to model predictions and alternative prompts evaluated on a held-out set. [Contribution guidelines](CONTRIBUTING.md) explain how to document ambiguous cases.

The [MIT license](LICENSE) covers the original code and data. Upstream weights retain their own licenses. Cite the benchmark using [CITATION.cff](CITATION.cff) and include the Git revision and model file identifiers.
