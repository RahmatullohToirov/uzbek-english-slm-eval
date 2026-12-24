"""Build matched three-way inference cases without including the gold label in the prompt."""

import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "scenarios.tsv"
LANGS = ("en", "uz")
LABELS = ("supported", "refuted", "unknown")
LETTERS = "ABC"
ORDERS = tuple(LABELS[i:] + LABELS[:i] for i in range(3))
SKILLS = ("lookup", "quantity", "order", "rules")
OPTIONS = {
    "en": ("True", "False", "Not enough information"),
    "uz": ("Toʻgʻri", "Notoʻgʻri", "Maʼlumot yetarli emas"),
}
INSTRUCTIONS = {
    "en": "Use only the given facts. Decide whether the claim is true, false or cannot be determined. Reply with A, B or C only.",
    "uz": "Faqat berilgan maʼlumotlarga tayaning. Fikr toʻgʻrimi, notoʻgʻrimi yoki buni aniqlab boʻlmaydimi? Faqat A, B yoki C bilan javob bering.",
}
FIELDS = ("id", "skill", "language", "context", *LABELS, "claim")


@dataclass(frozen=True)
class Case:
    scenario: str
    skill: str
    lang: str
    gold: str
    facts: str
    claim: str

    @property
    def key(self):
        return (self.scenario, self.lang, self.gold)


def cases(path=DATA):
    paired = {}
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if tuple(reader.fieldnames or []) != FIELDS:
            raise ValueError("Incorrect scenario header")
        for row in reader:
            if None in row or not all(
                v and v.strip() == v and "<|" not in v for v in row.values()
            ):
                raise ValueError(f"Invalid fields at line {reader.line_num}")
            key, lang = row["id"], row["language"]
            if (
                not re.fullmatch("[a-z][0-9]{2}", key)
                or row["skill"] not in SKILLS
                or lang not in LANGS
            ):
                raise ValueError(f"Invalid scenario metadata at {key}")
            if lang in paired.setdefault(key, {}) or len({row[x] for x in LABELS}) != 3:
                raise ValueError(f"Duplicate row or evidence in {key}")
            paired[key][lang] = row
    if not paired:
        raise ValueError("Empty dataset")
    result = []
    for key, pair in sorted(paired.items()):
        if pair.keys() != set(LANGS) or pair["en"]["skill"] != pair["uz"]["skill"]:
            raise ValueError(f"Unpaired scenario {key}")
        for lang in LANGS:
            row = pair[lang]
            for gold in LABELS:
                result.append(
                    Case(
                        key,
                        row["skill"],
                        lang,
                        gold,
                        row["context"] + " " + row[gold],
                        row["claim"],
                    )
                )
    return result


def prompt(case, rotation, letters=LETTERS):
    if sorted(letters) != list(LETTERS):
        raise ValueError("Expected a permutation of ABC")
    options = dict(zip(LABELS, OPTIONS[case.lang]))
    choices = "\n".join(
        f"{letter}. {options[label]}"
        for letter, label in zip(letters, ORDERS[rotation])
    )
    facts, claim = ("Facts", "Claim") if case.lang == "en" else ("Maʼlumot", "Fikr")
    user = f"{facts}: {case.facts}\n{claim}: {case.claim}\n{choices}"
    return (
        f"<|im_start|>system\n{INSTRUCTIONS[case.lang]}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"
    )


def protocol_id(items):
    digest = hashlib.sha256()
    for case in items:
        for r in range(len(ORDERS)):
            for value in (*case.key, case.skill, *ORDERS[r], prompt(case, r)):
                digest.update(value.encode("utf-8") + b"\0")
    return digest.hexdigest()
