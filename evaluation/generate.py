"""Greedy, unconstrained continuations of the matched letter-placement prompts."""

import argparse
import base64
import json
import platform
from importlib.metadata import version
from pathlib import Path

from .layouts import LAYOUTS, digest
from .models import MODELS, weights
from .run import CONTEXT, THREADS, candidates, encode, open_model
from .tasks import ORDERS, cases, prompt

LIMIT = 24


def decode(llm, ends, letters, limit, diagnostics=None):
    import numpy as np

    ids = []
    initial = None
    for i in range(limit):
        scores = np.ctypeslib.as_array(llm._ctx.get_logits(), shape=(llm.n_vocab(),))
        token = int(scores.argmax())
        if not np.isfinite(scores[token]):
            raise ValueError("Non-finite winning logit")
        if i == 0:
            initial = [float(scores[k]) for k in letters]
            if diagnostics is not None:
                shifted = scores.astype(np.float64) - float(scores[token])
                diagnostics["log_z"] = float(scores[token]) + float(
                    np.log(np.exp(shifted).sum())
                )
        ids.append(token)
        if token in ends:
            break
        if i + 1 < limit:
            llm.eval([token])
    return ids, initial


def continuations(llm, case, layout, ends, letters, limit):
    # Preserve the exact evaluation batch boundaries of the first-token study.
    variants = [encode(llm, prompt(case, r, layout)) for r in range(len(ORDERS))]
    if max(map(len, variants)) + limit > CONTEXT:
        raise ValueError("Insufficient context for this response")
    prefix = next(i for i, group in enumerate(zip(*variants)) if len(set(group)) > 1)
    llm.reset()
    llm.eval(variants[0][:prefix])
    for rotation, ids in enumerate(variants):
        llm.n_tokens = prefix
        llm.eval(ids[prefix:])
        tokens, initial = decode(llm, ends, letters, limit)
        yield {
            "key": [*case.key, rotation, layout],
            "tokens": len(ids),
            "logits": initial,
            "output": tokens,
        }


def crossed(llm, case, configs, ends, letters, limit):
    """Evaluate an explicit subset of arrangements from one common case prefix."""
    prompts = [encode(llm, prompt(case, r, layout)) for r, layout in configs]
    if max(map(len, prompts)) + limit > CONTEXT:
        raise ValueError("Insufficient context for this response")
    prefix = next(i for i, group in enumerate(zip(*prompts)) if len(set(group)) > 1)
    llm.reset()
    llm.eval(prompts[0][:prefix])
    for (rotation, layout), ids in zip(configs, prompts, strict=True):
        llm.n_tokens = prefix
        llm.eval(ids[prefix:])
        row = {"key": [*case.key, rotation, layout], "tokens": len(ids)}
        row["output"], row["logits"] = decode(llm, ends, letters, limit, row)
        yield row


def run(name, items, limit=LIMIT, *, configs=None, protocol=None):
    from llama_cpp import llama_cpp

    with open_model(weights(name)) as llm:
        letters = candidates(llm)
        size = llm.n_vocab()
        ends = {
            i for i in range(size) if llama_cpp.llama_vocab_is_eog(llm._model.vocab, i)
        }
        if not ends:
            raise ValueError("No end-of-generation tokens")
        rows = []
        pieces = {}
        for i, c in enumerate(items, 1):
            if configs is None:
                batches = (
                    continuations(llm, c, layout, ends, letters, limit)
                    for layout in LAYOUTS
                )
            else:
                batches = (crossed(llm, c, configs, ends, letters, limit),)
            for batch in batches:
                for row in batch:
                    content = [t for t in row["output"] if t not in ends]
                    for token in content:
                        if token not in pieces:
                            pieces[token] = llm.detokenize([token], special=True)
                    if b"".join(pieces[t] for t in content) != llm.detokenize(
                        content, special=True
                    ):
                        raise ValueError("Token bytes do not reconstruct the response")
                    rows.append(row)
            if i % 6 == 0:
                print(
                    f"{name} · {i}/{len(items)} cases · {len(rows)} responses",
                    flush=True,
                )
        return {
            "protocol": protocol if configs else digest(items),
            "model": name,
            "weights": MODELS[name].sha256,
            "decoder": {"method": "greedy", "limit": limit, "end_ids": sorted(ends)},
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
                "vocab_size": size,
            },
            "pieces": {
                str(k): base64.b64encode(v).decode("ascii")
                for k, v in sorted(pieces.items())
            },
            "rows": rows,
        }


def save(path, name, items, limit=LIMIT, *, configs=None, protocol=None):
    if path.exists():
        raise FileExistsError("Choose a new output to preserve prior runs")
    payload = json.dumps(
        run(name, items, limit, configs=configs, protocol=protocol),
        allow_nan=False,
        separators=(",", ":"),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    save(args.output, args.model, cases())
