"""Tests for explicit approval, declaration provenance and dynamic-key privacy."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from agent_context_privacy_diff.core import evaluate

ROOT = Path(__file__).resolve().parents[1]


class DayTwoTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((ROOT / "examples/day2.json").read_text())

    def test_exact_allowlist_has_declaration_provenance(self):
        report = evaluate(self.payload)
        self.assertTrue(report["passed"])
        change = report["changes"][0]
        self.assertEqual(change["allowlist_index"], 0)
        self.assertIn({"source": "policy.rules", "index": 0}, change["declarations"])
        self.assertNotIn("synthetic@example.invalid", json.dumps(report))

    def test_sensitive_change_without_approval_fails(self):
        self.payload["policy"]["allowlist"] = []
        self.assertFalse(evaluate(self.payload)["passed"])

    def test_parent_allowlist_does_not_approve_descendants(self):
        self.payload["policy"]["allowlist"] = ["/context"]
        self.assertFalse(evaluate(self.payload)["passed"])

    def test_configured_key_and_recursive_rule(self):
        self.payload.update(before={}, after={"customer": {"identifier": "hidden"}})
        self.payload["policy"] = {
            "sensitive_keys": ["identifier"],
            "rules": [{"path": "/customer", "category": "internal", "recursive": True}],
        }
        report = evaluate(self.payload)
        self.assertEqual(report["blocked_changes"], 2)
        self.assertNotIn("hidden", json.dumps(report))

    def test_dynamic_keys_are_not_emitted_or_hashed(self):
        self.payload.update(before={}, after={"alice@example.invalid": {"super-private-token": 1}})
        self.payload["policy"] = {}
        report = evaluate(self.payload)
        text = json.dumps(report)
        self.assertNotIn("alice", text)
        self.assertNotIn("super-private", text)
        self.assertIn("key#0", text)

    def test_arrays_preserve_positions_without_treating_keys_as_indices(self):
        self.payload.update(before=[], after=[{"0": None}])
        self.payload["policy"] = {}
        paths = [c["path"] for c in evaluate(self.payload)["changes"]]
        self.assertIn("/index#0/key#0", paths)

    def test_removal_is_not_a_new_exposure(self):
        self.payload.update(before={"token": "gone"}, after={})
        self.payload["policy"] = {}
        self.assertTrue(evaluate(self.payload)["passed"])

    def test_neutral_name_can_be_declared_sensitive(self):
        self.payload.update(before={}, after={"data": "secret"})
        self.payload["policy"] = {"rules": [{"path": "/data", "category": "secret"}]}
        self.assertFalse(evaluate(self.payload)["passed"])

    def test_boolean_and_number_type_change_survives(self):
        self.payload.update(before={"x": True}, after={"x": 1})
        self.payload["policy"] = {}
        self.assertEqual(evaluate(self.payload)["changes"][0]["kind"], "changed")

    def test_pointer_escapes_and_literal_name_approval(self):
        self.payload.update(before={}, after={"a/b": {"~email": "hidden"}})
        self.payload["policy"] = {
            "rules": [{"path": "/a~1b/~0email", "category": "pii"}],
            "allowlist": ["/a~1b/~0email"],
        }
        self.assertTrue(evaluate(self.payload)["passed"])

    def test_invalid_declarations_rejected(self):
        for policy in [
            {"allowlist": ["/bad~2path"]},
            {"public_keys": ["alice@example.invalid"]},
            {"rules": [{"path": "/x", "category": "unknown"}]},
        ]:
            row = deepcopy(self.payload)
            row["policy"] = policy
            with self.assertRaises(ValueError):
                evaluate(row)

    def test_context_depth_is_bounded(self):
        value = None
        for _ in range(70):
            value = [value]
        self.payload["after"] = value
        with self.assertRaises(ValueError):
            evaluate(self.payload)
