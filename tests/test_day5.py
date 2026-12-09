"""Release inventory must detect tampering, missing files and corpus drift."""

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "release_manifest", ROOT / "tools/release_manifest.py"
)
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)


class ReleaseTests(unittest.TestCase):
    def test_shipped_fixture_inventory_matches(self):
        self.assertTrue(manifest.validate(ROOT)["passed"])

    def test_tampered_fixture_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("examples", "benchmarks", "release"):
                shutil.copytree(ROOT / name, root / name)
            (root / "examples/day5.json").write_text("{}")
            with self.assertRaises(ValueError):
                manifest.validate(root)

    def test_uninventoried_file_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("examples", "benchmarks", "release"):
                shutil.copytree(ROOT / name, root / name)
            (root / "examples/unreviewed.json").write_text("{}")
            with self.assertRaises(ValueError):
                manifest.validate(root)

    def test_corpus_denominators_not_inferred_from_status_only(self):
        row = json.loads((ROOT / "release/fixture-manifest.json").read_text())
        self.assertEqual(row["corpus"]["cases"], sum(row["corpus"]["status_counts"].values()))
        self.assertEqual(row["corpus"]["cases"], row["corpus"]["matched_cases"])

    def test_release_versions_match(self):
        matrix = json.loads((ROOT / "release/profile-matrix.json").read_text())
        self.assertEqual(matrix["release_version"], "0.5.0rc2")
        self.assertIn("version = 0.5.0rc2", (ROOT / "setup.cfg").read_text())


class SnapshotTests(unittest.TestCase):
    def command(self, *args):
        import os
        import subprocess
        import sys

        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        return subprocess.run(
            [sys.executable, "-m", "agent_context_privacy_diff", *map(str, args)],
            env=env,
            capture_output=True,
            text=True,
        )

    def test_snapshot_positive_negative_and_masking(self):
        snapshots = ROOT / "examples/snapshots"
        for policy, code in (("policy.json", 0), ("policy-negative.json", 1)):
            r = self.command(
                "--before",
                snapshots / "before.json",
                "--after",
                snapshots / "after.json",
                "--policy",
                snapshots / policy,
            )
            self.assertEqual(r.returncode, code, r.stderr)
            self.assertNotIn("SYNTHETIC_DAY5_SECRET", r.stdout)

    def test_incomplete_snapshot_args_and_output_alias_fail_atomically(self):
        snapshots = ROOT / "examples/snapshots"
        r = self.command("--before", snapshots / "before.json")
        self.assertEqual(r.returncode, 2)
        before = (snapshots / "policy.json").read_bytes()
        r = self.command(
            "--before",
            snapshots / "before.json",
            "--after",
            snapshots / "after.json",
            "--policy",
            snapshots / "policy.json",
            "--output",
            snapshots / "policy.json",
        )
        self.assertEqual(r.returncode, 2)
        self.assertEqual((snapshots / "policy.json").read_bytes(), before)

    def test_duplicate_snapshot_keys_and_combined_limit_preserve_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "out.json"
            out.write_text("preserve")
            before = root / "before.json"
            after = root / "after.json"
            policy = root / "policy.json"
            before.write_text('{"x":1,"x":2}')
            after.write_text("{}")
            policy.write_text("{}")
            args = ("--before", before, "--after", after, "--policy", policy, "--output", out)
            self.assertEqual(self.command(*args).returncode, 2)
            self.assertEqual(out.read_text(), "preserve")
            before.write_text(json.dumps("a" * 1100000))
            after.write_text(json.dumps("b" * 1100000))
            self.assertEqual(self.command(*args).returncode, 2)
            self.assertEqual(out.read_text(), "preserve")
