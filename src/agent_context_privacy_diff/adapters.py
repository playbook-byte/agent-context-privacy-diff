"""Lossless recorded-context normalization; no provider calls or content logging."""

from importlib.metadata import PackageNotFoundError, version

from .diff import flatten
from .review import evaluate_review

PROFILES = {"openai-responses-request-2026-11-30-v1", "mcp-tools-call-2025-06-18-v1"}


def normalize(profile: str, context: dict) -> dict:
    """Keep every field while grouping known envelope fields and opaque extensions.

    Unknown content is retained, reviewed and counted, never silently discarded.
    Profiles describe recorded request shapes, not provider acceptance guarantees.
    """
    if not isinstance(context, dict):
        raise ValueError("recorded context must be an object")
    flatten(context)  # Bound nesting and enforce finite JSON before adapter work.
    if profile == "openai-responses-request-2026-11-30-v1":
        if not isinstance(context.get("model"), str) or not context["model"]:
            raise ValueError("model is required")
        if not isinstance(context.get("input"), (str, list)):
            raise ValueError("recorded input must be text or an item array")
        known = {"model", "input", "instructions", "tools", "metadata"}
        if "tools" in context and not isinstance(context["tools"], list):
            raise ValueError("tools must be an array")
    elif profile == "mcp-tools-call-2025-06-18-v1":
        if context.get("jsonrpc") != "2.0" or context.get("method") != "tools/call":
            raise ValueError("expected a recorded MCP tools/call request")
        if type(context.get("id")) not in (str, int):
            raise ValueError("request identity is required")
        params = context.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            raise ValueError("tool name is required")
        if "arguments" in params and not isinstance(params["arguments"], dict):
            raise ValueError("tool arguments must be an object")
        known = {"jsonrpc", "id", "method", "params"}
    else:
        raise ValueError("unsupported recorded profile")
    return {
        "context": {k: v for k, v in context.items() if k in known},
        "extensions": {k: v for k, v in context.items() if k not in known},
    }


def email_recognizer():
    """Load one fixed offline Presidio pattern; never load an NLP model or service."""
    try:
        if version("presidio-analyzer") != "2.2.360":
            raise ValueError("install the pinned presidio extra")
        from presidio_analyzer import Pattern, PatternRecognizer
    except (ImportError, PackageNotFoundError) as exc:
        raise ValueError("install the pinned presidio extra") from exc
    return PatternRecognizer(
        supported_entity="EMAIL_ADDRESS",
        patterns=[
            Pattern(
                "bounded-email-v1",
                r"\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,20}\b",
                0.8,
            )
        ],
    )


def evaluate_recorded(payload: dict) -> dict:
    """Normalize both snapshots, then apply exact-path review and optional PII rules."""
    required = {"schema_version", "adapter_profile", "source_profile", "before", "after", "policy"}
    if set(payload) - (required | {"value_detector"}) or not required <= set(payload):
        raise ValueError("unsupported recorded review envelope")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 2:
        raise ValueError("unsupported version")
    if payload["adapter_profile"] != "recorded-context-v1":
        raise ValueError("unsupported adapter")
    profile = payload["source_profile"]
    if profile not in PROFILES:
        raise ValueError("unsupported source profile")
    before, after = (normalize(profile, payload[k]) for k in ("before", "after"))
    detector = payload.get("value_detector", "none")
    if detector not in {"none", "presidio-email-2.2.360-v1"}:
        raise ValueError("unsupported value detector")
    detect = None
    if detector != "none":
        recognizer = email_recognizer()

        def detect(node):
            # Return a boolean only; matched text and offsets never leave this scope.
            texts = [node.value] if isinstance(node.value, str) else []
            texts += [x for x in node.path if isinstance(x, str)]
            if any(len(t) > 16384 for t in texts):
                raise ValueError("recognizer text exceeds bound")
            return any(recognizer.analyze(t, ["EMAIL_ADDRESS"]) for t in texts)

    report = evaluate_review(
        {"schema_version": 2, "before": before, "after": after, "policy": payload["policy"]},
        detect=detect,
    )
    report.update(
        profile="recorded-context-review-v1",
        source_profile=profile,
        value_detector=detector,
        source_provenance="original-synthetic-recordings",
        extensions_retained=True,
        extension_field_counts={
            "before": len(before["extensions"]),
            "after": len(after["extensions"]),
        },
    )
    return report
