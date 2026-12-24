"""Decode the observed first-token IDs with the pinned local tokenizers."""

import argparse
import json
from pathlib import Path

from .contrast import validate
from .models import MODELS, weights
from .run import open_model
from .score import unique
from .study import STUDY
from .tasks import cases


def pieces(folder):
    items = cases()
    out = {}
    for name in MODELS:
        raw = json.loads(
            (folder / (name + ".json")).read_text(encoding="utf-8"),
            object_pairs_hook=unique,
        )
        validate(raw, items, name)
        ids = set(raw["environment"]["answer_token_ids"]) | {
            r["top_id"] for r in raw["rows"]
        }
        with open_model(weights(name)) as llm:
            out[name] = {
                str(i): llm.detokenize([i], special=True).decode(
                    "utf-8", errors="backslashreplace"
                )
                for i in sorted(ids)
            }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=STUDY / "raw")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = json.dumps(pieces(args.input), ensure_ascii=False, indent=2)
    args.output.write_text(payload + "\n", encoding="utf-8")
