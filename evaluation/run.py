"""Run a pinned GGUF model on CPU and save the three candidate logits per prompt."""

import argparse
import json
import platform
import resource
import sys
import time
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

from .models import MODELS, weights
from .tasks import LETTERS, ORDERS, cases, prompt, protocol_id

CONTEXT = 384
THREADS = 4


def encode(llm, text):
    ids = llm.tokenize(text.encode("utf-8"), add_bos=False, special=True)
    if len(ids) >= CONTEXT:
        raise ValueError("Prompt too long. Truncation would invalidate the comparison.")
    return ids


def candidates(llm):
    ids = []
    for letter in LETTERS:
        tokens = llm.tokenize(letter.encode("ascii"), add_bos=False)
        if len(tokens) != 1:
            raise ValueError(f"Expected one token for {letter}")
        ids.append(tokens[0])
    if len(set(ids)) != 3:
        raise ValueError("The letters must have distinct token IDs")
    return ids


def evaluate_case(llm, case, letters, layout=LETTERS, *, diagnostics=False):
    """Evaluate the shared prefix once. Each option arrangement starts at its end."""
    texts = [prompt(case, r, layout) for r in range(len(ORDERS))]
    variants = [encode(llm, text) for text in texts]
    prefix = next(i for i, values in enumerate(zip(*variants)) if len(set(values)) > 1)
    llm.reset()
    llm.eval(variants[0][:prefix])
    rows = []
    for rotation, tokens in enumerate(variants):
        # In llama-cpp-python 0.3.16 eval clears KV entries from n_tokens onward.
        llm.n_tokens = prefix
        llm.eval(tokens[prefix:])
        # Only the last position is needed. Avoid allocating all token-by-vocabulary scores.
        logits = llm._ctx.get_logits()
        rows.append(
            {
                "key": [*case.key, rotation],
                "tokens": len(tokens),
                "logits": [float(logits[i]) for i in letters],
            }
        )
        if diagnostics:
            import numpy as np

            # Copy summary statistics before the next eval overwrites the buffer.
            vocab = np.ctypeslib.as_array(logits, shape=(llm.n_vocab(),))
            best = int(vocab.argmax())
            if not np.isfinite(vocab[best]):
                raise ValueError("Invalid vocabulary logits")
            shifted = vocab.astype(np.float64) - float(vocab[best])
            rows[-1].update(
                top_id=best,
                log_z=float(vocab[best] + np.log(np.exp(shifted).sum())),
            )
    return rows


def measure(llm, items):
    """Measure whole-prompt CPU evaluation separately from the prefix-sharing run."""
    selected = [case for case in items if case.scenario.endswith("01")]
    if not selected:
        return []
    encoded = [encode(llm, prompt(case, 0)) for case in selected]
    llm.reset()
    llm.eval(encoded[0])
    measurements = []
    for case, ids in zip(selected, encoded):
        llm.reset()
        start = time.perf_counter_ns()
        llm.eval(ids)
        elapsed = time.perf_counter_ns() - start
        measurements.append({"key": list(case.key), "ms": round(elapsed / 1e6, 3)})
    return measurements


def open_model(path):
    from llama_cpp import Llama

    return closing(
        Llama(
            model_path=str(path),
            n_ctx=CONTEXT,
            n_batch=CONTEXT,
            n_threads=THREADS,
            n_threads_batch=THREADS,
            n_gpu_layers=0,
            offload_kqv=False,
            seed=42,
            verbose=False,
        )
    )


def run(name, items=None):
    path = weights(name)
    if items is None:
        items = cases()
    with open_model(path) as llm:
        letters = candidates(llm)
        print(name, "A/B/C tokens", letters, flush=True)
        rows = []
        for i, case in enumerate(items, 1):
            rows.extend(evaluate_case(llm, case, letters))
            if i % 12 == 0:
                print(f"{name}: {i}/{len(items)} cases", flush=True)
        times = measure(llm, items)
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "protocol": protocol_id(items),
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
            "model_bytes": path.stat().st_size,
            "peak_rss_mib": round(
                peak / (1048576 if sys.platform == "darwin" else 1024), 1
            ),
        },
        "timings": times,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=MODELS)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--thresholds",
        action="store_true",
        help="Evaluate the separate numerical boundary suite",
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path to preserve prior measurements.")
    if args.thresholds:
        from .thresholds import items

        result = run(args.name, items())
    else:
        result = run(args.name)
    raw = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(raw + "\n")


if __name__ == "__main__":
    main()
