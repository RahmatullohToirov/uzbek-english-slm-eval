"""Audit cached replication responses against the runtime's native greedy sampler."""

import argparse
from collections import Counter
from pathlib import Path

from .generate import LIMIT
from .models import MODELS, weights
from .replicate import DATA, STUDY, CONFIGS
from .replication import check
from .responses import read_json
from .run import candidates, encode, open_model
from .tasks import LABELS, cases, prompt


def sample(items):
    # IDs 07–18 cross every label with every arrangement once per skill.
    for c in items:
        i = int(c.scenario[1:]) - 7
        if c.gold == LABELS[i % len(LABELS)]:
            yield c, CONFIGS[i % len(CONFIGS)]


def run(name, folder):
    from llama_cpp import llama_cpp

    raw = read_json(folder / f"{name}.json")
    items = cases(DATA)
    check(raw, name, items)
    table = {tuple(r["key"]): r for r in raw["rows"]}
    counts = Counter()
    max_error = 0.0
    with open_model(weights(name)) as model:
        letters = candidates(model)
        for c, config in sample(items):
            key = (*c.key, *config)
            ref = table[key]
            prompts = [encode(model, prompt(c, *arr)) for arr in CONFIGS]
            prefix = next(
                i for i, chunk in enumerate(zip(*prompts)) if len(set(chunk)) > 1
            )
            ids = prompts[CONFIGS.index(config)]
            model.reset()
            # Preserve the batch boundary, but recompute the prefix from scratch.
            model.eval(ids[:prefix])
            model.eval(ids[prefix:])
            scores = [float(model._ctx.get_logits()[idx]) for idx in letters]
            error = max(abs(a - b) for a, b in zip(scores, ref["logits"], strict=True))
            if not error <= 1e-4:
                raise ValueError(f"Changed first-step logits for {key}: {error}")
            max_error = max(max_error, error)
            output = []
            for step in range(LIMIT):
                token = model.sample(temp=0.0, repeat_penalty=1.0)
                output.append(token)
                if llama_cpp.llama_vocab_is_eog(model._model.vocab, token):
                    break
                if step + 1 < LIMIT:
                    model.eval([token])
            if output != ref["output"]:
                raise ValueError(f"Changed greedy tokens for {key}")
            counts[c.lang] += 1
    print(
        f"{name} · token sequences matched {sum(counts.values())} · English {counts['en']} · Uzbek {counts['uz']} · maximum logit difference {max_error:.8g}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--input", type=Path, default=STUDY / "raw")
    args = parser.parse_args()
    run(args.model, args.input)
