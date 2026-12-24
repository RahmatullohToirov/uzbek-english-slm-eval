import copy
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from evaluation.models import MODELS
from evaluation.score import read, validate, paired, scenario_scores
from evaluation.tasks import ROOT, cases
from evaluation.report import write


class ReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = cases()
        cls.runs = {
            name: read(ROOT / "results/raw" / (name + ".json"), cls.items)
            for name in MODELS
        }
        cls.sample = cls.runs["smol-q8"][0]

    def test_all_models_cover_same_pairs(self):
        for name, (raw, rows) in self.runs.items():
            self.assertEqual(name, raw["model"])
            self.assertEqual(len(paired(rows)), 72)
            self.assertEqual(len(scenario_scores(rows, "en")), 24)
            self.assertEqual(len(raw["rows"]), 432)

    def test_reject_missing_and_duplicated_predictions(self):
        raw = copy.deepcopy(self.sample)
        row = raw["rows"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            validate(raw, self.items)
        raw["rows"].extend([row, row])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(raw, self.items)

    def test_fail_closed_on_wrong_model_prompt_or_logits(self):
        for field in ["model", "protocol", "weights"]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate({**self.sample, field: "mismatched"}, self.items)
        for value in [False, None, "2", float("nan"), float("inf")]:
            sample = copy.deepcopy(self.sample)
            sample["rows"][0]["logits"][0] = value
            with self.assertRaisesRegex(ValueError, "finite"):
                validate(sample, self.items)

    def test_id_order_independent(self):
        raw = copy.deepcopy(self.sample)
        raw["rows"].reverse()
        self.assertEqual(validate(raw, self.items), self.runs["smol-q8"][1])

    def test_scoring_preserves_full_precision(self):
        raw = json.loads(json.dumps(self.sample, allow_nan=False))
        self.assertEqual(validate(raw, self.items), self.runs["smol-q8"][1])

    def test_rebuild_published_report(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            write(out, self.runs)
            for name in ("summary.md", "decisions.tsv", "accuracy.svg"):
                self.assertEqual(
                    (ROOT / "results" / name).read_bytes(), (out / name).read_bytes()
                )
            ET.parse(out / "accuracy.svg")
