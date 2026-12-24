"""Fresh inference for the English and Uzbek 2 × 2 replication."""

import argparse
import hashlib
from pathlib import Path

from .generate import LIMIT, save
from .models import MODELS
from .tasks import ROOT, cases, prompt

DATA = ROOT / "data/replication.tsv"
STUDY = ROOT / "experiments/replication"
CONFIGS = ((0, "BCA"), (0, "CAB"), (1, "BCA"), (1, "CAB"))
TARGETS = ((0, "BCA"), (1, "CAB"))


def digest(items):
    h = hashlib.sha256(f"replication-v1/greedy/{LIMIT}".encode())
    for case in items:
        for rotation, layout in CONFIGS:
            for value in (
                *case.key,
                case.skill,
                str(rotation),
                layout,
                prompt(case, rotation, layout),
            ):
                h.update(b"\0" + value.encode("utf-8"))
    return h.hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    items = cases(DATA)
    save(args.output, args.model, items, configs=CONFIGS, protocol=digest(items))
