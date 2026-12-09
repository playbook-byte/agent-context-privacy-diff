# Agent Context Privacy Diff

Review structural context changes before sensitive fields reach a model or tool.

![Implemented Day 1 workflow and observed CLI result](docs/images/day1-workflow.png)

## What works today

Versioned privacy review with exact allowlists, configurable sensitivity, declaration provenance and masked dynamic paths. The original key-name profile is retained for compatibility.

This development checkpoint provides a local input-to-report workflow, original fixtures, positive and negative regressions, package installation and CI. Python 3.10+ is required. The runtime uses the Python standard library.

## Quick start

```bash
git clone https://github.com/playbook-byte/agent-context-privacy-diff.git
cd agent-context-privacy-diff
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
agent-context-privacy-diff --input examples/sample.json
```

Windows users can activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. The installed CLI arguments are the same.

For source development, use the supported source entry point.

```bash
PYTHONPATH=src python3 -m agent_context_privacy_diff --input examples/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## End-to-end example

The original sample input is [examples/sample.json](examples/sample.json).

```json
{
  "before": {
    "context": {
      "locale": "en"
    }
  },
  "after": {
    "context": {
      "locale": "en",
      "timezone": "UTC"
    }
  }
}
```

The observed result is also saved in [examples/expected.json](examples/expected.json).

```json
{
  "changes": [
    {
      "kind": "added",
      "path": "/context/timezone",
      "sensitive_key": false
    }
  ],
  "passed": true,
  "profile": "key-name-diff-v1",
  "sensitive_changes": 0
}
```

Write the same report to a local output file.

```bash
agent-context-privacy-diff --input examples/sample.json --output reports/sample.json
```

Output replacement is atomic after successful evaluation and serialization. Invalid input preserves an existing report. Input and output paths must differ. The JSON reader rejects duplicate object keys and nonfinite numbers, including numeric exponent overflow.

## Failure example

[examples/negative.json](examples/negative.json) contains an original deliberate failure case. An added sensitive-key path fails the review gate. Values stay out of the result. The expected process exit code is **1**.

```bash
agent-context-privacy-diff --input examples/negative.json
```

| Exit code | Meaning |
| --- | --- |
| 0 | The supported evaluation completed and passed. |
| 1 | The evaluation completed with a failed check. |
| 2 | Input/profile validation or file output failed. |

## Architecture

```mermaid
flowchart LR
    A[Original JSON fixture] --> B[Strict profile validation]
    B --> C[Deterministic evaluator]
    C --> D[Expected outcome checks]
    D --> E[JSON report and exit code]
```

`core.py` implements the local evaluation, and `cli.py` handles decoding, files and process status. The tests exercise the normal CLI as well as domain-specific failures. The README image was rendered from the sample command output for this checkpoint.

## Verification

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python -m pip wheel --no-deps --wheel-dir dist .
```

The CI matrix runs Python 3.10 and 3.12, the regression suite, source example and installed console command. Local verification records the actual interpreter used. Larger fixture corpora and compatibility results will be reported with their versions and denominators when implemented.

## Supported scope and next milestones

Version 2 masks dynamic keys by default and supports declared sensitivity even under neutral field names. The default review does not perform content-based PII detection; the Day 3 recorded adapter optionally enables the pinned offline Presidio email pattern. The unversioned legacy profile still emits raw paths and must use synthetic/public keys; use version 2 for private snapshots.

| Milestone | Declared scope |
| --- | --- |
| Day 1 | Typed structural diff, six-key sensitivity baseline, value-free report and JSON CLI. |
| Day 2 | Explicit allowlists, configurable sensitivity rules, path-level declaration provenance and safe handling of dynamic sensitive keys. |
| Day 3 | Normalized model/tool context adapters with a recorded payload profile. Add optional Presidio recognizer integration behind a separate dependency. |
| Day 4 | One hundred original payload pairs with labeled exposure changes, benign controls, nested/array/type-change cases and precision/recall reports. |
| Day 5 | Fresh-clone workflow from before/after snapshots to redacted review report, package release candidate and documented supported profiles. |

Days 1–5 are implemented within the pinned offline profiles documented below. Version 0.5.0rc2 is a release candidate; read the acceptance walkthrough and known limits. Keep measured compatibility, security and performance tied to the exact code and fixtures used.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). A useful contribution includes a reproducible input, expected result and regression check. Use original synthetic data or record the source and license of any reused fixture.

## Related work and provenance

The entry source, examples and diagram were newly authored for this project. These projects inform the proposed integration and comparison scope.

- [Presidio](https://github.com/data-privacy-stack/presidio)
- [Langfuse](https://github.com/langfuse/langfuse)

## License

Apache-2.0. See [LICENSE](LICENSE).

## Day 2 declared privacy review

```bash
agent-context-privacy-diff --input examples/day2.json
python -m pip install -r requirements-dev.txt
python -m ruff format --check .
python -m ruff check .
PYTHONPATH=src python -m unittest discover -s tests -v
```

Use `schema_version: 2`, `before`, `after` and `policy`. The policy supports:

- `sensitive_keys`: additional case-insensitive key names, merged with the six defaults.
- `rules`: exact JSON-pointer paths with a fixed `secret`, `pii` or `internal` category; optional `recursive: true` includes descendants.
- `allowlist`: exact approved pointers. Approval of a parent does not approve its descendants.
- `public_keys`: explicit lowercase field names that may appear in report paths. Omit this to mask every object key.

Reports contain structural changes, categories, declaration-source indices and
allowlist indices. Added/changed sensitive nodes need exact approval; removals
are not counted as new exposure. Null, empty containers, booleans/numbers and
array indices retain their structural meaning.

Private keys become sibling labels such as `key#0`; array positions become
`index#0`. No raw payload value, configuration path or reversible key hash is
emitted. Public labels are an explicit disclosure choice. Structure, order and
array lengths remain visible, so this is not a guarantee of anonymity. A key
rename can reuse a masked sibling label; use change kind and declaration
provenance together rather than treating labels as permanent identities.

The original [example](examples/day2.json) approves one declared synthetic
contact change. [Expected output](examples/day2.expected.json) is recorded from
the CLI. Removing that allowlist produces a completed failed review (exit 1).
Invalid declarations, unsupported versions, depth over 64 or more than 20,000
nodes return validation failure (exit 2). CLI JSON is capped at 2 MiB.
No detector integration or live model call is claimed.

## Day 3 — recorded context adapters

Run `agent-context-privacy-diff --input examples/day3.json` or `examples/day3-mcp.json`. See [profiles, normalized pointer semantics and optional offline Presidio](docs/adapter-profiles.md). No live model calls or content logging occur.

## Day 4 — labelled corpus and measured results

Run `agent-context-privacy-diff --input examples/day4.json` for the deterministic corpus report. 100 labelled suite cases matched their status and report checks in the observed run. Read [method, baseline, denominators and limitations](docs/day4-benchmarks.md), [sanitized corpus](examples/day4.json), [deterministic expected report](examples/day4.expected.json) and [measured local results](benchmarks/day4-results.json).

`PYTHONPATH=src python tools/run_benchmark.py --timing` reproduces descriptive per-case latency. A corpus pass includes correctly rejected negative/invalid cases; it does not mean every underlying operation succeeded. Inputs are original synthetic fixtures. No live-provider probes or production-performance claims are included.

## Day 5 — original release-candidate walkthrough

Follow the [clean-clone, install, negative/recovery and packaging walkthrough](docs/release-candidate.md). The [fixture manifest](release/fixture-manifest.json), [profile matrix](release/profile-matrix.json) and [provenance record](release/provenance.json) define this candidate. `python tools/release_manifest.py` checks inventory; `python tools/check_release.py` builds and exercises both source-wheel and sdist-wheel installs. Private vulnerability reporting is configured in [SECURITY.md](SECURITY.md).

## Day 6 — 0.5.0rc2 maintenance candidate

Privacy policy transition review with masked paths. Read the [profile contract, examples, failure semantics and limits](docs/day6-maintenance.md). This is a compatible maintenance milestone after the completed five-day offline scope. Existing `v0.5.0rc1` tags remain immutable. Run the full regression suite and `python tools/check_release.py` to verify fresh source-wheel and sdist-wheel installs, including Day 6 behavior.
