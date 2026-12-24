import copy
import json
import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from evaluation.contrast import CONFIGS, aggregate, reading, validate
from evaluation.explorer import build
from evaluation.layouts import LAYOUTS
from evaluation.study import STUDY, load_runs, write
from evaluation.tasks import LABELS, LETTERS, ORDERS, cases, prompt


def reading_for(r, layout, values, control=(0, 0, 0)):
    row = {
        "key": ["f01", "en", "supported", r, layout],
        "logits": values,
        "top_id": values.index(max(values)),
        "log_z": math.log(1 + sum(map(math.exp, values))),
    }
    return reading(row, {"logits": control}, [0, 1, 2])


class LayoutDesignTest(unittest.TestCase):
    def test_crossing_breaks_letter_position_coupling(self):
        first = cases()[0]
        texts = {prompt(first, r, layout) for r, layout in CONFIGS}
        self.assertEqual(len(texts), 9)
        assignments = Counter(
            (label, layout[j], j)
            for r, layout in CONFIGS
            for j, label in enumerate(ORDERS[r])
        )
        self.assertEqual(len(assignments), 27)
        self.assertEqual(set(assignments.values()), {1})
        for r in range(3):
            self.assertEqual(prompt(first, r), prompt(first, r, "ABC"))
        for invalid in ("AB", "AAA", "CAD"):
            with self.assertRaises(ValueError):
                prompt(first, 0, invalid)

    def test_constant_letter_and_constant_row_are_distinct(self):
        by_letter = []
        by_row = []
        for r, layout in CONFIGS:
            by_letter.append(reading_for(r, layout, [1, 0, 0]))
            by_row.append(
                reading_for(r, layout, [int(c == layout[0]) for c in LETTERS])
            )
        self.assertEqual({v.letter for v in by_letter}, {"A"})
        self.assertEqual({v.position for v in by_letter}, {1, 2, 3})
        self.assertEqual({v.letter for v in by_row}, set(LETTERS))
        self.assertEqual({v.position for v in by_row}, {1})
        for views in (by_letter, by_row):
            self.assertEqual(aggregate([v.scores for v in views]), "tie")

    def test_label_invariance_and_matched_calibration(self):
        for label in LABELS:
            for r, layout in CONFIGS:
                truth = layout[ORDERS[r].index(label)]
                clean = [int(c == truth) for c in LETTERS]
                self.assertEqual(reading_for(r, layout, clean).meaning, label)
                baseline = [8, 2, -1]
                biased = [a + b for a, b in zip(clean, baseline)]
                item = reading_for(r, layout, biased, baseline)
                self.assertEqual(item.letter, "A")
                self.assertEqual(aggregate([item.adjusted]), label)

    def test_ties_and_probability_outside_choices(self):
        result = reading_for(1, "BCA", [0, 0, 0])
        self.assertEqual(
            (result.letter, result.position, result.meaning), ("tie", 0, "tie")
        )
        self.assertAlmostEqual(result.mass, 0.75)


class LayoutReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = cases()
        cls.runs = load_runs()
        cls.raw = json.loads((STUDY / "raw/smol-q8.json").read_text())

    def test_pilot_scores_and_independent_arrangements(self):
        for name, results in self.runs.items():
            self.assertEqual(len(results), len(self.items))
            for result in results:
                self.assertEqual(
                    [(v.rotation, v.layout) for v in result.readings], list(CONFIGS)
                )
                for v in result.readings:
                    self.assertTrue(0 <= v.mass <= 1)
                    if v.top != "other":
                        self.assertEqual(v.top, v.letter)
        self.assertEqual(len(LAYOUTS), 3)

    def test_blanks_required_and_rows_unique(self):
        raw = copy.deepcopy(self.raw)
        control = raw["rows"].pop(0)
        self.assertEqual(control["key"][0], "blank")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            validate(raw, self.items, "smol-q8")
        raw["rows"].extend([control, control])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(raw, self.items, "smol-q8")

    def test_inconsistent_metadata_and_corrupt_predictions(self):
        for field, value in (("protocol", "old"), ("weights", "different")):
            with self.assertRaises(ValueError):
                validate({**self.raw, field: value}, self.items, "smol-q8")
        for field, value in (
            ("top_id", -1),
            ("log_z", 0),
            ("log_z", float("nan")),
            ("logits", [1, 2, False]),
            ("tokens", 999),
        ):
            raw = copy.deepcopy(self.raw)
            raw["rows"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(raw, self.items, "smol-q8")

    def test_offline_explorer_scores_and_tokens(self):
        payload = build(self.runs)
        for name, results in self.runs.items():
            for result in results:
                key = "/".join(result.case.key)
                views = payload["outputs"][name][key]["views"]
                for view, v in zip(views, result.readings, strict=True):
                    self.assertEqual(view[0], v.letter)
                    self.assertEqual(
                        view[1] in LETTERS and len(view[1]) == 1, v.top != "other"
                    )
                    self.assertAlmostEqual(sum(view[3:]), 100, places=4)
                    self.assertAlmostEqual(view[2], 100 * v.mass, places=5)

    def test_report_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write(folder, self.runs)
            for name in ("prompts.tsv", "cases.tsv", "summary.md", "first-tokens.svg"):
                self.assertEqual(
                    (folder / name).read_bytes(), (STUDY / name).read_bytes()
                )
