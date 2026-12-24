"""Decode stored byte pieces and score whole responses using only the standard library."""

import base64
import csv
import json
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean

from .contrast import CONFIGS, validate as validate_layouts
from .generate import LIMIT
from .layouts import digest
from .models import MODELS
from .report import NAMES, describe
from .score import number, unique
from .tasks import LABELS, LANGS, LETTERS, OPTIONS, ORDERS, ROOT, cases, prompt

STUDY = ROOT / "experiments/responses"
APOSTROPHES = str.maketrans({c: "'" for c in "ʻʼ‘’\u0060"})
KINDS = ("letter", "phrase", "other", "limit")


def normalized(text):
    return " ".join(
        unicodedata.normalize("NFC", text).casefold().translate(APOSTROPHES).split()
    )


def pattern(text, kind, case, layout, rotation):
    """Exploratory subtypes only. Never infer extra credit from a substring."""
    if kind == "limit":
        user = (
            prompt(case, rotation, layout)
            .split("<|im_start|>user\n")[1]
            .split("<|im_end|>")[0]
        )
        if text and user.startswith(text):
            return "echo"
    elif kind == "other":
        letter, sep, rest = text.strip().partition(". ")
        if sep and len(letter) == 1 and letter in LETTERS:
            meaning = ORDERS[rotation][layout.index(letter)]
            for label, phrase in zip(LABELS, OPTIONS[case.lang], strict=True):
                if normalized(rest) == normalized(phrase):
                    return "aligned" if label == meaning else "conflict"
    return kind


def classify(text, lang, layout, rotation, ended):
    """Exact output format and exact option text are intentionally distinct."""
    if not ended:
        return "limit", None
    stripped = text.strip()
    if len(stripped) == 1 and stripped in LETTERS:
        return "letter", ORDERS[rotation][layout.index(stripped)]
    for label, phrase in zip(LABELS, OPTIONS[lang], strict=True):
        if normalized(text) == normalized(phrase):
            return "phrase", label
    return "other", None


@dataclass(frozen=True)
class Response:
    key: tuple
    text: str
    kind: str
    detail: str
    label: str | None
    candidate: str | None
    first_letter: bool
    length: int

    @property
    def strict(self):
        return self.kind == "letter" and self.label == self.key[2]

    @property
    def literal(self):
        return self.label == self.key[2]

    @property
    def expanded_label(self):
        if self.detail == "aligned":
            rotation, layout = self.key[-2:]
            return ORDERS[rotation][layout.index(self.text.strip()[0])]
        return self.label

    @property
    def expanded(self):
        return self.expanded_label == self.key[2]

    @property
    def forced(self):
        return self.candidate == self.key[2]


def response(row, pieces, ends, ids, case, limit):
    key = tuple(row["key"])
    _, lang, _, rotation, layout = key
    output = row["output"]
    ended = output[-1] in ends
    if (not ended and len(output) != limit) or any(t in ends for t in output[:-1]):
        raise ValueError(f"Invalid stop in {key}")
    content = output[:-1] if ended else output
    try:
        text = b"".join(pieces[token] for token in content).decode(
            "utf-8", errors="replace"
        )
    except KeyError as exc:
        raise ValueError(f"Missing token bytes in {key}") from exc
    kind, label = classify(text, lang, layout, rotation, ended)
    scores = row["logits"]
    best = max(scores)
    choice = LETTERS[scores.index(best)]
    candidate = (
        ORDERS[rotation][layout.index(choice)] if scores.count(best) == 1 else None
    )
    if output[0] in ids and scores[ids.index(output[0])] != best:
        raise ValueError(f"First letter disagrees with logits in {key}")
    return Response(
        key,
        text,
        kind,
        pattern(text, kind, case, layout, rotation),
        label,
        candidate,
        output[0] in ids,
        len(content),
    )


def validate(
    raw, items, name, reference=None, *, limit=LIMIT, configs=CONFIGS, protocol=None
):
    if (
        raw["model"] != name
        or raw["weights"] != MODELS[name].sha256
        or raw["protocol"] != (digest(items) if protocol is None else protocol)
    ):
        raise ValueError("Mismatched checkpoint or prompt digest")
    spec = raw["decoder"]
    if (
        spec["method"] != "greedy"
        or type(spec["limit"]) is not int
        or spec["limit"] != limit
    ):
        raise ValueError("Mismatched generation settings")
    env = raw["environment"]
    ids = env["answer_token_ids"]
    size = env["vocab_size"]

    def valid_token(t):
        return type(t) is int and 0 <= t < size

    ends = set(spec["end_ids"])
    if (
        type(size) is not int
        or type(env["context"]) is not int
        or env["context"] <= limit
        or not ends
        or len(ends) != len(spec["end_ids"])
        or len(ids) != 3
        or len(set(ids)) != 3
        or ends.intersection(ids)
        or not all(valid_token(i) for i in [*ids, *ends])
    ):
        raise ValueError("Inconsistent vocabulary metadata")
    pieces = {}
    for token, encoded in raw["pieces"].items():
        if (
            not token.isascii()
            or not token.isdecimal()
            or str(int(token)) != token
            or not valid_token(int(token))
            or int(token) in ends
        ):
            raise ValueError("Invalid piece ID")
        pieces[int(token)] = base64.b64decode(encoded, validate=True)
    for token, letter in zip(ids, LETTERS, strict=True):
        if token in pieces and pieces[token] != letter.encode("ascii"):
            raise ValueError("Letter token bytes disagree")
    by_case = {c.key: c for c in items}
    expected = {(*c.key, r, layout) for c in items for r, layout in configs}
    observed = {}
    for row in raw["rows"]:
        k = tuple(row["key"])
        if k not in expected or k in observed or type(k[-2]) is not int:
            raise ValueError(f"Unexpected or duplicate prompt {k}")
        if len(row["logits"]) != 3 or not all(map(number, row["logits"])):
            raise ValueError("Invalid candidate scores")
        if (
            type(row["tokens"]) is not int
            or not 0 < row["tokens"] <= env["context"] - limit
        ):
            raise ValueError("Invalid input length")
        tokens = row["output"]
        if (
            not isinstance(tokens, list)
            or not 1 <= len(tokens) <= limit
            or not all(map(valid_token, tokens))
        ):
            raise ValueError(f"Invalid output in {k}")
        if reference is not None:
            previous = reference[k]
            if (
                previous["top_id"] != tokens[0]
                or previous["tokens"] != row["tokens"]
                or previous["logits"] != row["logits"]
            ):
                raise ValueError(f"First-token control changed for {k}")
        observed[k] = response(row, pieces, ends, ids, by_case[k[:3]], limit)
    if observed.keys() != expected:
        raise ValueError("Incomplete generation matrix")
    return observed


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def load_runs(folder=None, names=MODELS):
    items = cases()
    runs = {}
    for name in names:
        raw = read_json((folder or STUDY / "raw") / f"{name}.json")
        reference = None
        if folder is None:
            previous = read_json(ROOT / f"experiments/layouts/raw/{name}.json")
            reference = validate_layouts(previous, items, name)
            top_pieces = read_json(ROOT / "experiments/layouts/tokens.json")[name]
            for row in raw["rows"]:
                if not row["output"]:
                    raise ValueError("Empty token sequence")
                token = str(row["output"][0])
                if token not in top_pieces or raw["pieces"].get(
                    token
                ) != base64.b64encode(top_pieces[token].encode("utf-8")).decode(
                    "ascii"
                ):
                    raise ValueError("First-token bytes disagree with layout study")
            for key in ("vocab_size", "answer_token_ids"):
                if raw["environment"][key] != previous["environment"][key]:
                    raise ValueError("Different vocabulary for control")
        runs[name] = validate(raw, items, name, reference)
    return runs


def grouped(rows, metric):
    groups = defaultdict(list)
    for item in rows:
        groups[item.key[0]].append(getattr(item, metric))
    return {k: fmean(v) for k, v in groups.items()}


def triples(rows):
    """Hold prompt arrangement fixed and change only the evidence."""
    groups = defaultdict(list)
    for item in rows:
        scenario, lang, _, rotation, layout = item.key
        groups[scenario, lang, rotation, layout].append(item)
    if any(
        len(g) != 3 or {v.key[2] for v in g} != set(LABELS) for g in groups.values()
    ):
        raise ValueError("Incomplete evidence triple")
    return [
        sum(all(getattr(item, m) for item in group) for group in groups.values())
        for m in ("forced", "strict", "literal", "expanded")
    ]


def conflict_table(runs):
    """Group by what A means even if that letter is on a different row."""
    lines = []
    for model, records in runs.items():
        for meaning, option in zip(LABELS, OPTIONS["en"], strict=True):
            group = [
                d
                for d in records.values()
                if d.key[1] == "en" and ORDERS[d.key[3]][d.key[4].index("A")] == meaning
            ]
            conflicts = [d for d in group if d.detail == "conflict"]
            literal = sum(d.text == "A. True" for d in conflicts)
            lines.append(
                f"| {NAMES[model]} | {option} | {len(group)} | {len(conflicts)} | {literal} |"
            )
    return lines


def report(runs):
    types, scores, matched, starts, patterns, expanded = [], [], [], [], [], []
    for name, records in runs.items():
        for lang in LANGS:
            start = f"| {NAMES[name]} | {lang} |"
            rows = [d for d in records.values() if d.key[1] == lang]
            counts = Counter(d.kind for d in rows)
            details = Counter(d.detail for d in rows)
            patterns.append(
                start
                + "".join(
                    f" {details[k]} |"
                    for k in ("aligned", "conflict", "other", "echo", "limit")
                )
            )
            types.append(start + "".join(f" {counts[k]} |" for k in KINDS))
            forced, strict, literal = [
                grouped(rows, k) for k in ("forced", "strict", "literal")
            ]
            scores.append(
                start
                + "".join(
                    f" {fmean(v.values()):.1%} |" for v in (forced, strict, literal)
                )
                + f" {describe(strict, forced)} |"
            )
            permissive = grouped(rows, "expanded")
            expanded.append(
                start
                + f" {sum(v.detail == 'aligned' and v.expanded for v in rows)} / {details['aligned']} |"
                + f" {sum(v.expanded for v in rows)} / {len(rows)} |"
                + f" {fmean(permissive.values()):.1%} | {describe(permissive, forced)} |"
            )
            matched.append(start + "".join(f" {n} |" for n in triples(rows)))
            starts.append(
                start
                + f" {sum(v.first_letter for v in rows)} | {sum(v.first_letter and v.kind == 'letter' for v in rows)} | {sum(not v.first_letter and v.kind == 'letter' for v in rows)} |"
            )
    return "\n".join(
        [
            "# What did the models actually return?",
            "",
            "Each row covers 648 responses from 72 cases × nine answer arrangements.",
            "The underlying sample contains 24 shared scenarios. Generation stops at",
            "an end token or after 24 decoding steps, whichever comes first.",
            "",
            "## Response format",
            "",
            "Letter means a complete, single uppercase A, B or C after trimming whitespace.",
            "Phrase means the entire response matched one of the displayed option texts",
            "after normalization. Other covers all remaining completed replies, including",
            "empty ones. Limit denotes an unfinished reply, regardless of its prefix.",
            "",
            "| Model | Prompt | Letter | Phrase | Other | Limit |",
            "|---|---|---:|---:|---:|---:|",
            *types,
            "",
            "## Accuracy per prompt",
            "",
            "Forced uses the best of three first-token scores for this arrangement.",
            "Strict requires a correct letter. Literal also credits an exact option phrase.",
            "All three rates use every prompt, including unfinished and unrecognized outputs.",
            "The last column is strict minus forced in percentage points with a 95% paired",
            "interval over 5,000 resamples of the 24 whole scenarios (seed 42).",
            "",
            "| Model | Prompt | Forced | Strict | Literal | Difference [95% interval] |",
            "|---|---|---:|---:|---:|---:|",
            *scores,
            "",
            "## Does the first token predict the format?",
            "",
            "A leading letter can be followed by other text. A leading space can also",
            "precede a valid response. Each column is a count out of the same 648 prompts.",
            "",
            "| Model | Prompt | Letter first | Letter first and valid | Other first and valid |",
            "|---|---|---:|---:|---:|",
            *starts,
            "",
            "## What was inside Other and Limit?",
            "",
            "This exploratory breakdown leaves every score above unchanged. Completed",
            "letter-plus-text replies can name the option printed beside the letter",
            "(aligned) or a different option (conflict). An echo is an unfinished",
            "response that exactly copies a nonempty prefix of the user message.",
            "",
            "| Model | Prompt | Aligned | Conflict | Remaining other | Echo | Remaining limit |",
            "|---|---|---:|---:|---:|---:|---:|",
            *patterns,
            "",
            "## Where did English conflicts occur?",
            "",
            "This post hoc table pools the three row arrangements with the same meaning",
            "assigned to A. The last column counts only conflicting replies whose exact",
            "text was `A. True`. The denominator includes all prompts in that group.",
            "",
            "| Model | Meaning of A | Prompts | All conflicts | Conflicting `A. True` |",
            "|---|---|---:|---:|---:|",
            *conflict_table(runs),
            "",
            "## What if we accept a matching letter and option together?",
            "",
            "This post hoc sensitivity analysis adds aligned pairs to the literal rule.",
            "The answer must still be correct. Conflicts, other text and unfinished",
            "replies earn no credit. The last column compares expanded with forced",
            "accuracy in percentage points using the same paired scenario bootstrap.",
            "",
            "| Model | Prompt | Correct aligned / aligned | Total correct | Expanded | Difference [95% interval] |",
            "|---|---|---:|---:|---:|---:|",
            *expanded,
            "",
            "## How often did the answer follow all three changes in evidence?",
            "",
            "Counts out of 216 scenario–arrangement pairs per language. Each success",
            "requires getting supported, refuted and unknown right at the same arrangement.",
            "",
            "| Model | Prompt | Forced | Strict | Literal | Expanded |",
            "|---|---|---:|---:|---:|---:|",
            *matched,
            "",
            "[Scoring protocol](../responses.md) · [Decisions](decisions.tsv) · [Token sequences](raw/)",
            "",
        ]
    )


def write(folder, runs):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "summary.md").write_text(report(runs), encoding="utf-8")
    write_decisions(folder, runs)


def write_decisions(folder, runs):
    with (folder / "decisions.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(
            "model scenario language gold rotation layout format detail tokens first_letter forced_label response_label strict_correct literal_correct expanded_label expanded_correct response_json".split()
        )
        for model, records in runs.items():
            for key, d in sorted(records.items()):
                writer.writerow(
                    [
                        model,
                        *key,
                        d.kind,
                        d.detail,
                        d.length,
                        int(d.first_letter),
                        d.candidate or "tie",
                        d.label or "",
                        int(d.strict),
                        int(d.literal),
                        d.expanded_label or "",
                        int(d.expanded),
                        json.dumps(d.text, ensure_ascii=False),
                    ]
                )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        help="Fresh output folder. Skips exact reference comparison.",
    )
    parser.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS))
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced/responses")
    args = parser.parse_args()
    runs = load_runs(args.input, args.models)
    write(args.output, runs)
    print(report(runs), end="")
