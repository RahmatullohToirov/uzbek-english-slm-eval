"""Generate paired strict/inclusive comparison cases and replay recorded logits."""

import argparse
import csv
import json
from pathlib import Path

from .models import MODELS
from .score import read
from collections import Counter
from .tasks import Case, LANGS, ROOT

SOURCE = ROOT / "data/thresholds.tsv"
POSITIONS = ("below", "equal", "above", "uncertain")
RULES = ("strict", "inclusive")


def truth(delta, direction, rule):
    if direction not in ("lower", "upper") or rule not in RULES:
        raise ValueError("Invalid comparison")
    signed = delta if direction == "lower" else -delta
    return signed > 0 or (signed == 0 and rule == "inclusive")


def phrase(row, lang, rule):
    lower = row["direction"] == "lower"
    if lang == "en":
        if rule == "inclusive":
            return "at least" if lower else "at most"
        return (
            "more than"
            if lower
            else ("fewer than" if row["unit"] == "ta" else "less than")
        )
    amount = row["limit"] + " " + row["unit"]
    if rule == "inclusive":
        return ("kamida " if lower else "koʻpi bilan ") + amount
    return amount + ("dan ortiq" if lower else "dan kam")


def examples(path=SOURCE):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if Counter(r["direction"] for r in rows) != {"lower": 8, "upper": 8}:
        raise ValueError("Unbalanced thresholds")
    for i, r in enumerate(rows, 1):
        limit = int(r["limit"])
        if r["id"] != f"b{i:02}" or limit < 2:
            raise ValueError("Invalid threshold identity")
        for lang in LANGS:
            fact, claim = r["fact_" + lang], r["claim_" + lang]
            if (
                fact.count("{n}") != 1
                or claim.count("{q}") != 1
                or "<|" in fact + claim
                or (lang == "en" and "{q} " + str(limit) + " " not in claim)
            ):
                raise ValueError("Invalid template")
            for position, offsets in zip(
                POSITIONS, [(-1,), (0,), (1,), (-1, 1)], strict=True
            ):
                values = [limit + d for d in offsets]
                n = (" or " if lang == "en" else " yoki ").join(map(str, values))
                if lang == "en" and len(values) > 1:
                    n = "either " + n
                for rule in RULES:
                    verdicts = {truth(d, r["direction"], rule) for d in offsets}
                    label = (
                        "unknown"
                        if len(verdicts) == 2
                        else ("supported" if True in verdicts else "refuted")
                    )
                    yield dict(
                        split="thresholds",
                        scenario_id=r["id"],
                        language=lang,
                        skill="quantity",
                        direction=r["direction"],
                        limit=limit,
                        position=position,
                        rule=rule,
                        values=values,
                        premise=fact.format(n=n),
                        hypothesis=claim.format(q=phrase(r, lang, rule)),
                        label=label,
                    )


def items():
    return [
        Case(
            "/".join((r["scenario_id"], r["position"], r["rule"])),
            r["skill"],
            r["language"],
            r["label"],
            r["premise"],
            r["hypothesis"],
        )
        for r in examples()
    ]


def paired(decisions):
    """Group by shared scenario, evidence and language. Keep exact ties incorrect."""
    grouped = {}
    for decision in decisions:
        key, rule = decision.case.scenario.rsplit("/", 1)
        group = grouped.setdefault((key, decision.case.lang), {})
        if rule in group or rule not in RULES:
            raise ValueError("Duplicate or unknown rule")
        group[rule] = decision
    for (key, lang), group in grouped.items():
        if (
            group.keys() != set(RULES)
            or group["strict"].case.facts != group["inclusive"].case.facts
        ):
            raise ValueError("Incomplete or unmatched evidence")
        yield key, lang, group["strict"], group["inclusive"]


def counts(decisions, lang):
    pairs = [
        (key, a, b) for key, language, a, b in paired(decisions) if language == lang
    ]
    result = Counter()
    for key, a, b in pairs:
        position = key.split("/")[1]
        result["correct"] += int(a.correct) + int(b.correct)
        result[position] += a.correct and b.correct
        result["both"] += a.correct and b.correct
        result["tie"] += int(a.choice == "tie") + int(b.choice == "tie")
        if position == "equal":
            result["changed"] += a.choice != b.choice and "tie" not in (
                a.choice,
                b.choice,
            )
    return result


def build(output, raw, export, site):
    cases = items()
    records = list(examples())
    results = []
    summary = [
        "# Does equality change the answer?",
        "",
        "[Protocol](../thresholds.md) · [Dataset](../../data/thresholds.jsonl) · [All decisions](decisions.tsv) · [Recorded logits](raw/)",
        "",
        "Each language has 128 cases and 64 matched pairs. A pair passes only if both predictions are correct. Each position has 16 pairs. At equality a change can still be wrong. The last column counts changes between two distinct non-tied predictions.",
        "",
        "| Model | Language | Correct /128 | Pairs /64 | Below /16 | Equal /16 | Above /16 | Uncertain /16 | Changed at equality /16 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in MODELS:
        metadata, decisions = read(raw / f"{name}.json", cases)
        if metadata["model"] != name:
            raise ValueError("Model file name does not match recorded model")
        for lang in LANGS:
            c = counts(decisions, lang)
            values = [c[k] for k in ("correct", "both", *POSITIONS, "changed")]
            summary.append("| " + " | ".join(map(str, [name, lang, *values])) + " |")
        for r, d in zip(records, decisions, strict=True):
            results.append(
                dict(
                    model=name,
                    scenario=r["scenario_id"],
                    language=r["language"],
                    position=r["position"],
                    rule=r["rule"],
                    gold=d.case.gold,
                    choice=d.choice,
                    rotations=",".join(d.rotations),
                )
            )
    for folder in (output, export.parent, site.parent):
        folder.mkdir(exist_ok=True, parents=True)
    with (output / "decisions.tsv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=results[0].keys(), delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(results)
    (output / "summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")

    def dump(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))

    export.write_text("".join(dump(r) + "\n" for r in records), encoding="utf-8")
    site.write_text(
        "const boundaryData = " + dump(dict(cases=records, results=results)) + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    out = ROOT / "reproduced"
    parser.add_argument("--raw", type=Path, default=ROOT / "experiments/thresholds/raw")
    parser.add_argument("--output", type=Path, default=out / "thresholds")
    parser.add_argument("--export", type=Path, default=out / "thresholds.jsonl")
    parser.add_argument("--site", type=Path, default=out / "thresholds.js")
    args = parser.parse_args()
    build(args.output, args.raw, args.export, args.site)
