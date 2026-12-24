"""Make a complete offline report from saved logits. No model runtime needed."""

import argparse
import csv
from pathlib import Path
from statistics import fmean, median

from .models import MODELS
from .score import interval, paired, read, scenario_scores
from .tasks import LANGS, ROOT, SKILLS, cases

NAMES = {
    "smol-q8": "SmolLM2 360M Q8",
    "qwen-q8": "Qwen2.5 0.5B Q8",
    "qwen-q4": "Qwen2.5 0.5B Q4",
}


def describe(a, b):
    mean, lo, hi = interval(a, b)
    return f"{100 * mean:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


def accuracy(rows):
    return fmean(d.correct for d in rows)


def summary(runs):
    overall, alignment, skills, equipment = [], [], [], []
    positions, meanings = [], []
    for key, (raw, decisions) in runs.items():
        name = NAMES[key]
        en, uz = [scenario_scores(decisions, lang) for lang in LANGS]
        pairs = paired(decisions)
        same = sum(a.choice == b.choice != "tie" for a, b in pairs)
        both = sum(a.correct and b.correct for a, b in pairs)
        en_only = sum(a.correct and not b.correct for a, b in pairs)
        uz_only = sum(b.correct and not a.correct for a, b in pairs)
        alignment.append(
            f"| {name} | {both} | {en_only} | {uz_only} | {same} | {describe(uz, en)} |"
        )
        for lang in LANGS:
            rows = [d for d in decisions if d.case.lang == lang]
            raw_scores = [r["logits"] for r in raw["rows"] if r["key"][1] == lang]
            counts = [
                sum(
                    scores[i] > max(scores[:i] + scores[i + 1 :])
                    for scores in raw_scores
                )
                for i in range(3)
            ]
            positions.append(
                f"| {name} | {lang} | {counts[0]} | {counts[1]} | {counts[2]} | {len(raw_scores) - sum(counts)} |"
            )
            prevalence = [
                sum(d.choice == label for d in rows)
                for label in ("supported", "refuted", "unknown", "tie")
            ]
            meanings.append(
                f"| {name} | {lang} |" + "".join(f" {value} |" for value in prevalence)
            )
            missing = [d for d in rows if d.case.gold == "unknown"]
            stable = fmean(d.stable for d in rows)
            complete = sum(s == 1 for s in scenario_scores(rows, lang).values())
            fixed = fmean(d.rotations[0] == d.case.gold for d in rows)
            overall.append(
                f"| {name} | {lang} | {accuracy(rows):.1%} | {fixed:.1%} | {stable:.1%} | {accuracy(missing):.1%} | {complete}/{len(missing)} |"
            )
            rate = [accuracy([d for d in rows if d.case.skill == s]) for s in SKILLS]
            skills.append(f"| {name} | {lang} |" + "".join(f" {v:.1%} |" for v in rate))
        env = raw["environment"]
        toks = [
            fmean(d.tokens for d in decisions if d.case.lang == lang) for lang in LANGS
        ]
        times = [
            median(t["ms"] for t in raw["timings"] if t["key"][1] == lang)
            for lang in LANGS
        ]
        equipment.append(
            f"| {name} | {env['model_bytes'] / 2**20:.1f} | {env['peak_rss_mib']:.1f} | {toks[0]:.1f} / {toks[1]:.1f} | {times[0]:.1f} / {times[1]:.1f} |"
        )

    lines = [
        "# Paired evaluation results",
        "",
        "Each language has three evidence variants per scenario. Accuracy uses the",
        "average of candidate logits after mapping each rotation back to meanings.",
        "Fixed uses only the original answer order. Stable requires the same meaning",
        "in all three orders. Unknown measures recall when evidence is insufficient.",
        "Complete counts scenarios with all three variants correct.",
        "",
        "| Model | Language | Accuracy | Fixed | Stable | Unknown | Complete |",
        "|---|---|---:|---:|---:|---:|---:|",
        *overall,
        "",
        "## Which letter had the highest score?",
        "",
        "These are raw letter preferences before mapping to meanings. Every correct",
        "answer occurs once in each position across the three prompt rotations.",
        "",
        "| Model | Language | A | B | C | Tie |",
        "|---|---|---:|---:|---:|---:|",
        *positions,
        "",
        "## Which meanings did models select after averaging?",
        "",
        "Each of the three labels is correct for one third of cases. A model that",
        "always predicts unknown has perfect unknown recall and 33.3% accuracy.",
        "",
        "| Model | Language | Supported | Refuted | Unknown | Tie |",
        "|---|---|---:|---:|---:|---:|",
        *meanings,
        "",
        "## Comparing languages on the same examples",
        "",
        "Both, EN only and UZ only count correct decisions. Agreement also includes",
        "matching wrong answers. The last column gives the accuracy gap in percentage",
        "points and its paired 95% bootstrap interval. We resample whole scenarios",
        "5,000 times with seed 42, keeping related examples together.",
        "",
        "| Model | Both | EN only | UZ only | Agree | UZ − EN [95% interval] |",
        "|---|---:|---:|---:|---:|---:|",
        *alignment,
        "",
        "## Accuracy by task",
        "",
        "| Model | Language | Lookup | Quantity | Order | Rules |",
        "|---|---|---:|---:|---:|---:|",
        *skills,
        "",
    ]
    if {"qwen-q8", "qwen-q4"} <= runs.keys():
        lines.extend(
            [
                "## Same model, different quantization",
                "",
                "A changed answer can leave aggregate accuracy unchanged. Differences",
                "use the same scenario bootstrap as above, in percentage points.",
                "",
                "| Language | Changed | Q4 alone correct | Q8 alone correct | Q4 − Q8 [95% interval] |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for lang in LANGS:
            a, b = [
                [d for d in runs[k][1] if d.case.lang == lang]
                for k in ("qwen-q4", "qwen-q8")
            ]
            changed = sum(x.choice != y.choice for x, y in zip(a, b, strict=True))
            q4 = sum(x.correct and not y.correct for x, y in zip(a, b))
            q8 = sum(y.correct and not x.correct for x, y in zip(a, b))
            gap = describe(scenario_scores(a, lang), scenario_scores(b, lang))
            lines.append(f"| {lang} | {changed} | {q4} | {q8} | {gap} |")
        lines.append("")
    lines.extend(
        [
            "## Observed CPU costs",
            "",
            "Each model ran in its own process. RSS is peak resident memory including",
            "runtime overhead. Prompt lengths are means across all rotations. Timings",
            "are medians for evaluating the fixed-order prompts in the first scenario",
            "of each skill with an empty cache after one warm-up. They exclude tokenization,",
            "model loading and answer generation. Timing and memory vary across runs.",
            "",
            "| Model | File MiB | Peak RSS MiB | Tokens EN / UZ | Prompt ms EN / UZ |",
            "|---|---:|---:|---:|---:|",
            *equipment,
            "",
            "[Per-case decisions](decisions.tsv) · [Raw scores and environment](raw/) · [Data card](../data/README.md)",
            "",
        ]
    )
    return "\n".join(lines)


def write(folder, runs):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "summary.md").write_text(summary(runs), encoding="utf-8")
    with (folder / "decisions.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(
            "model scenario skill language gold order_0 order_1 order_2 prediction correct stable".split()
        )
        for model, (_, decisions) in runs.items():
            for d in decisions:
                c = d.case
                writer.writerow(
                    [
                        model,
                        c.scenario,
                        c.skill,
                        c.lang,
                        c.gold,
                        *d.rotations,
                        d.choice,
                        int(d.correct),
                        int(d.stable),
                    ]
                )
    (folder / "accuracy.svg").write_text(chart(runs), encoding="utf-8")


def chart(runs):
    height = 182 + 100 * len(runs)
    colors = {
        "supported": "#2753bf",
        "refuted": "#aa4519",
        "unknown": "#087666",
        "tie": "#5e6377",
    }
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {height}" role="img">',
        "<title>Predicted judgments after rotating choices, and accuracy by language</title>",
        '<rect width="100%" height="100%" rx="16" fill="#f7f9fc"/>',
        '<g fill="#172845" font-family="system-ui, sans-serif">',
        '<text x="25" y="40" font-size="23" font-weight="700">Which answers did the models choose?</text>',
        '<text x="25" y="69" font-size="15">Every language has the same 72 cases. Each of the three judgments is correct 24 times.</text>',
        '<text x="25" y="114" font-size="15" font-weight="600">Model</text>',
        '<text x="811" y="114" font-size="15" font-weight="600">Accuracy</text>',
    ]
    for i, (label, color) in enumerate(colors.items()):
        x = 266 + i * 131
        svg.append(
            f'<rect x="{x}" y="101" width="14" height="14" rx="2" fill="{color}"/><text x="{x + 20}" y="114" font-size="15">{label.title()}</text>'
        )
    for i, (key, (_, decisions)) in enumerate(runs.items()):
        y = 140 + 100 * i
        svg.append(
            f'<text x="25" y="{y + 39}" font-size="17" font-weight="600">{NAMES[key]}</text>'
        )
        for j, lang in enumerate(LANGS):
            rows = [d for d in decisions if d.case.lang == lang]
            top = y + j * 38
            svg.append(
                f'<text x="220" y="{top + 20}" font-size="15">{lang.upper()}</text>'
            )
            x = 266
            for label, color in colors.items():
                count = sum(d.choice == label for d in rows)
                if not count:
                    continue
                width = 508 * count / len(rows)
                svg.append(
                    f'<rect x="{x:.2f}" y="{top}" width="{width:.2f}" height="29" fill="{color}"><title>{label} · {count}</title></rect>'
                )
                if width >= 24:
                    svg.append(
                        f'<text x="{x + width / 2:.2f}" y="{top + 20}" font-size="15" fill="white" text-anchor="middle">{count}</text>'
                    )
                x += width
            svg.append(
                f'<text x="824" y="{top + 20}" font-size="16">{accuracy(rows):.1%}</text>'
            )
    svg.append(
        f'<text x="25" y="{height - 20}" font-size="14">Bar labels count predictions. A constant judgment would score 33.3% accuracy.</text>'
    )
    return "\n".join([*svg, "</g></svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results/raw")
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced")
    parser.add_argument("--models", choices=MODELS, nargs="+", default=list(MODELS))
    args = parser.parse_args()
    items = cases()
    runs = {}
    for name in args.models:
        raw, decisions = read(args.input / (name + ".json"), items)
        if raw["model"] != name:
            raise ValueError("File and model ID disagree")
        runs[name] = raw, decisions
    write(args.output, runs)
    print((args.output / "summary.md").read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
