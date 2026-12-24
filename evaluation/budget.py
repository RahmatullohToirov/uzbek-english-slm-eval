"""Check a longer continuation on the first Uzbek scenario in each skill."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .generate import LIMIT, save
from .responses import KINDS, STUDY, read_json, validate
from .tasks import ROOT, cases

BUDGET = 96
MODEL = "smol-q8"


def subset():
    return [c for c in cases() if c.lang == "uz" and c.scenario.endswith("01")]


def compare(short, long):
    original = validate(short, cases(), MODEL)
    extended = validate(long, subset(), MODEL, limit=BUDGET)
    if short["decoder"]["end_ids"] != long["decoder"]["end_ids"] or any(
        short["environment"][field] != long["environment"][field]
        for field in ("answer_token_ids", "vocab_size")
    ):
        raise ValueError("Decoder vocabulary differs between budgets")
    controls = {tuple(row["key"]): row for row in short["rows"]}
    for row in long["rows"]:
        key = tuple(row["key"])
        ref = controls[key]
        if (
            ref["output"] != row["output"][:LIMIT]
            or ref["tokens"] != row["tokens"]
            or ref["logits"] != row["logits"]
            or any(
                short["pieces"].get(str(t)) != long["pieces"].get(str(t))
                for t in ref["output"]
            )
        ):
            raise ValueError(f"Continuation prefix changed for {key}")
    return [(original[k], extended[k]) for k in sorted(extended)]


def write(path, pairs):
    path.mkdir(parents=True, exist_ok=True)
    with (path / "budget.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(
            "scenario language gold rotation layout short_format long_format long_tokens long_response_json".split()
        )
        for short, long in pairs:
            writer.writerow(
                [
                    *short.key,
                    short.kind,
                    long.kind,
                    long.length,
                    json.dumps(long.text, ensure_ascii=False),
                ]
            )
    lines = [
        "# Does a longer decoding budget change the result?",
        "",
        "This exploratory check repeats SmolLM2 Q8 on the first Uzbek scenario by ID",
        "in each skill (f01, n01, o01, r01). Each has three evidence variants and",
        "nine arrangements. The only change is the maximum number of decoding steps.",
        "",
        f"All {len(pairs)} paired runs reproduced the exact original token IDs through",
        f"step {LIMIT} or the first end token, as well as the three initial logits.",
        "",
        "| Budget | Letter | Phrase | Other | Limit | Strict correct |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for steps, entries in zip((LIMIT, BUDGET), zip(*pairs, strict=True), strict=True):
        counts = Counter(row.kind for row in entries)
        lines.append(
            f"| {steps} |"
            + "".join(f" {counts[k]} |" for k in KINDS)
            + f" {sum(d.strict for d in entries)} |"
        )
    lines.extend(
        [
            "",
            "These four scenarios were selected by ID after seeing the short-run results.",
            "They cannot estimate the rate of completion for the full dataset or other models.",
            "",
            "[Longer replies](budget.tsv) · [Token sequences](raw/extended/) · [Protocol](../responses.md)",
            "",
        ]
    )
    (path / "budget.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument(
        "--generate", type=Path, help="Run fresh inference to this JSON file."
    )
    commands.add_argument(
        "--input",
        type=Path,
        default=STUDY / "raw",
        help="Folder with short and extended runs.",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced/responses")
    args = parser.parse_args()
    if args.generate:
        save(args.generate, MODEL, subset(), BUDGET)
    else:
        baseline = read_json(args.input / f"{MODEL}.json")
        extended = read_json(args.input / f"extended/{MODEL}.json")
        write(args.output, compare(baseline, extended))
