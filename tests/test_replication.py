"""The four-arrangement replication must stay separate from the original pilot."""

import copy
import math
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

from evaluation import replication as study
from evaluation.explorer import build
from evaluation.replicate import CONFIGS, DATA, STUDY, TARGETS
from evaluation.responses import read_json
from evaluation.study import load_runs as layouts
from evaluation.tasks import LABELS, LANGS, ORDERS, cases
from evaluation.verify_generation import sample


class ReplicationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = cases(DATA)
        cls.raw = read_json(STUDY / "raw/smol-q8.json")
        cls.replies = study.check(cls.raw, "smol-q8", cls.items)
        cls.en = study.focus(cls.replies, "en")

    def test_mapping_defines_targets(self):
        self.assertEqual(len(CONFIGS), 4)
        self.assertEqual(len(TARGETS), 2)
        for r, layout in CONFIGS:
            meaning = ORDERS[r][layout.index("A")]
            self.assertEqual((r, layout) in TARGETS, meaning == "unknown")
        self.assertEqual({layout for _, layout in TARGETS}, {"CAB", "BCA"})

    def test_group_coverage_and_audit_sample(self):
        audit = list(sample(self.items))
        self.assertEqual(len(audit), 96)
        self.assertEqual(len({(c.scenario, c.lang) for c, _ in audit}), 96)
        counts = Counter((c.skill, c.lang, c.gold, config) for c, config in audit)
        self.assertEqual(set(counts.values()), {1})
        self.assertEqual(len(self.en), 576)
        self.assertEqual(len(self.replies), 1152)
        self.assertEqual(len({r.key[0] for r in self.en}), 48)
        self.assertEqual({r.key[2] for r in self.en}, set(LABELS))

    def test_known_sign_and_paired_denominators(self):
        # Synthetic test fixture with one conflict per target and zero controls.
        positive = [
            replace(
                v,
                detail="conflict" if v.key[3:] in TARGETS else "other",
                text="A. True",
            )
            for v in self.en
        ]
        actual = study.estimate(positive)
        self.assertEqual(actual.targets, 288)
        self.assertEqual(actual.controls, 0)
        self.assertEqual(actual.n, 288)
        self.assertEqual(len(actual.scenario_counts), 48)
        self.assertTrue(all(a == 6 and b == 0 for _, a, b in actual.scenario_counts))
        self.assertEqual(actual.exact, 288)
        self.assertEqual((actual.delta, actual.lo, actual.hi), (1, 1, 1))
        flipped = [
            replace(v, detail="other" if v.detail == "conflict" else "conflict")
            for v in positive
        ]
        self.assertEqual(study.estimate(flipped).delta, -1)
        half = [
            replace(v, detail="other") if v.key[0].startswith(("f", "n")) else v
            for v in positive
        ]
        result = study.estimate(half)
        self.assertEqual(result.delta, 0.5)
        self.assertLess(result.lo, 0.5)
        self.assertGreater(result.hi, 0.5)
        self.assertEqual(result, study.estimate(half[::-1]))

    def test_reject_mixed_repeats_and_missing_items(self):
        uz = study.focus(self.replies, "uz")
        for bad in (self.en[1:], self.en + [self.en[0]], self.en + uz):
            with self.assertRaises(ValueError):
                study.estimate(bad)

    def test_changed_raw_controls(self):
        for key, value in (("protocol", "wrong"), ("model", "qwen-q4")):
            with self.assertRaises(ValueError):
                study.check({**self.raw, key: value}, "smol-q8", self.items)
        for value in (-1e6, math.nan, True):
            raw = copy.deepcopy(self.raw)
            raw["rows"][0]["log_z"] = value
            with self.assertRaisesRegex(ValueError, "normalization"):
                study.check(raw, "smol-q8", self.items)
        raw = copy.deepcopy(self.raw)
        raw["rows"][0]["key"][-1] = "ABC"
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            study.check(raw, "smol-q8", self.items)

    def test_new_replies_and_pilot_share_four_cells(self):
        data = build(layouts(names=["smol-q8"]))
        self.assertEqual(len(data["questions"]), 432)
        self.assertEqual(len(data["witnesses"]), 72)
        self.assertEqual(len(data["pilotIDs"]), 24)
        for key, d in self.replies.items():
            output = data["outputs"]["smol-q8"]["/".join(key[:3])]
            i = CONFIGS.index(key[3:])
            self.assertEqual(output["replies"][i][0], d.text)
            best, _, mass, *scores = output["views"][i]
            self.assertAlmostEqual(sum(scores), 100, places=4)
            self.assertTrue(0 <= mass <= 100)
            if d.candidate is not None:
                self.assertEqual(best, key[4][ORDERS[key[3]].index(d.candidate)])
        for lang in LANGS:
            info = data["contrasts"]["smol-q8/" + lang]
            self.assertEqual(info["n"], 288)
        pilot = study.pilot_runs(names=["smol-q8"])["smol-q8"]
        old = study.estimate(study.focus(pilot, "en"))
        self.assertEqual((old.targets, old.controls, old.n), (18, 0, 144))

    def test_replay_reports_and_figure(self):
        runs = study.load_runs()
        self.assertEqual(sum(map(len, runs.values())), 3456)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            study.write(out, runs)
            for filename in (
                "summary.md",
                "decisions.tsv",
                "scenarios.tsv",
                "contrasts.svg",
            ):
                self.assertEqual(
                    (STUDY / filename).read_bytes(), (out / filename).read_bytes()
                )
            doc = ElementTree.parse(out / "contrasts.svg")
            self.assertEqual(len(doc.findall(".//{*}circle")), 6)
