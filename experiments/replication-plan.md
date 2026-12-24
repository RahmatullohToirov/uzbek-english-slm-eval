# Replication plan · Letter and option disagreements

This plan freezes the new questions and analysis before running the three checkpoints on them. It is an internal research record, without independent registration. The original [pilot](responses.md) informed both the question and the selection of arrangements.

## Sample and measurements

Use every row of [replication.tsv](../data/replication.tsv), with 48 new scenarios, 12 per skill. For each scenario use all three evidence variants in both languages and all four arrangements below. Keep the 24 earlier scenarios separate. There is no tuning split. Do not select examples based on output quality, stop early or pool the two cohorts.

Use the same task-language instructions, ChatML messages, model files and greedy 24-step rule as the original [generation study](responses.md). Share one token prefix across the four arrangements of each case. The pilot reused one prefix per letter order, so numerical identity across batching schemes is not assumed. Archive first-step candidate logits and the full-vocabulary log normalizer, output token IDs, end IDs and byte pieces. Analyze only complete runs with 1,152 replies per model.

| Displayed letters | Meaning order, top to bottom | A means | Group |
|---|---|---|---|
| BCA | True, False, Unknown | Unknown | Target |
| CAB | True, False, Unknown | False | Control |
| BCA | False, Unknown, True | True | Control |
| CAB | False, Unknown, True | Unknown | Target |

Unknown abbreviates “Not enough information”. The targets preserve the same mapping of all three letters to meanings while changing row order. Both controls change that mapping. This design cannot isolate the effect of the meaning of A from the other letters.

## Primary question

Does the pilot pattern recur on new English examples? For each model separately, compute the fraction of **all** responses that are conflicting letter–text pairs in the two target cells minus that fraction in the two control cells. A conflict is a completed reply matching the existing `pattern` rule in [responses.py](../evaluation/responses.py) whose option text disagrees with the displayed letter. Count every other reply, including a cap or an unrecognized string, as a non-event. Also show each of the four cell counts and how many conflicts have the exact text `A. True`.

The directional prediction is a positive difference for SmolLM2 Q8 and Qwen Q4. Qwen Q8 had zero pilot conflicts and is a comparison with no directional prediction. Report the observed signs and paired 95% percentile intervals. Average across all six target and all six control replies per scenario and resample 48 complete scenario IDs with replacement 5,000 times using seed 42. Report differences in percentage points. Do not treat repeated prompts as independent trials or interpret an all-zero interval as proof of absence.

## Secondary analyses and limits

Repeat the same comparisons for Uzbek. Report letter-only compliance, forced, strict, literal and expanded accuracy using the existing parser. Historical comparisons must restrict the pilot to the same four arrangements. Preserve unexpected results and describe later analyses as exploratory. These synthetic translations and labels are provisional. An independent review is still needed.

## Frozen inputs

- Dataset SHA-256 `4800296d212345670d2c7179ed64a4f7eb9fb4b7bb0d3ab99d3fafb1570b8349`
- [Prompt protocol](../evaluation/replicate.py) SHA-256 `448c10eb72395ae4e62621038314bb6a6f40819006c024a652b179a9b37d86ee`
- [Witness examples](../data/witnesses.tsv) are for reviewing unresolved labels and never enter the prompts.
