"""Offline checks for split integrity, portable files and blinded review."""

import csv
import hashlib
import json
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from evaluation import corpus, review
from evaluation.replicate import DATA, digest
from evaluation.tasks import LABELS, ROOT, cases


class CorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.splits = {name: cases(path) for name, path in corpus.SPLITS.items()}
        cls.examples = corpus.witnesses()

    def test_frozen_replication_inputs(self):
        self.assertEqual(
            hashlib.sha256(DATA.read_bytes()).hexdigest(),
            "4800296d212345670d2c7179ed64a4f7eb9fb4b7bb0d3ab99d3fafb1570b8349",
        )
        self.assertEqual(
            digest(self.splits["replication"]),
            "448c10eb72395ae4e62621038314bb6a6f40819006c024a652b179a9b37d86ee",
        )

    def test_scenario_groups_and_jsonl_roundtrip(self):
        records = corpus.audit(self.splits, self.examples)
        self.assertEqual(len(records), 432)
        counts = Counter(
            (r["split"], r["skill"], r["language"], r["label"]) for r in records
        )
        self.assertEqual(len(counts), 48)
        for (split, _, _, _), n in counts.items():
            self.assertEqual(n, 6 if split == "pilot" else 12)
        self.assertEqual(len(self.examples), 72)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "paired.jsonl"
            corpus.export(out)
            self.assertEqual(
                out.read_bytes(), (ROOT / "data/paired.jsonl").read_bytes()
            )
            self.assertEqual(
                list(map(json.loads, out.read_text(encoding="utf-8").splitlines())),
                records,
            )

    def test_prevent_split_leakage_and_unpaired_variants(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            corpus.audit(
                {**self.splits, "duplicate": self.splits["pilot"]}, self.examples
            )
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            corpus.audit(
                {**self.splits, "pilot": self.splits["pilot"][:-1]}, self.examples
            )
        with self.assertRaisesRegex(ValueError, "witness"):
            corpus.audit(self.splits, {})

    def test_normalized_duplicates(self):
        for field, message in [
            ("facts", "Duplicate premise"),
            ("claim", "Repeated claim"),
        ]:
            items = list(self.splits["replication"])
            old = getattr(self.splits["pilot"][0], field)
            items[0] = replace(items[0], **{field: old.upper().replace(" ", "   ")})
            with self.assertRaisesRegex(ValueError, message):
                corpus.audit({**self.splits, "replication": items}, self.examples)


class ReviewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "review.tsv"
        self.items = review.questions("replication", "uz")
        review.prepare(self.path, self.items)
        with self.path.open(encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f, delimiter="\t"))

    def save(self):
        with self.path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=review.COLUMNS, delimiter="\t")
            writer.writeheader()
            writer.writerows(self.rows)

    def test_blinded_sheet_and_no_overwrite(self):
        self.assertEqual(len(self.rows), 144)
        self.assertEqual(
            set(self.rows[0]), {"item", "premise", "hypothesis", "judgment", "note"}
        )
        self.assertTrue(
            all(not row["judgment"] and not row["note"] for row in self.rows)
        )
        self.assertEqual(
            {r["premise"] for r in self.rows}, {r["premise"] for r in self.items}
        )
        with self.assertRaises(FileExistsError):
            review.prepare(self.path, self.items)
        with self.assertRaises(ValueError):
            review.read(self.path, self.items)

    def test_order_independence_flag_and_mismatch(self):
        for i, row in enumerate(self.rows):
            row["judgment"] = LABELS[i % 3]
        self.save()
        first = review.read(self.path, self.items)
        self.rows.reverse()
        self.save()
        self.assertEqual(first, review.read(self.path, self.items))
        self.rows[0]["judgment"] = "flag"
        self.save()
        with self.assertRaises(ValueError):
            review.read(self.path, self.items)
        self.rows[0]["note"] = "ambiguous"
        self.save()
        result = review.agreement(first, review.read(self.path, self.items))
        self.assertEqual(result["flagged"], 1)
        self.assertEqual(result["pairs"], 143)
        self.assertEqual(result["kappa"], 1)
        self.rows[1]["premise"] += "?"
        self.save()
        with self.assertRaises(ValueError):
            review.read(self.path, self.items)

    def test_agreement_uncertain_and_disputed_key(self):
        keys = [("item", s) for s in LABELS]
        one = dict(zip(keys, LABELS, strict=True))
        two = dict(zip(keys, ("supported", "unknown", "refuted"), strict=True))
        self.assertEqual(review.agreement(one, two)["kappa"], 0)
        self.assertEqual(review.agreement(two, two)["adjudicate"], sorted(keys[1:]))
        same = dict.fromkeys(keys, "unknown")
        self.assertIsNone(review.agreement(same, same)["kappa"])
        flagged = dict.fromkeys(keys, "flag")
        self.assertIsNone(review.agreement(flagged, one)["kappa"])
        with self.assertRaises(ValueError):
            review.agreement(one, {})
