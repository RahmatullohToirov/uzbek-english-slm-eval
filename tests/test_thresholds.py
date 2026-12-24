"""Check each threshold label independently against possible numeric worlds."""

import operator
import json
import unittest
from collections import Counter
from evaluation import thresholds as suite
from evaluation.models import MODELS
from evaluation.score import read
from evaluation.tasks import ROOT, prompt


class ThresholdTests(unittest.TestCase):
    def test_truth_table(self):
        ops = {
            ("lower", "strict"): operator.gt,
            ("lower", "inclusive"): operator.ge,
            ("upper", "strict"): operator.lt,
            ("upper", "inclusive"): operator.le,
        }
        for r in suite.examples():
            op = ops[r["direction"], r["rule"]]
            values = [op(n, r["limit"]) for n in r["values"]]
            label = (
                "supported" if all(values) else "unknown" if any(values) else "refuted"
            )
            self.assertEqual(r["label"], label)
            self.assertIn(str(r["limit"]), r["hypothesis"])
            self.assertTrue(all(str(v) in r["premise"] for v in r["values"]))

    def test_pair_structure(self):
        items = suite.items()
        self.assertEqual(len({c.key for c in items}), 256)
        self.assertEqual(len({prompt(c, r) for c in items for r in range(3)}), 768)
        for a, b in zip(items[::2], items[1::2], strict=True):
            self.assertEqual(a.facts, b.facts)
            self.assertNotEqual(a.claim, b.claim)
            self.assertEqual(a.gold != b.gold, "/equal/" in a.scenario)
        self.assertEqual(
            Counter(c.gold for c in items),
            {"supported": 96, "refuted": 96, "unknown": 64},
        )

    def test_export(self):
        with (ROOT / "data/thresholds.jsonl").open() as f:
            self.assertEqual(list(map(json.loads, f)), list(suite.examples()))

    def test_model_coverage_and_equality(self):
        for model in MODELS:
            raw, decisions = read(
                ROOT / f"experiments/thresholds/raw/{model}.json", suite.items()
            )
            self.assertEqual(len(raw["rows"]), 768)
            self.assertEqual(len(list(suite.paired(decisions))), 128)
            for lang in ("uz", "en"):
                c = suite.counts(decisions, lang)
                self.assertEqual(c["equal"], 0)
                self.assertEqual(c["both"], sum(c[p] for p in suite.POSITIONS))
            with self.assertRaises(ValueError):
                list(suite.paired(decisions[:-1]))
            with self.assertRaises(ValueError):
                list(suite.paired(decisions + [decisions[0]]))
