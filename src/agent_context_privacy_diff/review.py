"""Privacy review combining typed differences with source-indexed declarations."""

from .diff import flatten
from .policy import PrivacyPolicy
from .redaction import safe_path


def evaluate_review(payload: dict, *, detect=None) -> dict:
    """Review newly added/changed sensitive nodes; removals are not exposures."""
    if (
        set(payload) != {"schema_version", "before", "after", "policy"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
    ):
        raise ValueError("unsupported privacy review version")
    policy = PrivacyPolicy.parse(payload["policy"])
    before = flatten(payload["before"])
    after = flatten(payload["after"])
    changes = []
    blocked = 0
    for path in sorted(before.keys() | after.keys()):
        old, new = before.get(path), after.get(path)
        if old is not None and new is not None and (old.kind, old.value) == (new.kind, new.value):
            continue
        kind = "added" if old is None else "removed" if new is None else "changed"
        categories, provenance = policy.classify(path)
        if new is not None and detect is not None and detect(new):
            if "pii" not in categories:
                categories.append("pii")
            provenance.append({"source": "presidio-email-pattern", "index": 0})
        approval = policy.allowed_paths.index(path) if path in policy.allowed_paths else None
        disallowed = bool(categories) and kind != "removed" and approval is None
        blocked += int(disallowed)
        changes.append(
            {
                "path": safe_path(new if new is not None else old, policy),
                "kind": kind,
                "categories": categories,
                "declarations": provenance,
                "allowlist_index": approval,
                "blocked": disallowed,
            }
        )
    return {
        "profile": "declared-context-review-v2",
        "passed": blocked == 0,
        "blocked_changes": blocked,
        "changes": changes,
        "path_mode": "masked-unless-explicitly-public",
        "payload_values_emitted": False,
    }
