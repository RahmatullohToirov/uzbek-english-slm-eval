"""Audit scenario splits and export paired natural language inference cases."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .replicate import DATA as REPLICATION
from .responses import normalized
from .tasks import DATA, LANGS, LABELS, ROOT, SKILLS, cases

SPLITS = {"pilot": DATA, "replication": REPLICATION}
WITNESSES = ROOT / "data/witnesses.tsv"


def witnesses(path=WITNESSES):
    examples = {}
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source, delimiter="\t")
        if next(reader) != ["id", "possible_if_true", "possible_if_false"]:
            raise ValueError("Unexpected witness header")
        for sid, yes, no in reader:
            if (
                sid in examples
                or not normalized(yes)
                or not normalized(no)
                or normalized(yes) == normalized(no)
            ):
                raise ValueError(f"Invalid witness pair for {sid}")
            examples[sid] = [yes, no]
    return examples


def audit(splits, examples):
    seen, claims, premises = set(), set(), set()
    records = []
    for split, items in splits.items():
        ids = {c.scenario for c in items}
        if not ids or ids.intersection(seen):
            raise ValueError(f"Empty or overlapping scenario group in {split}")
        seen.update(ids)
        expected = {
            (sid, lang, gold) for sid in ids for lang in LANGS for gold in LABELS
        }
        if {c.key for c in items} != expected or len(items) != len(expected):
            raise ValueError(f"Incomplete or duplicate cases in {split}")
        counts = Counter((c.lang, c.gold, c.skill) for c in items)
        if any(
            counts[lang, label, skill] * len(SKILLS) != len(ids)
            for lang in LANGS
            for label in LABELS
            for skill in SKILLS
        ):
            raise ValueError(f"Unbalanced skill or label in {split}")
        fixed = {}
        for c in items:
            stem = (c.scenario, c.lang)
            statement = (c.lang, normalized(c.claim))
            if stem not in fixed:
                if statement in claims:
                    raise ValueError(f"Repeated claim across scenarios at {stem}")
                claims.add(statement)
                fixed[stem] = c.claim
            if fixed[stem] != c.claim:
                raise ValueError(f"Changing claim for {stem}")
            evidence = (c.lang, normalized(c.facts))
            if evidence in premises:
                raise ValueError(f"Duplicate premise at {stem}")
            premises.add(evidence)
            records.append(
                dict(
                    split=split,
                    scenario_id=c.scenario,
                    language=c.lang,
                    skill=c.skill,
                    premise=c.facts,
                    hypothesis=c.claim,
                    label=c.gold,
                )
            )
    if seen != examples.keys():
        raise ValueError("Missing or extra witnesses")
    return records


def records():
    return audit({name: cases(path) for name, path in SPLITS.items()}, witnesses())


def export(path):
    rows = records()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced/paired.jsonl")
    args = parser.parse_args()
    print(f"{export(args.output)} bilingual cases written to {args.output}")
