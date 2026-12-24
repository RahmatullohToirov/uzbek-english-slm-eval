"""Replay the letter placement study without importing the model runtime."""

import json
import math
from dataclasses import dataclass
from statistics import fmean

from .layouts import BLANKS, LAYOUTS, digest
from .models import MODELS
from .score import number, unique, winner
from .tasks import LABELS, LETTERS, ORDERS, Case

CONFIGS = tuple((r, layout) for r in range(len(ORDERS)) for layout in LAYOUTS)


@dataclass(frozen=True)
class Reading:
    rotation: int
    layout: str
    letter: str
    position: int
    meaning: str
    top: str
    top_id: int
    mass: float
    scores: tuple
    adjusted: tuple


@dataclass(frozen=True)
class Result:
    case: Case
    readings: tuple
    original: str
    crossed: str
    calibrated: str


def validate(raw, items, name):
    if raw["model"] != name or raw["weights"] != MODELS[name].sha256:
        raise ValueError("Model or weight hash mismatch")
    if raw["protocol"] != digest(items):
        raise ValueError("Stale layout prompts")
    env = raw["environment"]
    ids = env["answer_token_ids"]
    size = env["vocab_size"]
    if (
        type(size) is not int
        or size < 3
        or len(ids) != 3
        or any(type(i) is not int or not 0 <= i < size for i in ids)
        or len(set(ids)) != 3
    ):
        raise ValueError("Invalid candidate token IDs")
    expected = {(*c.key, r, layout) for c in [*BLANKS, *items] for r, layout in CONFIGS}
    rows = {}
    for row in raw["rows"]:
        k = tuple(row["key"])
        if k not in expected or type(k[-2]) is not int or k in rows:
            raise ValueError(f"Unexpected or duplicate key {k}")
        values = row["logits"]
        if len(values) != 3 or not all(number(v) for v in [*values, row["log_z"]]):
            raise ValueError("Expected finite logits and normalizer")
        if type(row["tokens"]) is not int or not 0 < row["tokens"] < env["context"]:
            raise ValueError("Invalid token count")
        best = row["top_id"]
        if type(best) is not int or not 0 <= best < size:
            raise ValueError("Invalid vocabulary index")
        if best in ids and values[ids.index(best)] != max(values):
            raise ValueError("Vocabulary winner disagrees with candidate logits")
        if max(values) > row["log_z"] or candidate_mass(row) > 1 + 1e-9:
            raise ValueError("Invalid probability mass")
        rows[k] = row
    if expected != rows.keys():
        raise ValueError("Incomplete grid or missing blank controls")
    return rows


def candidate_mass(row):
    return math.fsum(math.exp(v - row["log_z"]) for v in row["logits"])


def reading(row, control, ids):
    """Logits are always stored in ABC token order, even for BCA and CAB."""
    rotation, layout = row["key"][-2:]
    order = ORDERS[rotation]
    raw = row["logits"]
    offsets = control["logits"]
    indices = [LETTERS.index(layout[order.index(label)]) for label in LABELS]
    scores = tuple(raw[i] for i in indices)
    adjusted = tuple(raw[i] - offsets[i] for i in indices)
    meaning = winner(scores)
    position = order.index(meaning) + 1 if meaning in order else 0
    letter = layout[position - 1] if position else "tie"
    top = row["top_id"]
    return Reading(
        rotation,
        layout,
        letter,
        position,
        meaning,
        LETTERS[ids.index(top)] if top in ids else "other",
        top,
        candidate_mass(row),
        scores,
        adjusted,
    )


def aggregate(vectors):
    return winner([fmean(column) for column in zip(*vectors, strict=True)])


def evaluate(items, rows, ids):
    results = []
    for case in items:
        views = tuple(
            reading(
                rows[*case.key, r, layout],
                rows["blank", case.lang, "none", r, layout],
                ids,
            )
            for r, layout in CONFIGS
        )
        results.append(
            Result(
                case,
                views,
                aggregate([v.scores for v in views if v.layout == LETTERS]),
                aggregate([v.scores for v in views]),
                aggregate([v.adjusted for v in views]),
            )
        )
    return results


def load_run(path, items, name, reference=None):
    raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    rows = validate(raw, items, name)
    if reference is not None:
        from .score import read

        pilot, _ = read(reference, items)
        if (
            pilot["model"] != name
            or pilot["environment"]["answer_token_ids"]
            != raw["environment"]["answer_token_ids"]
        ):
            raise ValueError("Incompatible pilot")
        for original in pilot["rows"]:
            match = rows[*original["key"], LETTERS]
            if any(match[k] != original[k] for k in ("tokens", "logits")):
                raise ValueError(f"Pilot control changed for {original['key']}")
    return evaluate(items, rows, raw["environment"]["answer_token_ids"])
