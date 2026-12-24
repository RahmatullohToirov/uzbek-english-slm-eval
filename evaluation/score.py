"""Validate raw predictions and aggregate over answer rotations and paired scenarios."""

import json
import math
import random
from dataclasses import dataclass
from statistics import fmean

from .models import MODELS
from .tasks import LABELS, LANGS, ORDERS, Case, protocol_id


@dataclass(frozen=True)
class Decision:
    case: Case
    rotations: tuple
    choice: str
    tokens: float

    @property
    def correct(self):
        return self.choice == self.case.gold

    @property
    def stable(self):
        return len(set(self.rotations)) == 1 and self.rotations[0] != "tie"


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Repeated JSON field")
    return data


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def winner(logits):
    best = max(logits)
    return LABELS[logits.index(best)] if logits.count(best) == 1 else "tie"


def decide(case, rows):
    # Map letter logits to the canonical semantic order before averaging.
    mapped = [
        [row["logits"][order.index(label)] for label in LABELS]
        for row, order in zip(rows, ORDERS, strict=True)
    ]
    mean = [fmean(values) for values in zip(*mapped)]
    return Decision(
        case, tuple(map(winner, mapped)), winner(mean), fmean(r["tokens"] for r in rows)
    )


def validate(raw, items):
    name = raw["model"]
    if name not in MODELS or raw["weights"] != MODELS[name].sha256:
        raise ValueError("Unknown model or mismatched weights")
    if raw["protocol"] != protocol_id(items):
        raise ValueError("Stale data or prompts")
    env = raw["environment"]
    ids = env["answer_token_ids"]
    if (
        len(ids) != 3
        or len(set(ids)) != 3
        or not all(type(i) is int and i >= 0 for i in ids)
    ):
        raise ValueError("Invalid answer token IDs")
    if any(
        not number(env[k]) or env[k] <= 0
        for k in ("context", "model_bytes", "peak_rss_mib", "threads")
    ):
        raise ValueError("Invalid resource metadata")
    expected = {(*c.key, i) for c in items for i in range(len(ORDERS))}
    rows = {}
    for row in raw["rows"]:
        key = tuple(row["key"])
        if key not in expected or type(key[-1]) is not int or key in rows:
            raise ValueError(f"Unexpected or duplicate prompt {key}")
        if len(row["logits"]) != 3 or not all(map(number, row["logits"])):
            raise ValueError(f"Expected three finite logits for {key}")
        if type(row["tokens"]) is not int or not 0 < row["tokens"] < env["context"]:
            raise ValueError(f"Invalid prompt length for {key}")
        rows[key] = row
    if rows.keys() != expected:
        raise ValueError("Incomplete prompt matrix")
    timing_keys = [tuple(row["key"]) for row in raw["timings"]]
    if timing_keys != [c.key for c in items if c.scenario.endswith("01")] or any(
        not number(t["ms"]) or t["ms"] <= 0 for t in raw["timings"]
    ):
        raise ValueError("Invalid timing sample")
    return [
        decide(case, [rows[*case.key, i] for i in range(len(ORDERS))]) for case in items
    ]


def read(path, items):
    raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    return raw, validate(raw, items)


def scenario_scores(decisions, lang):
    grouped = {}
    for d in decisions:
        if d.case.lang == lang:
            grouped.setdefault(d.case.scenario, []).append(int(d.correct))
    return {s: fmean(v) for s, v in grouped.items()}


def interval(a, b, draws=5000):
    """Bootstrap matched scenario-level differences A minus B."""
    if not a or a.keys() != b.keys():
        raise ValueError("Scenario IDs must match")
    values = [a[k] - b[k] for k in sorted(a)]
    rng = random.Random(42)
    samples = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(draws))
    return fmean(values), samples[int(0.025 * draws)], samples[int(0.975 * draws)]


def paired(decisions):
    maps = [
        {(d.case.scenario, d.case.gold): d for d in decisions if d.case.lang == lang}
        for lang in LANGS
    ]
    en, uz = maps
    if not en or en.keys() != uz.keys():
        raise ValueError("Missing translations")
    return [(en[k], uz[k]) for k in sorted(en)]
