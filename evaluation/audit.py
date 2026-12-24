"""Check prompt caching by evaluating a subset of rotations from empty contexts."""

import argparse
from contextlib import closing

from .models import MODELS, weights
from .run import CONTEXT, THREADS, candidates, encode, evaluate_case
from .tasks import ORDERS, cases, prompt


def audit(name, all_uz=False):
    from llama_cpp import Llama

    count = 0
    difference = 0.0
    with closing(
        Llama(
            model_path=str(weights(name)),
            n_ctx=CONTEXT,
            n_batch=CONTEXT,
            n_threads=THREADS,
            n_threads_batch=THREADS,
            n_gpu_layers=0,
            offload_kqv=False,
            seed=42,
            verbose=False,
        )
    ) as llm:
        letters = candidates(llm)
        for c in cases():
            if not (c.scenario.endswith("01") or (all_uz and c.lang == "uz")):
                continue
            cached = evaluate_case(llm, c, letters)
            prompts = [encode(llm, prompt(c, r)) for r in range(len(ORDERS))]
            start = next(
                i for i, group in enumerate(zip(*prompts)) if len(set(group)) > 1
            )
            for row, ids in zip(cached, prompts, strict=True):
                llm.reset()
                # Same batch boundaries isolate cache reuse from batching effects.
                llm.eval(ids[:start])
                llm.eval(ids[start:])
                actual = [float(llm._ctx.get_logits()[i]) for i in letters]
                error = max(
                    abs(a - b) for a, b in zip(row["logits"], actual, strict=True)
                )
                if not error <= 1e-4:
                    raise ValueError(f"{row['key']} logit difference {error}")
                difference = max(difference, error)
                count += 1
    print(
        f"{name} · {count} prompts checked · maximum absolute logit difference {difference:.8g}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument(
        "--all-uz", action="store_true", help="Also check every Uzbek prompt"
    )
    args = parser.parse_args()
    audit(args.model, args.all_uz)
