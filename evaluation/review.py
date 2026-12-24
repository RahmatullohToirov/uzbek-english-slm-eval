"""Prepare blinded language-specific TSV sheets and compare two independent reviews."""

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

from .corpus import SPLITS, records
from .tasks import LABELS, LANGS

COLUMNS = ("item", "premise", "hypothesis", "judgment", "note")


def questions(split, language):
    return [
        row
        for row in records()
        if row["split"] == split and row["language"] == language
    ]


def prepare(path, items):
    # Separate random order for each reviewer. The files contain no answer key.
    order = list(items)
    random.SystemRandom().shuffle(order)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(COLUMNS)
        for i, r in enumerate(order, 1):
            writer.writerow([f"item-{i:03}", r["premise"], r["hypothesis"], "", ""])


def read(path, items):
    expected = {
        (r["premise"], r["hypothesis"]): (r["scenario_id"], r["label"]) for r in items
    }
    votes = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if tuple(reader.fieldnames or []) != COLUMNS:
            raise ValueError("Review header has changed")
        for row in reader:
            key = expected.get((row["premise"], row["hypothesis"]))
            vote = (row["judgment"] or "").strip().lower()
            if (
                not key
                or key in votes
                or vote not in (*LABELS, "flag")
                or None in row
                or row["note"] is None
                or (vote == "flag" and not row["note"].strip())
            ):
                raise ValueError(
                    f"Invalid, duplicate or unjudged item on line {reader.line_num}"
                )
            votes[key] = vote
    if len(votes) != len(expected):
        raise ValueError("Incomplete review sheet")
    return votes


def agreement(left, right):
    if not left or left.keys() != right.keys():
        raise ValueError("Mismatched review items")
    comparable = sorted(k for k in left if "flag" not in (left[k], right[k]))
    flagged = len(left) - len(comparable)
    n = len(comparable)
    kappa = None
    matches = sum(left[k] == right[k] for k in comparable)
    if n:
        a, b = [Counter(votes[k] for k in comparable) for votes in (left, right)]
        chance = sum(a[label] * b[label] for label in LABELS)
        if n * n != chance:
            kappa = (n * matches - chance) / (n * n - chance)
    # Consensus may still disagree with the provisional key.
    adjudicate = sorted(k for k in left if not (left[k] == right[k] == k[1]))
    return dict(
        pairs=n, matches=matches, flagged=flagged, kappa=kappa, adjudicate=adjudicate
    )


def compare(left, right, items):
    a, b = read(left, items), read(right, items)
    result = agreement(a, b)
    n, m = result["pairs"], result["matches"]
    print(
        f"{len(items)} cases · {result['flagged']} flagged · {m}/{n} non-flagged judgments match"
    )
    kappa = result["kappa"]
    print("Cohen's kappa", "undefined" if kappa is None else f"{kappa:.3f}")
    print(
        "Cases for adjudication (ID, provisional label, first judgment, second judgment)"
    )
    for key in result["adjudicate"]:
        print(*key, a[key], b[key], sep="\t")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--language", choices=LANGS, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", type=Path, metavar="FILE")
    action.add_argument("--compare", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    args = parser.parse_args()
    items = questions(args.split, args.language)
    if args.prepare:
        prepare(args.prepare, items)
    else:
        compare(*args.compare, items)
