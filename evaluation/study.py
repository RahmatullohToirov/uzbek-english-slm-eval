"""Rebuild the letter-placement study and its per-prompt diagnostics offline."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from .contrast import load_run
from .layouts import LAYOUTS
from .models import MODELS
from .report import NAMES, describe
from .tasks import LANGS, ROOT, cases

STUDY = ROOT / "experiments/layouts"


def grouped_accuracy(rows, method):
    groups = defaultdict(list)
    for result in rows:
        groups[result.case.scenario].append(
            int(getattr(result, method) == result.case.gold)
        )
    return {key: fmean(values) for key, values in groups.items()}


def fixed(rows, attr):
    """Count cases with an identical unambiguous winner in every arrangement."""
    return sum(
        len(values := {getattr(v, attr) for v in row.readings}) == 1
        and values.isdisjoint({"tie", 0})
        for row in rows
    )


def summary(runs):
    moved, layouts, stability, vocab, accuracy = [], [], [], [], []
    for name, results in runs.items():
        for lang in LANGS:
            start = f"| {NAMES[name]} | {lang} |"
            rows = [d for d in results if d.case.lang == lang]
            views = [v for d in rows for v in d.readings]
            trials = [v for v in views if v.layout[0] != "A"]
            same = sum(v.letter == "A" for v in trials)
            first = sum(v.position == 1 for v in trials)
            ties = sum(v.letter == "tie" for v in trials)
            moved.append(
                start
                + f" {same} | {first} | {len(trials) - same - first - ties} | {ties} |"
            )
            for layout in LAYOUTS:
                selected = [v for v in views if v.layout == layout]
                counts = Counter(v.letter for v in selected)
                layouts.append(
                    start
                    + f" {layout} | {counts['A']} | {counts['B']} | {counts['C']} | {counts['tie']} |"
                )
            stability.append(
                start
                + "".join(
                    f" {fixed(rows, field)} |"
                    for field in ("letter", "position", "meaning")
                )
            )
            top = sum(v.top != "other" for v in views)
            mass = fmean(v.mass for v in views)
            vocab.append(start + f" {top}/{len(views)} | {mass:.1%} |")
            original, crossed, calibrated = [
                grouped_accuracy(rows, m) for m in ("original", "crossed", "calibrated")
            ]
            changes = sum(d.crossed != d.calibrated for d in rows)
            accuracy.append(
                start
                + f" {fmean(original.values()):.1%} | {fmean(crossed.values()):.1%} | {fmean(calibrated.values()):.1%} | {changes} | {describe(calibrated, crossed)} |"
            )
    return "\n".join(
        [
            "# Letter or position?",
            "",
            "The same 72 cases in each language appear with three rotations of the meanings",
            "and three placements of A, B and C. Each placement has 216 scored prompts.",
            "The repeated prompts share 24 scenarios. Blank controls are excluded from all counts.",
            "",
            "## Where did the highest-scoring letter move?",
            "",
            "In BCA and CAB, A and the first row are different choices. The three outcomes",
            "below are mutually exclusive and exhaust the 432 rearranged prompts apart from ties.",
            "",
            "| Model | Language | A | First row | Neither | Tie |",
            "|---|---|---:|---:|---:|---:|",
            *moved,
            "",
            "## Candidate counts for each placement",
            "",
            "ABC is the original pilot condition. In BCA the first row is B. In CAB it is C.",
            "",
            "| Model | Language | Top to bottom | A | B | C | Tie |",
            "|---|---|---|---:|---:|---:|---:|",
            *layouts,
            "",
            "## What stayed fixed across all nine arrangements?",
            "",
            "Each entry counts cases out of 72. Consistent choices can still be wrong.",
            "",
            "| Model | Language | Same letter | Same row | Same meaning |",
            "|---|---|---:|---:|---:|",
            *stability,
            "",
            "## Would a bare answer letter come first?",
            "",
            "![Frequency of A, B or C as the highest-scoring first token](first-tokens.svg)",
            "",
            "The first column counts prompts whose highest logit over the full vocabulary",
            "belongs to one of the three exact answer tokens. The second is their combined",
            "softmax probability, averaged over prompts. Whitespace and explanations can",
            "begin with a different token. We do not classify complete generated responses.",
            "",
            "| Model | Language | Top token in A/B/C | Mean probability mass |",
            "|---|---|---:|---:|",
            *vocab,
            "",
            "## Does a blank prompt help as a baseline?",
            "",
            "Accuracy after averaging logits by meaning. ABC averages three prompts. The full",
            "grid averages nine. For calibration, subtract each letter’s score on a matched",
            "blank prompt before averaging the nine. Changes count decisions that differ from",
            "the unadjusted grid. Differences are calibrated minus full-grid accuracy in",
            "percentage points with 95% paired intervals from 5,000 scenario resamples (seed 42).",
            "",
            "| Model | Language | ABC | Full grid | Calibrated | Changes | Difference [95% interval] |",
            "|---|---|---:|---:|---:|---:|---:|",
            *accuracy,
            "",
            "[Protocol](../layouts.md) · [Case decisions](cases.tsv) · [Prompt diagnostics](prompts.tsv) · [Raw model outputs](raw/)",
            "",
        ]
    )


def first_tokens(runs):
    height = 147 + 90 * len(runs)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 {height}" role="img">',
        "<title>How often A, B or C ranked first across the entire vocabulary</title>",
        '<rect width="100%" height="100%" rx="15" fill="#f7f7fb"/>',
        '<g font-family="system-ui, sans-serif" fill="#202037">',
        '<text x="26" y="39" font-size="23" font-weight="700">Did an answer letter rank first?</text>',
        '<text x="26" y="67" font-size="15">Top next token across the vocabulary · all nine arrangements</text>',
    ]
    for i, (key, results) in enumerate(runs.items()):
        y = 93 + 90 * i
        svg.append(
            f'<text x="25" y="{y + 34}" font-size="17" font-weight="600">{NAMES[key]}</text>'
        )
        for j, (lang, color) in enumerate(zip(LANGS, ("#4934b2", "#087362"))):
            top = [v.top for d in results if d.case.lang == lang for v in d.readings]
            count = sum(t != "other" for t in top)
            width = 462 * count / len(top)
            start = y + 33 * j
            svg.extend(
                [
                    f'<text x="221" y="{start + 17}" font-size="14">{lang.upper()}</text>',
                    f'<rect x="258" y="{start}" width="462" height="23" rx="3" fill="#e0e1ed"/>',
                    f'<rect x="258" y="{start}" width="{width:.2f}" height="23" rx="3" fill="{color}"/>',
                    f'<text x="740" y="{start + 17}" font-size="15">{count} / {len(top)}</text>',
                    f'<text x="907" y="{start + 17}" font-size="16" text-anchor="end" font-weight="600">{count / len(top):.1%}</text>',
                ]
            )
    svg.append(
        f'<text x="26" y="{height - 23}" font-size="14">A letter may still give the wrong answer. Other tokens can begin a word, whitespace or an explanation.</text>'
    )
    return "\n".join([*svg, "</g></svg>", ""])


def write(folder, runs):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "first-tokens.svg").write_text(first_tokens(runs), encoding="utf-8")
    (folder / "summary.md").write_text(summary(runs), encoding="utf-8")
    with (
        (folder / "cases.tsv").open("w", encoding="utf-8", newline="") as cases_file,
        (folder / "prompts.tsv").open(
            "w", encoding="utf-8", newline=""
        ) as prompts_file,
    ):
        decisions, diagnostics = [
            csv.writer(f, delimiter="\t", lineterminator="\n")
            for f in (cases_file, prompts_file)
        ]
        fields = ["model", "scenario", "language", "gold"]
        decisions.writerow([*fields, "original", "crossed", "calibrated"])
        diagnostics.writerow(
            [
                *fields,
                "rotation",
                "layout",
                "letter",
                "position",
                "meaning",
                "top_token",
                "candidate_mass",
            ]
        )
        for name, results in runs.items():
            for d in results:
                decisions.writerow(
                    [name, *d.case.key, d.original, d.crossed, d.calibrated]
                )
                for v in d.readings:
                    diagnostics.writerow(
                        [
                            name,
                            *d.case.key,
                            v.rotation,
                            v.layout,
                            v.letter,
                            v.position,
                            v.meaning,
                            v.top,
                            f"{v.mass:.8f}",
                        ]
                    )


def load_runs(folder=STUDY / "raw", names=MODELS, verify=True):
    items = cases()
    return {
        name: load_run(
            folder / f"{name}.json",
            items,
            name,
            ROOT / f"results/raw/{name}.json" if verify else None,
        )
        for name in names
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        help="Fresh raw folder. Skip exact pilot comparison for other CPUs.",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced/layouts")
    parser.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS))
    args = parser.parse_args()
    runs = load_runs(
        args.input or STUDY / "raw", args.models, verify=args.input is None
    )
    write(args.output, runs)
    print((args.output / "summary.md").read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
