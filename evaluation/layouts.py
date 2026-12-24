"""Cross the answer letters with the order of the three meanings."""

import argparse
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

from .models import MODELS, weights
from .run import CONTEXT, THREADS, candidates, evaluate_case, open_model
from .tasks import LANGS, LETTERS, ORDERS, Case, cases, prompt, protocol_id

LAYOUTS = tuple(LETTERS[i:] + LETTERS[:i] for i in range(3))
BLANKS = tuple(Case("blank", "control", lang, "none", "...", "...") for lang in LANGS)


def digest(items):
    h = hashlib.sha256(protocol_id(items).encode())
    for c in [*BLANKS, *items]:
        for layout in LAYOUTS:
            for rotation in range(len(ORDERS)):
                h.update(prompt(c, rotation, layout).encode() + b"\0")
    return h.hexdigest()


def run(name):
    items = cases()
    with open_model(weights(name)) as llm:
        letters = candidates(llm)
        rows = []
        for i, c in enumerate([*BLANKS, *items]):
            for layout in LAYOUTS:
                for entry in evaluate_case(llm, c, letters, layout, diagnostics=True):
                    entry["key"].append(layout)
                    rows.append(entry)
            if (i - 1) % 12 == 0:
                print(f"{name} · {i - 1}/{len(items)} cases + controls", flush=True)
        return {
            "protocol": digest(items),
            "model": name,
            "weights": MODELS[name].sha256,
            "environment": {
                "python": platform.python_version(),
                "llama_cpp_python": version("llama-cpp-python"),
                "system": platform.system(),
                "machine": platform.machine(),
                "threads": THREADS,
                "context": CONTEXT,
                "gpu_layers": 0,
                "offload_kqv": False,
                "answer_token_ids": letters,
                "vocab_size": llm.n_vocab(),
            },
            "rows": rows,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose an unused path to preserve previous measurements.")
    data = json.dumps(run(args.model), allow_nan=False, separators=(",", ":"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(data + "\n")
