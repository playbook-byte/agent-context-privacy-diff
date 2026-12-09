"""Report structural context changes without returning payload values."""

SENSITIVE_KEYS = {"api_key", "token", "password", "secret", "email", "authorization"}


def flatten(value, path=""):
    """Flatten legacy context into typed nodes with escaped, unmasked paths.

    This compatibility helper preserves empty containers and scalar JSON types.
    Use the versioned review for bounded traversal and masked diagnostic paths.
    """
    # Container markers preserve empty/nonempty parents as the same node type.
    result = {}
    if isinstance(value, dict):
        result[path] = ("object",)
        for key, item in value.items():
            escaped = key.replace("~", "~0").replace("/", "~1")
            result.update(flatten(item, path + "/" + escaped))
    elif isinstance(value, list):
        result[path] = ("array",)
        for index, item in enumerate(value):
            result.update(flatten(item, path + "/" + str(index)))
    else:
        result[path] = ("value", type(value).__name__, value)
    return result


def evaluate_legacy(payload):
    """Evaluate the original key-name-only profile; use v2 for masked paths."""
    if "before" not in payload or "after" not in payload:
        raise ValueError("before and after are required")
    before = flatten(payload["before"])
    after = flatten(payload["after"])
    changes = []
    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            kind = "added"
        elif path not in after:
            kind = "removed"
        elif type(before[path]) is type(after[path]) and before[path] == after[path]:
            continue
        else:
            kind = "changed"
        segments = [
            part.replace("~1", "/").replace("~0", "~").casefold() for part in path.split("/")
        ]
        sensitive = bool(SENSITIVE_KEYS.intersection(segments))
        changes.append({"path": path, "kind": kind, "sensitive_key": sensitive})
    sensitive_changes = sum(
        change["sensitive_key"] and change["kind"] != "removed" for change in changes
    )
    return {
        "profile": "key-name-diff-v1",
        "passed": sensitive_changes == 0,
        "sensitive_changes": sensitive_changes,
        "changes": changes,
    }


def evaluate(payload: dict) -> dict:
    """Keep the legacy profile and explicitly dispatch configured v2 reviews."""
    if "review_profile" in payload:
        from .transition import evaluate_transition

        return evaluate_transition(payload)
    if "corpus_profile" in payload:
        from .corpus import evaluate_corpus

        return evaluate_corpus(payload, lambda value: evaluate(value))
    if "adapter_profile" in payload:
        from .adapters import evaluate_recorded

        return evaluate_recorded(payload)
    if "schema_version" in payload:
        from .review import evaluate_review

        return evaluate_review(payload)
    return evaluate_legacy(payload)
