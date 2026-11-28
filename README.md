# Agent Context Privacy Diff

Review structural context changes before sensitive fields reach a model or tool.

![Implemented Day 1 workflow and observed CLI result](docs/images/day1-workflow.png)

## What works today

Typed structural diff, six-key sensitivity baseline, value-free report and JSON CLI.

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

Sensitivity is inferred from six explicit key names. Sensitive values under neutral keys require later detectors. Dynamic object keys can themselves contain sensitive content, so this profile should use synthetic keys until path masking is implemented.

| Milestone | Declared scope |
| --- | --- |
| Day 1 | Typed structural diff, six-key sensitivity baseline, value-free report and JSON CLI. |
| Day 2 | Explicit allowlists, configurable sensitivity rules, path-level declaration provenance and safe handling of dynamic sensitive keys. |
| Day 3 | Normalized model/tool context adapters with a recorded payload profile. Add optional Presidio recognizer integration behind a separate dependency. |
| Day 4 | One hundred original payload pairs with labeled exposure changes, benign controls, nested/array/type-change cases and precision/recall reports. |
| Day 5 | Fresh-clone workflow from before/after snapshots to redacted review report, package release candidate and documented supported profiles. |

The later rows describe planned work. Keep measured compatibility, security and performance tied to the exact code and fixtures used.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and [SECURITY.md](SECURITY.md). A useful contribution includes a reproducible input, expected result and regression check. Use original synthetic data or record the source and license of any reused fixture.

## Related work and provenance

The entry source, examples and diagram were newly authored for this project. These projects inform the proposed integration and comparison scope.

- [Presidio](https://github.com/data-privacy-stack/presidio)
- [Langfuse](https://github.com/langfuse/langfuse)

## License

Apache-2.0. See [LICENSE](LICENSE).
