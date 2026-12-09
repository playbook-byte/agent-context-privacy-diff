"""Policy changes must be reviewed even when context values are identical."""

import copy
import json
import unittest

from agent_context_privacy_diff.core import evaluate


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "schema_version": 2,
            "review_profile": "privacy-policy-transition-v1",
            "context": {"private_customer": {"opaque": "SENSITIVE_VALUE"}},
            "policy_before": {
                "rules": [{"path": "/private_customer", "category": "internal", "recursive": True}]
            },
            "policy_after": {},
        }

    def test_unchanged_context_weakened_rule(self):
        report = evaluate(self.payload)
        self.assertFalse(report["passed"])
        self.assertEqual(report["blocked_changes"], 2)
        self.assertTrue(all(c["reasons"] == ["sensitivity_removed"] for c in report["changes"]))

    def test_exact_approval_not_inherited(self):
        self.payload["policy_after"] = copy.deepcopy(self.payload["policy_before"])
        self.payload["policy_after"]["allowlist"] = ["/private_customer"]
        report = evaluate(self.payload)
        self.assertEqual(report["blocked_changes"], 1)
        self.assertEqual(report["changes"][0]["reasons"], ["sensitive_path_approval_added"])

    def test_strengthening_and_revocation(self):
        self.payload["policy_before"], self.payload["policy_after"] = (
            self.payload["policy_after"],
            self.payload["policy_before"],
        )
        self.assertTrue(evaluate(self.payload)["passed"])
        self.payload["policy_before"] = {
            **self.payload["policy_after"],
            "allowlist": ["/private_customer"],
        }
        self.assertTrue(evaluate(self.payload)["passed"])

    def test_fully_masked_despite_public_names(self):
        self.payload["policy_after"]["public_keys"] = ["private_customer", "opaque"]
        text = json.dumps(evaluate(self.payload))
        for secret in ("private_customer", "opaque", "SENSITIVE_VALUE"):
            self.assertNotIn(secret, text)

    def test_defaults_cannot_be_removed(self):
        self.payload["context"] = {"token": "secret"}
        self.payload["policy_before"] = {}
        self.assertTrue(evaluate(self.payload)["passed"])

    def test_no_general_equivalence_claim(self):
        self.payload["context"] = {}
        report = evaluate(self.payload)
        self.assertTrue(report["passed"])
        self.assertEqual(report["scope"], "supplied-context-paths-only")

    def test_strict_envelope_and_policy(self):
        for key, value in (
            ("schema_version", True),
            ("review_profile", "unknown"),
            ("policy_after", {"unknown": True}),
        ):
            payload = copy.deepcopy(self.payload)
            payload[key] = value
            with self.assertRaises(ValueError):
                evaluate(payload)
