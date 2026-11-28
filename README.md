# Agent Context Privacy Diff

A local fixture entry point for show what newly exposed context fields enter model/tool requests after a configuration change.

## Current scope

Typed structural diff, six-key sensitivity baseline, value-free report and JSON CLI.

Day 1 recognizes sensitive key names, while sensitive values under neutral names need later detectors. Dynamic object keys may themselves contain sensitive content and require path masking before real-payload use.

## Run from source

Python 3.10 or later is required. The fixture command uses the standard library.

```bash
PYTHONPATH=src python3 -m agent_context_privacy_diff --input examples/sample.json
PYTHONPATH=src python3 -m agent_context_privacy_diff --input examples/sample.json --output reports/sample.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

An installed package also exposes `agent-context-privacy-diff --input examples/sample.json`. Package installation uses the declared setuptools build backend.

The CLI returns 0 for a passed supported evaluation, 1 for a completed evaluation with a failed check, and 2 for invalid input or output failure. JSON reports are deterministic for the same input. An output file is replaced atomically after evaluation. Existing output is retained on input-validation failure. Input and output paths must differ.

## Input and interpretation

Before/after JSON payloads. Day 1 uses six explicit sensitive key names and JSON Pointer-style paths.

The included fixture is original synthetic data. Keep real credentials, private traces and employer source outside public examples. The current local profile and supported behavior are defined by the source and regression tests. The version is a development checkpoint.

## Provenance and related work

Source and examples in this entry point were newly authored for this project. Existing projects inform the comparison and proposed integration scope. Their license obligations apply to any later reused source or fixtures.

- [Presidio](https://github.com/data-privacy-stack/presidio)
- [Langfuse](https://github.com/langfuse/langfuse)

## License

Apache-2.0. See LICENSE.
