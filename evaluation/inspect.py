"""Read an evidence triple with its saved scores or complete generated replies."""

import argparse
import json

from .contrast import CONFIGS as PILOT
from .corpus import witnesses
from .models import MODELS
from .replicate import CONFIGS, DATA
from .replication import load_runs as replication
from .responses import load_runs as generations
from .score import read
from .tasks import LANGS, ROOT, cases, prompt


def show_replies(c, configs, runs, prompts):
    for rotation, layout in configs:
        print(f"  {layout} · rotation {rotation}")
        if prompts:
            print(prompt(c, rotation, layout))
        for name, records in runs.items():
            row = records[*c.key, rotation, layout]
            text = json.dumps(row.text, ensure_ascii=False)
            print(f"    {name:9} {row.detail:9} {text}")


def main():
    pilot, new = cases(), cases(DATA)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=sorted({c.scenario for c in pilot + new}))
    parser.add_argument(
        "--prompts",
        action="store_true",
        help="Print the prompt for each displayed arrangement",
    )
    parser.add_argument("--language", choices=LANGS)
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument(
        "--replies",
        action="store_true",
        help="Show all nine pilot responses instead of the original pooled decisions. Replication cases always show the four replies.",
    )
    args = parser.parse_args()
    names = [args.model] if args.model else list(MODELS)
    examples = witnesses()
    is_new = any(c.scenario == args.scenario for c in new)
    items = new if is_new else pilot
    runs = {}
    decisions = {}
    if is_new or args.replies:
        runs = (replication if is_new else generations)(names=names)
    else:
        for model in names:
            _, rows = read(ROOT / "results/raw" / f"{model}.json", items)
            decisions[model] = {d.case.key: d for d in rows}
    for lang in [args.language] if args.language else LANGS:
        group = [c for c in items if c.scenario == args.scenario and c.lang == lang]
        print(f"\n{lang.upper()} · {group[0].claim}")
        for c in group:
            print(f"\n{c.facts}\nExpected {c.gold}")
            if runs:
                show_replies(c, CONFIGS if is_new else PILOT, runs, args.prompts)
            else:
                for model, lookup in decisions.items():
                    row = lookup[c.key]
                    print(f"  {model:9} {row.choice:10}  {' / '.join(row.rotations)}")
                if args.prompts:
                    for rotation in range(3):
                        print(prompt(c, rotation))
    yes, no = examples[args.scenario]
    print(
        f"\nPossible situations for the unknown case\n  If true   {yes}\n  If false  {no}"
    )


if __name__ == "__main__":
    main()
