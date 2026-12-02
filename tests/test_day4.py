"""Labelled exposure metrics, privacy canaries and adversarial corpus contracts."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from agent_context_privacy_diff.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


class DayFourTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/day4.json").read_text())

    def test_hundred_distinct_pairs_and_partition(self):
        self.assertEqual(len(self.p["cases"]), 100)
        self.assertEqual(
            len({json.dumps(c["input"], sort_keys=True) for c in self.p["cases"]}), 100
        )
        self.assertEqual(sum(c["expected_status"] == "fail" for c in self.p["cases"]), 60)

    def test_confusion_counts_and_baseline(self):
        r = evaluate(self.p)
        self.assertTrue(r["passed"])
        m = r["exposure_metrics"]
        self.assertEqual(
            (m["true_positive"], m["true_negative"], m["false_positive"], m["false_negative"]),
            (60, 40, 0, 0),
        )
        self.assertEqual(m["precision"], 1)
        self.assertEqual(m["recall"], 1)
        self.assertLess(r["legacy_key_only_baseline"]["f1"], 1)

    def test_report_does_not_emit_canaries_or_dynamic_keys(self):
        text = json.dumps(evaluate(self.p))
        self.assertNotIn("SYNTHETIC_PRIVATE", text)
        self.assertNotIn("sample_0", text)

    def test_no_positive_denominator_is_null(self):
        self.p["cases"] = [c for c in self.p["cases"] if c["category"] == "typed_benign"]
        r = evaluate(self.p)
        self.assertIsNone(r["exposure_metrics"]["precision"])
        self.assertIsNone(r["exposure_metrics"]["recall"])

    def test_wrong_label_and_check_are_visible(self):
        self.p["cases"][0]["expected_status"] = "pass"
        self.assertFalse(evaluate(self.p)["passed"])
        self.p["cases"][0]["checks"]["/payload_values_emitted"] = True
        self.assertFalse(evaluate(self.p)["results"][0]["checks_passed"])

    def test_corpus_is_immutable_and_repeatable(self):
        before = deepcopy(self.p)
        r = evaluate(self.p)
        self.assertEqual(before, self.p)
        self.assertEqual(r, evaluate(self.p))

    def test_duplicate_and_nested_corpora_rejected(self):
        self.p["cases"][1]["id"] = self.p["cases"][0]["id"]
        with self.assertRaises(ValueError):
            evaluate(self.p)
        self.p["cases"] = self.p["cases"][:1]
        self.p["cases"][0]["input"] = {"corpus_profile": "x"}
        with self.assertRaises(ValueError):
            evaluate(self.p)

    def test_nonfinite_direct_call_rejected(self):
        self.p["cases"][0]["input"]["after"] = {"x": float("nan")}
        with self.assertRaises(ValueError):
            evaluate(self.p)

    def test_invalid_observation_does_not_become_true_negative_or_abort_metrics(self):
        self.p["cases"] = [
            {
                "id": "bad-observation",
                "category": "negative",
                "expected_status": "pass",
                "checks": {},
                "input": {"schema_version": 2},
            }
        ]
        r = evaluate(self.p)
        self.assertFalse(r["passed"])
        self.assertEqual(r["exposure_metrics"]["invalid_observations"], 1)
        self.assertEqual(r["exposure_metrics"]["true_negative"], 0)
