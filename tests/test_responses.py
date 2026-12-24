"""Checks for full-output scoring, integrity, pairing and decoding controls."""

import copy
import tempfile
import unittest
from pathlib import Path

from evaluation import budget, responses as r
from evaluation.contrast import CONFIGS
from evaluation.explorer import build
from evaluation.generate import LIMIT
from evaluation.study import load_runs as layout_runs
from evaluation.tasks import LABELS, LANGS, LETTERS, OPTIONS, ORDERS, cases


class FormatTest(unittest.TestCase):
    def test_meanings_follow_displayed_letters(self):
        for lang in LANGS:
            for rotation, layout in CONFIGS:
                for i, letter in enumerate(layout):
                    label = ORDERS[rotation][i]
                    for text in [letter, " \t" + letter + "\n"]:
                        self.assertEqual(
                            r.classify(text, lang, layout, rotation, True),
                            ("letter", label),
                        )
                    self.assertEqual(
                        r.classify(
                            OPTIONS[lang][LABELS.index(label)],
                            lang,
                            layout,
                            rotation,
                            True,
                        ),
                        ("phrase", label),
                    )

    def test_no_substring_or_prefix_credit(self):
        for text in ["", " ", "a", "AB", "A.", "True!", "A. True", "A\nB", "Toʻgʻri"]:
            with self.subTest(text=text):
                self.assertEqual(
                    r.classify(text, "en", "ABC", 0, True), ("other", None)
                )
        for text in ["A", "True", ""]:
            self.assertEqual(r.classify(text, "en", "ABC", 0, False), ("limit", None))

    def test_apostrophes_and_spacing(self):
        for text in ["  to'g'ri ", "TO‘G’RI", "Toʻgʻri"]:
            self.assertEqual(
                r.classify(text, "uz", "CAB", 1, True), ("phrase", "supported")
            )
        self.assertEqual(
            r.classify("Ma’lumot\n yetarli   emas", "uz", "BCA", 2, True),
            ("phrase", "unknown"),
        )

    def test_letter_and_phrase_must_agree_under_rotation(self):
        c = cases()[0]
        self.assertEqual(r.pattern("A. True", "other", c, "ABC", 0), "aligned")
        self.assertEqual(r.pattern("A. True", "other", c, "CAB", 1), "conflict")
        self.assertEqual(r.pattern("A. True!", "other", c, "ABC", 0), "other")
        self.assertEqual(r.pattern("Facts: The", "limit", c, "ABC", 0), "echo")
        self.assertEqual(r.pattern("Facts: The", "other", c, "ABC", 0), "other")
        self.assertEqual(r.pattern("", "limit", c, "ABC", 0), "limit")

    def test_decode_bytes_together_and_exclude_end_token(self):
        c = cases()[0]
        row = {"key": [*c.key, 0, "ABC"], "logits": [2, 3, 2], "output": [5, 6, 0]}

        def decode():
            return r.response(
                row, {5: b"\xca", 6: b"\xbb", 7: b"B"}, {0}, [4, 7, 8], c, 3
            )

        result = decode()
        self.assertEqual((result.text, result.length), ("ʻ", 2))
        row["output"] = [0]
        self.assertEqual((decode().text, decode().kind), ("", "other"))
        row["output"] = [7, 7, 5]
        self.assertEqual((decode().text, decode().kind), ("BB�", "limit"))
        row["output"] = [7, 0]
        row["logits"] = [3, 3, 2]
        self.assertIsNone(decode().candidate)
        self.assertFalse(decode().forced)


class GenerationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = cases()
        cls.smol = r.read_json(r.STUDY / "raw/smol-q8.json")
        cls.long = r.read_json(r.STUDY / "raw/extended/smol-q8.json")
        cls.smols = r.load_runs(names=["smol-q8"])["smol-q8"]

    def test_all_complete_and_consistent_with_layouts(self):
        runs = r.load_runs()
        self.assertEqual(set(runs), set(r.MODELS))
        for records in runs.values():
            self.assertEqual(len(records), 1296)
            for d in records.values():
                self.assertIn(d.kind, r.KINDS)
                self.assertLessEqual(d.strict, d.literal)
                self.assertLessEqual(d.literal, d.expanded)
                if d.detail == "conflict":
                    self.assertIsNone(d.expanded_label)
                if d.detail == "aligned":
                    phrase = d.text.strip().split(". ", 1)[1]
                    _, meaning = r.classify(phrase, d.key[1], d.key[4], d.key[3], True)
                    self.assertEqual(d.expanded_label, meaning)
                self.assertEqual(d.length == LIMIT, d.kind == "limit")

    def test_letter_first_can_overstate_adherence(self):
        sub = [d for d in self.smols.values() if d.key[1] == "en"]
        self.assertEqual(sum(d.first_letter for d in sub), 648)
        self.assertEqual(sum(d.kind == "letter" for d in sub), 100)
        conflicts = [d for d in sub if d.detail == "conflict"]
        self.assertEqual(len(conflicts), 18)
        self.assertEqual({d.key[3:] for d in conflicts}, {(1, "CAB")})

    def test_reject_missing_duplicate_or_modified_rows(self):
        case = self.smol["rows"][0]
        end = self.smol["decoder"]["end_ids"][0]
        for bad in ([], [end, end], [True], [-1], [case["output"][0]], [end] * 25):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                raw = copy.deepcopy(self.smol)
                raw["rows"][0]["output"] = bad
                r.validate(raw, self.items, "smol-q8")
        for rows in (self.smol["rows"][:-1], [case, *self.smol["rows"]]):
            with self.assertRaises(ValueError):
                r.validate({**self.smol, "rows": rows}, self.items, "smol-q8")
        with self.assertRaisesRegex(ValueError, "Missing token bytes"):
            r.validate({**self.smol, "pieces": {}}, self.items, "smol-q8")

    def test_bad_digest_decoder_and_scores_are_rejected(self):
        for section, field, value in (
            ("decoder", "method", "sampling"),
            ("decoder", "end_ids", []),
            ("decoder", "limit", 48),
            ("environment", "context", 16),
            ("environment", "answer_token_ids", [1, 1, 3]),
        ):
            raw = copy.deepcopy(self.smol)
            raw[section][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.validate(raw, self.items, "smol-q8")
        for field in ("weights", "protocol"):
            with self.assertRaises(ValueError):
                r.validate({**self.smol, field: "stale"}, self.items, "smol-q8")
        raw = copy.deepcopy(self.smol)
        raw["rows"][0]["logits"][1] = float("nan")
        with self.assertRaisesRegex(ValueError, "candidate scores"):
            r.validate(raw, self.items, "smol-q8")

    def test_conflicts_share_mapping_across_different_orders(self):
        for name, records in r.load_runs().items():
            conflicts = [d for d in records.values() if d.detail == "conflict"]
            self.assertEqual(
                len(conflicts), {"qwen-q8": 0, "qwen-q4": 24, "smol-q8": 18}[name]
            )
            for d in conflicts:
                rotation, layout = d.key[-2:]
                self.assertEqual(d.text, "A. True")
                self.assertEqual(d.key[1], "en")
                self.assertEqual(ORDERS[rotation][layout.index("A")], "unknown")
                self.assertEqual(ORDERS[rotation][layout.index("B")], "supported")

    def test_first_step_control(self):
        row = self.smol["rows"][0]
        bad = {tuple(row["key"]): {**row, "top_id": -1}}
        with self.assertRaisesRegex(ValueError, "First-token control"):
            r.validate(self.smol, self.items, "smol-q8", bad)

    def test_evidence_sets_require_all_three_labels(self):
        subset = [
            d for d in self.smols.values() if d.key[0] == "n02" and d.key[1] == "uz"
        ]
        self.assertEqual(len(subset), 27)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            r.triples(subset[1:])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            r.triples([subset[0], *subset[:-1]])

    def test_byte_identical_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            r.write(path, r.load_runs())
            pairs = budget.compare(self.smol, self.long)
            self.assertEqual(len(pairs), 108)
            self.assertEqual(sum(b.kind == "limit" for _, b in pairs), 68)
            budget.write(path, pairs)
            for name in ("summary.md", "decisions.tsv", "budget.md", "budget.tsv"):
                self.assertEqual(
                    (path / name).read_bytes(), (r.STUDY / name).read_bytes()
                )

    def test_changed_generation_prefix_fails(self):
        mutated = copy.deepcopy(self.long)
        sequence = mutated["rows"][0]["output"]
        sequence[1] = next(k for k in sequence[:24] if k != sequence[1])
        with self.assertRaisesRegex(ValueError, "prefix changed"):
            budget.compare(self.smol, mutated)

    def test_explorer_matches_each_stored_reply(self):
        payload = build(layout_runs(names=["smol-q8"]))
        self.assertEqual(len(payload["extended"]), 108)
        for k, record in self.smols.items():
            row = payload["outputs"]["smol-q8"]["/".join(k[:3])]
            view = row["replies"][CONFIGS.index(k[3:])]
            self.assertEqual(
                view,
                [
                    record.text,
                    record.kind,
                    record.label,
                    record.length,
                    record.detail,
                    record.expanded,
                ],
            )
            if record.kind == "letter":
                self.assertIn(record.text.strip(), LETTERS)
