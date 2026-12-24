# Contributing

## Review an example

Start with a scenario ID from [the data](data/scenarios.tsv). Compare the two translations and check whether a change in quantity, scope, negation or timing affects the intended label. Run `python3 -m evaluation.inspect n02 --prompts` to see an example of the actual inputs. For independent annotation, hide the expected labels and all model decisions before giving examples to reviewers.

A useful correction identifies the scenario, language and wording, explains the alternate reading and proposes a minimal edit. When evidence is insufficient, supply two concrete situations that fit the facts but give opposite answers. When the claim is refuted, identify the contradiction.

## Add a scenario or model

- Write both translations before examining predictions. Keep the claim fixed within a language. Use a single continuation per evidence condition. Avoid personal details and material copied from other benchmarks.
- Use a new letter and two-digit combination for each scenario. Keep all translations and evidence variants in one partition. When extending the pilot, update coverage tests and regenerate reference scores for changed inputs.
- For a new model, specify a public source, immutable revision, checksum, runtime settings and compatible chat template. Check that A, B and C each encode to one distinct token in the intended response position. Keep model weights and environment files out of Git.
- Report any prompt tuning or previous exposure to these questions. Compare the same cases and include failure cases. Keep independent evaluation examples separate from development data.

## Change a scoring rule

Keep the reference scores reproducible. Describe any new acceptance rule, give at least one positive example and one counterexample, and say whether you defined it before or after reading the replies. Include exact letter and full-response results separately. Add tests for both languages, changed letter orders and unfinished answers. The [generation protocol](experiments/responses.md) defines the current rules.

## Local checks

From a clean checkout with Python 3.11 or later, run the following commands.

```bash
python3 -m unittest discover -s tests -v
python3 -m evaluation.report --output reproduced/pilot
diff -ru --exclude=raw results reproduced/pilot
python3 -m evaluation.study
diff -ru --exclude=raw --exclude=tokens.json experiments/layouts reproduced/layouts
python3 -m evaluation.responses
python3 -m evaluation.budget
diff -ru --exclude=raw experiments/responses reproduced/responses
python3 -m evaluation.explorer --output reproduced/data.js
cmp docs/data.js reproduced/data.js
```

The optional [explorer check](tests/browser_explorer.py) loads the local HTML, switches models, language, evidence and arrangement, then verifies the selected cells and link state. It runs at four screen widths.

```bash
python3 -m pip install playwright==1.50.0
python3 -m playwright install chromium --only-shell
python3 tests/browser_explorer.py
```

Style checks use `ruff==0.14.10`. Run `ruff check evaluation tests` and `ruff format --check evaluation tests`. See the [inference guide](README.md#run-the-models-locally) to generate fresh model measurements.
