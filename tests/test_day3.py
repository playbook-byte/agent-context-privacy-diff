"""Recorded request invariants and optional actual Presidio integration."""

import json
import unittest
from copy import deepcopy
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from agent_context_privacy_diff.adapters import normalize
from agent_context_privacy_diff.core import evaluate

ROOT = Path(__file__).resolve().parents[1]
try:
    PRESIDIO = version("presidio-analyzer") == "2.2.360"
except PackageNotFoundError:
    PRESIDIO = False


class RecordedTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/day3.json").read_text())

    def test_exact_normalized_approval(self):
        self.assertTrue(evaluate(self.p)["passed"])

    def test_unapproved_exposure(self):
        self.p["policy"] = {}
        self.assertFalse(evaluate(self.p)["passed"])

    def test_unknown_fields_retained_and_masked(self):
        self.p["after"]["private-dynamic-key"] = {"token": "hidden-secret"}
        r = evaluate(self.p)
        self.assertFalse(r["passed"])
        self.assertEqual(r["extension_field_counts"]["after"], 1)
        self.assertNotIn("private-dynamic", json.dumps(r))
        self.assertNotIn("hidden-secret", json.dumps(r))

    def test_lossless_field_partition(self):
        x = {"model": "m", "input": [], "extra": {"x": 1}}
        n = normalize(self.p["source_profile"], x)
        self.assertEqual(n["context"] | n["extensions"], x)

    def test_mcp_recorded_profile(self):
        p = json.loads((ROOT / "examples/day3-mcp.json").read_text())
        self.assertTrue(evaluate(p)["passed"])
        p["after"]["params"]["arguments"]["password"] = "hidden"
        self.assertFalse(evaluate(p)["passed"])

    def test_wrong_protocol_and_arguments(self):
        for change in [
            {"jsonrpc": "1.0"},
            {"params": {"name": "x", "arguments": []}},
            {"id": True},
        ]:
            p = json.loads((ROOT / "examples/day3-mcp.json").read_text())
            p["after"].update(change)
            with self.assertRaises(ValueError):
                evaluate(p)

    def test_unknown_selector_rejected(self):
        for key in ["adapter_profile", "source_profile", "value_detector"]:
            p = deepcopy(self.p)
            p[key] = "unsupported"
            with self.assertRaises(ValueError):
                evaluate(p)

    def test_invalid_model_envelope(self):
        for value in [None, {}, 2]:
            self.p["after"]["input"] = value
            with self.assertRaises(ValueError):
                evaluate(self.p)

    def test_removal_does_not_expose(self):
        self.p["before"], self.p["after"] = self.p["after"], self.p["before"]
        self.p["policy"] = {}
        self.assertTrue(evaluate(self.p)["passed"])

    @unittest.skipUnless(PRESIDIO, "install pinned presidio extra")
    def test_actual_offline_recognizer_values_and_dynamic_keys(self):
        self.p["value_detector"] = "presidio-email-2.2.360-v1"
        self.p["after"]["input"] = "contact alice@example.invalid"
        r = evaluate(self.p)
        self.assertFalse(r["passed"])
        self.assertNotIn("alice", json.dumps(r))
        self.p["after"]["input"] = "safe"
        self.p["after"]["alice@example.invalid"] = "safe"
        self.assertFalse(evaluate(self.p)["passed"])

    @unittest.skipUnless(PRESIDIO, "install pinned presidio extra")
    def test_recognizer_bound_and_no_false_safe_claim(self):
        self.p["value_detector"] = "presidio-email-2.2.360-v1"
        self.p["after"]["input"] = "x" * 16385
        with self.assertRaises(ValueError):
            evaluate(self.p)
