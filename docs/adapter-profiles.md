# Day 3 recorded context profiles

These are original synthetic recordings, not captured customer traffic or live API acceptance tests. `adapter_profile: recorded-context-v1` dispatches separately from unchanged v1/v2. `schema_version` remains 2. The versioned source selectors are local compatibility subsets.

## Model context

`openai-responses-request-2026-11-30-v1` partitions model, input, instructions, tools and metadata into `/context`. All other fields remain under `/extensions`; unsupported extensions are counted and still reviewed. Input strings and item arrays are retained, including function-call argument strings. This adapter does not validate the full provider schema, resolve conversation IDs, parse argument strings or fetch referenced files. Review resolved context separately when materializing references. Reference: [OpenAI Responses request](https://developers.openai.com/api/reference/resources/responses/methods/create).

## Tool context

`mcp-tools-call-2025-06-18-v1` requires JSON-RPC 2.0 tools/call, string/integer identity, named tool and object arguments. It retains all params and root extensions without executing tools. [MCP 2025-06-18 tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) is the protocol pin. Neither adapter silently drops unknown content. Policy JSON pointers address normalized paths; allowlists are exact and never inherited by descendants. Reports mask source paths unless public names were explicitly selected.

## Optional value recognition

Install `pip install '.[presidio]'` to select `value_detector: presidio-email-2.2.360-v1`. The exact analyzer pin is 2.2.360. One fixed bounded email PatternRecognizer runs on added/changed string values and key segments, without AnalyzerEngine, NLP model downloads, remote services or captured text in reports. The runtime extra has transitive dependencies; it is absent from the standard-library default install. [Presidio PatternRecognizer source](https://github.com/microsoft/presidio/blob/2.2.360/presidio-analyzer/presidio_analyzer/pattern_recognizer.py).

This regex is deliberately narrow: it cannot establish PII completeness, detect people or addresses, scan unchanged values as new exposure, or decode embedded JSON/encoded content. Maximum scanned string length is 16,384 characters; larger strings fail closed. Existing context limits (depth 64, 20,000 nodes) apply. Removing sensitive material is not a new exposure. A pass means only that the selected declarations and optional email pattern found no unapproved change.

Run `PYTHONPATH=src python -m unittest discover -s tests -v`. Optional integration tests execute the real recognizer when installed; otherwise they are explicitly skipped. CI installs the pinned extra and runs both integrations. Default clean-wheel CLI tests require no Presidio installation.
