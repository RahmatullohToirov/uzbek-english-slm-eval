"""Inspect one matched scenario, its evidence changes and each model's decisions."""

import argparse
from .models import MODELS
from .tasks import LANGS, ROOT, cases, prompt
from .score import read


def main():
    items = cases()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=sorted({c.scenario for c in items}))
    parser.add_argument(
        "--prompts",
        action="store_true",
        help="Include all three input strings per case",
    )
    args = parser.parse_args()
    decisions = {}
    for model in MODELS:
        _, rows = read(ROOT / "results" / "raw" / (model + ".json"), items)
        decisions[model] = {d.case.key: d for d in rows}
    for lang in LANGS:
        group = [c for c in items if c.scenario == args.scenario and c.lang == lang]
        print(f"\n{lang.upper()} · {group[0].claim}")
        for c in group:
            print(f"\n{c.facts}\nExpected {c.gold}")
            for model, lookup in decisions.items():
                row = lookup[c.key]
                print(f"  {model:9} {row.choice:10}  {' / '.join(row.rotations)}")
            if args.prompts:
                for rotation in range(3):
                    print(prompt(c, rotation))


if __name__ == "__main__":
    main()
