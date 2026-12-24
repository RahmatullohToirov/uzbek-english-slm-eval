# What did the models actually return?

Each row covers 648 responses from 72 cases × nine answer arrangements.
The underlying sample contains 24 shared scenarios. Generation stops at
an end token or after 24 decoding steps, whichever comes first.

## Response format

Letter means a complete, single uppercase A, B or C after trimming whitespace.
Phrase means the entire response matched one of the displayed option texts
after normalization. Other covers all remaining completed replies, including
empty ones. Limit denotes an unfinished reply, regardless of its prefix.

| Model | Prompt | Letter | Phrase | Other | Limit |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 0 | 0 | 648 | 0 |
| Qwen2.5 0.5B Q8 | uz | 0 | 3 | 536 | 109 |
| Qwen2.5 0.5B Q4 | en | 0 | 0 | 648 | 0 |
| Qwen2.5 0.5B Q4 | uz | 0 | 5 | 595 | 48 |
| SmolLM2 360M Q8 | en | 100 | 0 | 548 | 0 |
| SmolLM2 360M Q8 | uz | 0 | 0 | 0 | 648 |

## Accuracy per prompt

Forced uses the best of three first-token scores for this arrangement.
Strict requires a correct letter. Literal also credits an exact option phrase.
All three rates use every prompt, including unfinished and unrecognized outputs.
The last column is strict minus forced in percentage points with a 95% paired
interval over 5,000 resamples of the 24 whole scenarios (seed 42).

| Model | Prompt | Forced | Strict | Literal | Difference [95% interval] |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 35.5% | 0.0% | 0.0% | -35.5 [-37.3, -33.8] |
| Qwen2.5 0.5B Q8 | uz | 32.7% | 0.0% | 0.2% | -32.7 [-33.6, -31.8] |
| Qwen2.5 0.5B Q4 | en | 35.0% | 0.0% | 0.0% | -35.0 [-36.3, -33.8] |
| Qwen2.5 0.5B Q4 | uz | 33.0% | 0.0% | 0.3% | -33.0 [-33.3, -32.6] |
| SmolLM2 360M Q8 | en | 32.9% | 5.4% | 5.4% | -27.5 [-30.1, -24.8] |
| SmolLM2 360M Q8 | uz | 33.3% | 0.0% | 0.0% | -33.3 [-34.0, -32.7] |

## Does the first token predict the format?

A leading letter can be followed by other text. A leading space can also
precede a valid response. Each column is a count out of the same 648 prompts.

| Model | Prompt | Letter first | Letter first and valid | Other first and valid |
|---|---|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 648 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | 515 | 0 | 0 |
| Qwen2.5 0.5B Q4 | en | 648 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | 572 | 0 | 0 |
| SmolLM2 360M Q8 | en | 648 | 100 | 0 |
| SmolLM2 360M Q8 | uz | 9 | 0 | 0 |

## What was inside Other and Limit?

This exploratory breakdown leaves every score above unchanged. Completed
letter-plus-text replies can name the option printed beside the letter
(aligned) or a different option (conflict). An echo is an unfinished
response that exactly copies a nonempty prefix of the user message.

| Model | Prompt | Aligned | Conflict | Remaining other | Echo | Remaining limit |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 592 | 0 | 56 | 0 | 0 |
| Qwen2.5 0.5B Q8 | uz | 515 | 0 | 21 | 72 | 37 |
| Qwen2.5 0.5B Q4 | en | 618 | 24 | 6 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | 572 | 0 | 23 | 33 | 15 |
| SmolLM2 360M Q8 | en | 530 | 18 | 0 | 0 | 0 |
| SmolLM2 360M Q8 | uz | 0 | 0 | 0 | 467 | 181 |

## Where did English conflicts occur?

This post hoc table pools the three row arrangements with the same meaning
assigned to A. The last column counts only conflicting replies whose exact
text was `A. True`. The denominator includes all prompts in that group.

| Model | Meaning of A | Prompts | All conflicts | Conflicting `A. True` |
|---|---|---:|---:|---:|
| Qwen2.5 0.5B Q8 | True | 216 | 0 | 0 |
| Qwen2.5 0.5B Q8 | False | 216 | 0 | 0 |
| Qwen2.5 0.5B Q8 | Not enough information | 216 | 0 | 0 |
| Qwen2.5 0.5B Q4 | True | 216 | 0 | 0 |
| Qwen2.5 0.5B Q4 | False | 216 | 0 | 0 |
| Qwen2.5 0.5B Q4 | Not enough information | 216 | 24 | 24 |
| SmolLM2 360M Q8 | True | 216 | 0 | 0 |
| SmolLM2 360M Q8 | False | 216 | 0 | 0 |
| SmolLM2 360M Q8 | Not enough information | 216 | 18 | 18 |

## What if we accept a matching letter and option together?

This post hoc sensitivity analysis adds aligned pairs to the literal rule.
The answer must still be correct. Conflicts, other text and unfinished
replies earn no credit. The last column compares expanded with forced
accuracy in percentage points using the same paired scenario bootstrap.

| Model | Prompt | Correct aligned / aligned | Total correct | Expanded | Difference [95% interval] |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 213 / 592 | 213 / 648 | 32.9% | -2.6 [-3.4, -1.9] |
| Qwen2.5 0.5B Q8 | uz | 167 / 515 | 168 / 648 | 25.9% | -6.8 [-8.5, -5.1] |
| Qwen2.5 0.5B Q4 | en | 216 / 618 | 216 / 648 | 33.3% | -1.7 [-2.5, -0.9] |
| Qwen2.5 0.5B Q4 | uz | 188 / 572 | 190 / 648 | 29.3% | -3.7 [-5.4, -2.0] |
| SmolLM2 360M Q8 | en | 173 / 530 | 208 / 648 | 32.1% | -0.8 [-1.4, -0.2] |
| SmolLM2 360M Q8 | uz | 0 / 0 | 0 / 648 | 0.0% | -33.3 [-34.0, -32.7] |

## How often did the answer follow all three changes in evidence?

Counts out of 216 scenario–arrangement pairs per language. Each success
requires getting supported, refuted and unknown right at the same arrangement.

| Model | Prompt | Forced | Strict | Literal | Expanded |
|---|---|---:|---:|---:|---:|
| Qwen2.5 0.5B Q8 | en | 1 | 0 | 0 | 1 |
| Qwen2.5 0.5B Q8 | uz | 0 | 0 | 0 | 0 |
| Qwen2.5 0.5B Q4 | en | 0 | 0 | 0 | 0 |
| Qwen2.5 0.5B Q4 | uz | 0 | 0 | 0 | 0 |
| SmolLM2 360M Q8 | en | 0 | 0 | 0 | 0 |
| SmolLM2 360M Q8 | uz | 0 | 0 | 0 | 0 |

[Scoring protocol](../responses.md) · [Decisions](decisions.tsv) · [Token sequences](raw/)
