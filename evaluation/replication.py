"""Validate the replication, estimate paired contrasts and export the results."""

import argparse
import base64
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean

from .contrast import candidate_mass
from .models import MODELS
from .replicate import CONFIGS, DATA, STUDY, TARGETS, digest
from .report import NAMES
from .responses import load_runs as pilot_runs, read_json, validate, write_decisions
from .score import interval, number
from .tasks import LANGS, LABELS, ROOT, cases


def check(raw, name, items):
    replies = validate(raw, items, name, configs=CONFIGS, protocol=digest(items))
    for row in raw["rows"]:
        if (
            not number(row["log_z"])
            or max(row["logits"]) > row["log_z"]
            or candidate_mass(row) > 1 + 1e-9
        ):
            raise ValueError("Inconsistent first-step normalization")
    return replies


def load_runs(folder=STUDY / "raw", names=MODELS):
    items = cases(DATA)
    runs = {}
    for name in names:
        raw = read_json(folder / f"{name}.json")
        runs[name] = check(raw, name, items)
    return runs


def first_piece(raw, row):
    token = row["output"][0]
    if token in raw["decoder"]["end_ids"]:
        return "[end]"
    return base64.b64decode(raw["pieces"][str(token)], validate=True).decode(
        "utf8", "replace"
    )


@dataclass(frozen=True)
class Contrast:
    cells: tuple
    n: int
    exact: int
    scenario_counts: tuple
    delta: float
    lo: float
    hi: float

    @property
    def targets(self):
        return sum(
            count
            for count, config in zip(self.cells, CONFIGS, strict=True)
            if config in TARGETS
        )

    @property
    def controls(self):
        return sum(self.cells) - self.targets

    @property
    def bounds(self):
        return f"{self.delta * 100:+.1f} [{self.lo * 100:+.1f}, {self.hi * 100:+.1f}]"


def focus(run, lang):
    """Select the identical four cells in the pilot and replication."""
    return [v for key, v in run.items() if key[1] == lang and key[-2:] in CONFIGS]


def estimate(rows):
    by_scenario = defaultdict(dict)
    cells = dict.fromkeys(CONFIGS, 0)
    exact = 0
    for v in rows:
        sid, lang, gold, r, layout = v.key
        group = by_scenario[sid]
        if (gold, r, layout) in group or lang != rows[0].key[1]:
            raise ValueError("Repeated or mixed-language case")
        conflict = v.detail == "conflict"
        group[gold, r, layout] = conflict
        cells[r, layout] += conflict
        exact += int(conflict and v.text == "A. True")
    target, control = {}, {}
    expected = {(g, r, layout) for g in LABELS for r, layout in CONFIGS}
    for sid, group in by_scenario.items():
        if group.keys() != expected:
            raise ValueError(f"Incomplete paired design for {sid}")
        target[sid] = fmean(val for key, val in group.items() if key[1:] in TARGETS)
        control[sid] = fmean(
            val for key, val in group.items() if key[1:] not in TARGETS
        )
    return Contrast(
        tuple(cells.values()),
        len(rows) // 2,
        exact,
        tuple(
            (
                sid,
                sum(group[key] for key in group if key[1:] in TARGETS),
                sum(group[key] for key in group if key[1:] not in TARGETS),
            )
            for sid, group in sorted(by_scenario.items())
        ),
        *interval(target, control),
    )


def contrasts(runs):
    return {
        (name, lang): estimate(focus(run, lang))
        for name, run in runs.items()
        for lang in LANGS
    }


def summary(runs, pilot, results):
    contrasts_rows, details, metrics = [], [], []
    for lang in LANGS:
        for name, run in runs.items():
            d = results[name, lang]
            old = estimate(focus(pilot[name], lang))
            prefix = f"| {NAMES[name]} | {lang} |"
            contrasts_rows.append(
                prefix
                + f" {old.targets}/{old.n} | {old.controls}/{old.n} | {d.targets}/{d.n} | {d.controls}/{d.n} | {d.bounds} |"
            )
            group = focus(run, lang)
            parsed = sum(v.detail in ("aligned", "conflict") for v in group)
            affected = sum(a + b > 0 for _, a, b in d.scenario_counts)
            details.append(
                prefix
                + "".join(f" {n} |" for n in d.cells)
                + f" {d.exact} | {sum(d.cells)} | {parsed} | {affected} |"
            )
            values = [fmean(v.kind == "letter" for v in group)]
            values.extend(
                fmean(getattr(v, metric) for v in group)
                for metric in ("forced", "strict", "literal", "expanded")
            )
            metrics.append(
                prefix
                + "".join(f" {val:.1%} |" for val in values)
                + f" {sum(v.kind == 'limit' for v in group)} |"
            )
    lines = [
        "# Do the letter–text conflicts recur on new examples?",
        "",
        "[Plan frozen before inference](../replication-plan.md) · [Cases](../../data/replication.tsv) · [Decisions](decisions.tsv) · [Scenario counts](scenarios.tsv) · [Token IDs and scores](raw/)",
        "",
        "The pilot identified two arrangements where a model could produce the letter A",
        "and then write True even though A stood for insufficient evidence. We tested",
        "those two arrangements against two controls on 48 new scenarios.",
        "English is the primary comparison. Uzbek is secondary.",
        "",
        "## Conflicts per prompt",
        "",
        "Each cell below shows conflicts over all prompts in the relevant group.",
        "Both cohorts use the same four arrangements here. The last column gives",
        "the new target rate minus the new control rate in percentage points with",
        "a paired 95% percentile bootstrap interval over whole scenarios.",
        "",
        "| Model | Language | Pilot target | Pilot control | New target | New control | Difference [95% interval] |",
        "|---|---|---:|---:|---:|---:|---:|",
        *contrasts_rows,
        "",
        "![Conflict rate differences with scenario bootstrap intervals](contrasts.svg)",
        "",
        "The plan predicted positive English differences for SmolLM2 Q8 and Qwen Q4.",
        "It made no directional prediction for Qwen Q8. All-zero samples produce",
        "zero-width resampling intervals. They do not establish absence of risk.",
        "",
        "## Conflicts by arrangement",
        "",
        "Each arrangement has 144 responses per model and language. The number in the",
        "header is the zero-based meaning rotation. The targets are BCA 0 and CAB 1.",
        "Parsed pairs includes both aligned and conflicting letter–text answers.",
        "Affected scenarios counts distinct scenarios with one or more conflicts.",
        "",
        "| Model | Language | BCA 0 | CAB 0 | BCA 1 | CAB 1 | Exact conflicting A. True | All conflicts | Parsed pairs | Affected scenarios |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        *details,
        "",
        "## Response quality",
        "",
        "Each row contains 576 responses. Letter only is a format rate. The next",
        "four columns are accuracies under the [existing scoring rules](../responses.md#scoring).",
        "Limit counts unfinished replies at 24 steps. Every rate includes them.",
        "",
        "| Model | Language | Letter only | Forced | Strict | Literal | Expanded | Limit |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
        *metrics,
        "",
        "The 48 new scenarios are the sampling units. Each is translated and repeated",
        "across evidence variants and arrangements. The 5,000 bootstrap draws use seed 42.",
        "The mapping changes all three answer meanings at once. The design cannot",
        "attribute the effect to a single letter. Human review of the texts is pending.",
        "",
    ]
    return "\n".join(lines)


def write(folder, runs):
    folder.mkdir(parents=True, exist_ok=True)
    results = contrasts(runs)
    report = summary(runs, pilot_runs(names=runs), results)
    (folder / "summary.md").write_text(report, encoding="utf-8")
    (folder / "contrasts.svg").write_text(figure(results), encoding="utf-8")
    write_decisions(folder, runs)
    with (folder / "scenarios.tsv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "model",
                "language",
                "scenario",
                "target_conflicts",
                "control_conflicts",
                "prompts_per_group",
            ]
        )
        for (name, lang), d in results.items():
            for sid, a, b in d.scenario_counts:
                writer.writerow([name, lang, sid, a, b, d.n // len(d.scenario_counts)])
    return report


def figure(results):
    """A common signed percentage-point axis for both languages."""
    import math

    lowest = min(d.lo for d in results.values()) * 100
    highest = max(d.hi for d in results.values()) * 100
    tick = max(1, math.ceil((max(0, highest) - min(0, lowest)) / 5))
    left, right = min(-1, math.floor(lowest / tick)), max(1, math.ceil(highest / tick))

    def x(points):
        return 275 + 450 * (points / tick - left) / (right - left)

    rows = [
        (name, lang, d)
        for lang in LANGS
        for (name, language), d in results.items()
        if language == lang
    ]
    h = 192 + 46 * len(rows)
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 {h}" role="img" aria-labelledby="title desc">',
        '<title id="title">Letter and text conflicts in the replication</title>',
        '<desc id="desc">Target minus control, percentage points with paired 95% intervals. Exact values appear in the accompanying table.</desc>',
        f'<rect width="1010" height="{h}" fill="#101214"/>',
        '<g font-family="Arial, sans-serif" font-size="17" fill="#f3f5f6">',
        '<text x="30" y="42" font-weight="bold" font-size="26">Do conflicts recur on new examples?</text>',
        '<text x="30" y="73" fill="#b6bec8">Target minus control conflict rate in percentage points</text>',
        '<text x="978" y="42" text-anchor="end" fill="#c6fa64" font-family="monospace">48 SCENARIOS</text>',
        '<text x="978" y="111" text-anchor="end" fill="#b6bec8">Difference [95% interval]</text>',
    ]
    for i in range(left, right + 1):
        color = "#80888e" if i == 0 else "#32383e"
        elements.extend(
            [
                f'<path d="M{x(i * tick):.1f} 122 V{h - 62}" stroke="{color}"/>',
                f'<text x="{x(i * tick):.1f}" y="111" fill="#b6bec8" text-anchor="middle">{i * tick}</text>',
            ]
        )
    for i, (name, lang, d) in enumerate(rows):
        y = 145 + 46 * i
        color = "#c6fa64" if lang == "en" else "#afa0ff"
        lo, mid, hi = [x(v * 100) for v in (d.lo, d.delta, d.hi)]
        elements.extend(
            [
                f'<text x="30" y="{y + 6}" fill="{color}" font-family="monospace">{lang.upper()}</text>',
                f'<text x="75" y="{y + 6}">{NAMES[name]}</text>',
                f'<path d="M{lo:.1f} {y} H{hi:.1f} M{lo:.1f} {y - 6} v12 M{hi:.1f} {y - 6} v12" fill="none" stroke="{color}" stroke-width="2.5"/>',
                f'<circle cx="{mid:.1f}" cy="{y}" r="6" fill="{color}" stroke="#101214"/>',
                f'<text x="978" y="{y + 6}" text-anchor="end" font-family="monospace">{d.bounds}</text>',
            ]
        )
    elements.append(
        f'<text x="30" y="{h - 24}" font-size="15" fill="#b6bec8">5,000 paired scenario resamples. Zero observed conflicts do not imply zero population risk.</text></g></svg>'
    )
    return "\n".join(elements) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=STUDY / "raw")
    parser.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS))
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced/replication")
    args = parser.parse_args()
    print(write(args.output, load_runs(args.input, args.models)), end="")
