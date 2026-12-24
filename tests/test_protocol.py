import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

from evaluation.models import MODELS, verified
from evaluation.run import encode, candidates, CONTEXT
from evaluation.score import decide, interval, unique, winner
from evaluation.tasks import (
    cases,
    DATA,
    LABELS,
    LANGS,
    ORDERS,
    SKILLS,
    prompt,
    protocol_id,
)


class CorpusTest(unittest.TestCase):
    def test_fully_crossed(self):
        data = cases()
        self.assertEqual(len(data), 144)
        self.assertEqual(len({c.key for c in data}), len(data))
        counts = Counter((c.lang, c.skill, c.gold) for c in data)
        self.assertEqual(
            counts,
            {
                (lang, skill, label): 6
                for lang in LANGS
                for skill in SKILLS
                for label in LABELS
            },
        )
        self.assertEqual(len({prompt(c, r) for c in data for r in range(3)}), 432)
        for c in data:
            variants = [
                item
                for item in data
                if (item.scenario, item.lang) == (c.scenario, c.lang)
            ]
            self.assertEqual({item.claim for item in variants}, {c.claim})
            self.assertEqual(len({item.facts for item in variants}), 3)

    def test_reject_missing_or_repeated_rows_and_bad_fields(self):
        lines = DATA.read_text().splitlines()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.tsv"
            for broken in [
                lines[:2],
                lines + [lines[-1]],
                lines[:2] + [lines[2] + "\textra"],
                [lines[0], lines[1].replace("lookup", "invalid"), lines[2]],
            ]:
                path.write_text("\n".join(broken))
                with self.assertRaises(ValueError):
                    cases(path)

    def test_no_gold_or_identifier_in_template(self):
        c = cases()[0]
        wrong = replace(c, scenario="z99", skill="rules", gold="unknown")
        for r in range(3):
            self.assertEqual(prompt(c, r), prompt(wrong, r))
        self.assertNotEqual(protocol_id([c]), protocol_id([wrong]))
        self.assertNotEqual(
            protocol_id([c]), protocol_id([replace(c, facts="changed")])
        )

    def test_code_positions_are_balanced(self):
        for label in LABELS:
            self.assertEqual(sorted(row.index(label) for row in ORDERS), [0, 1, 2])


class DecisionTest(unittest.TestCase):
    def test_semantic_label_recovers_from_rotations(self):
        for c in cases():
            rows = [
                {"logits": [3 if x == c.gold else 0 for x in order], "tokens": 32}
                for order in ORDERS
            ]
            decision = decide(c, rows)
            self.assertTrue(decision.correct)
            self.assertTrue(decision.stable)

    def test_always_a_is_not_consistent_or_correct_by_tiebreak(self):
        d = decide(cases()[0], [{"logits": [3, 0, 0], "tokens": 42}] * 3)
        self.assertEqual(d.rotations, LABELS)
        self.assertEqual(d.choice, "tie")
        self.assertFalse(d.stable)
        self.assertFalse(d.correct)
        self.assertEqual(winner([2, 2, 1]), "tie")

    def test_logits_not_majority_vote(self):
        # Two narrow wins for supported and a strong vote for refuted.
        d = decide(
            cases()[0],
            [{"logits": v, "tokens": 42} for v in ([1, 0, 0], [0, 0, 1], [0, 0, 5])],
        )
        self.assertEqual(d.rotations, ("supported", "supported", "refuted"))
        self.assertEqual(d.choice, "refuted")

    def test_intervals_preserve_scenario_pairing(self):
        a = {"x": 1.0, "y": 0.5}
        b = {"y": 0.25, "x": 0.75}
        self.assertEqual(interval(a, b, 100), (0.25, 0.25, 0.25))
        with self.assertRaisesRegex(ValueError, "match"):
            interval(a, {"x": 0.9})

    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):
            unique([("a", 1), ("a", 2)])


class InferenceTest(unittest.TestCase):
    def test_require_single_token_and_no_truncation(self):
        model = Mock()
        model.tokenize.return_value = [2, 3]
        with self.assertRaisesRegex(ValueError, "one token"):
            candidates(model)
        model.tokenize.return_value = [4]
        with self.assertRaisesRegex(ValueError, "distinct"):
            candidates(model)
        model.tokenize.return_value = [2] * CONTEXT
        with self.assertRaisesRegex(ValueError, "too long"):
            encode(model, "example")

    def test_incomplete_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.gguf"
            self.assertFalse(verified(path, MODELS["smol-q8"]))
            path.write_bytes(b"partial")
            self.assertFalse(verified(path, MODELS["smol-q8"]))
